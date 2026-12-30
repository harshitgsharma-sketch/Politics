"""Economic voting: rain, relative GSDP growth and inflation vs incumbent return (research/01_hypotheses.md section 16).

Inputs: data/elections/state_assembly_2004_2026.csv, data/economy/{state_monsoon_rain,gsdp_nominal,india_cpi_inflation}.csv
(built by tools/fetch_econ.py). Output: research/results/economic_voting_summary.txt, economic_voting_rows.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
ECO = ROOT / "data/economy"
OUT = ROOT / "research/results"
REPS = 10000


def monsoon_year(d):
    """The monsoon voters had just lived through: same year if polling ended in October or later, else the year before."""
    return d.year if d.month >= 10 else d.year - 1


def fy_before(d):
    """Last full financial year (April-March) ending before polling: returns the calendar year in which it ends."""
    return d.year if d.month >= 4 else d.year - 1


def rain_state(state, year):
    if state == "Andhra Pradesh" and year < 2014:
        return "Andhra Pradesh (undivided)"
    return state


def build(E, R, G, C):
    E = E[E.incumbent_govt_returned.isin(["yes", "no"])].copy()
    E["ret"] = (E.incumbent_govt_returned == "yes").astype(int)
    E["poll_end"] = pd.to_datetime(E.poll_end)
    E["my"] = E.poll_end.map(monsoon_year)
    E["fy_end"] = E.poll_end.map(fy_before)
    E["cpi_year"] = E.poll_end.dt.year - 1
    E["rain_state"] = [rain_state(s, y) for s, y in zip(E.state, E.my)]
    E = E.merge(R[["state", "year", "departure_pct"]].rename(columns={"state": "rain_state", "year": "my"}), on=["rain_state", "my"], how="left")
    G = G.copy()
    G["g"] = G.growth_pct_article.fillna(G.growth_pct)
    G["rel_growth"] = G.g - G.groupby("fy_end_year").g.transform("median")
    E = E.merge(G[["state", "fy_end_year", "g", "rel_growth"]].rename(columns={"fy_end_year": "fy_end"}), on=["state", "fy_end"], how="left")
    E = E.merge(C[["year", "cpi_inflation_pct"]].rename(columns={"year": "cpi_year"}), on="cpi_year", how="left")
    E["poll_year"] = E.poll_end.dt.year
    E["nda_inc"] = E.incumbent_party.fillna("").str.contains("BJP|NDA").astype(int)
    return E


def within_corr(x, y, grp):
    xd = x - x.groupby(grp).transform("mean")
    yd = y - y.groupby(grp).transform("mean")
    if xd.std() == 0 or yd.std() == 0:
        return np.nan
    return float(np.corrcoef(xd, yd)[0, 1])


def perm_within(D, col, sign, rng, reps=REPS):
    """One-sided permutation p: shuffle `col` across states within each polling year. sign=+1 tests r>0, -1 tests r<0."""
    D = D.dropna(subset=[col])
    D = D[D.groupby("poll_year").ret.transform("size") > 1]
    obs = within_corr(D[col], D.ret, D.poll_year)
    vals = D[col].values.copy()
    idx = [np.where(D.poll_year.values == y)[0] for y in D.poll_year.unique()]
    hits = 0
    for _ in range(reps):
        v = vals.copy()
        for ix in idx:
            v[ix] = rng.permutation(v[ix])
        r = within_corr(pd.Series(v, index=D.index), D.ret, D.poll_year)
        hits += (sign * r >= sign * obs)
    return obs, (hits + 1) / (reps + 1), len(D)


def perm_years(D, col, sign, rng, reps=REPS):
    """Inflation varies by year only: permute year-level values across polling years."""
    D = D.dropna(subset=[col])
    obs = float(np.corrcoef(D[col], D.ret)[0, 1])
    yrs = D.cpi_year.unique()
    val = D.groupby("cpi_year")[col].first()
    hits = 0
    for _ in range(reps):
        m = dict(zip(yrs, rng.permutation(val.loc[yrs].values)))
        r = np.corrcoef(D.cpi_year.map(m), D.ret)[0, 1]
        hits += (sign * r >= sign * obs)
    return obs, (hits + 1) / (reps + 1), len(D)


def holm(ps):
    order = np.argsort(ps)
    adj = np.empty(len(ps))
    run = 0
    for k, i in enumerate(order):
        run = max(run, (len(ps) - k) * ps[i])
        adj[i] = min(run, 1)
    return adj


def per_sd_effect(D, col):
    """Change in return probability per SD of the exposure (linear probability, within-year demeaned), with a 95% CI."""
    D = D.dropna(subset=[col])
    x = (D[col] - D.groupby("poll_year")[col].transform("mean")) / D[col].std()
    y = D.ret - D.groupby("poll_year").ret.transform("mean")
    m = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HC1")
    b, (lo, hi) = m.params.iloc[1], m.conf_int().iloc[1]
    return b, lo, hi


def main(reps=REPS):
    E = pd.read_csv(ROOT / "data/elections/state_assembly_2004_2026.csv")
    R = pd.read_csv(ECO / "state_monsoon_rain.csv")
    G = pd.read_csv(ECO / "gsdp_nominal.csv")
    C = pd.read_csv(ECO / "india_cpi_inflation.csv")
    D = build(E, R, G, C)
    D["abs_rain"] = D.departure_pct.abs()
    rng = np.random.default_rng(2016)
    L = ["ECONOMIC VOTING (pre-registered in research/01_hypotheses.md section 16)",
         f"{len(D)} state elections with a yes/no incumbent outcome; returned {D.ret.mean():.0%}", ""]
    rA = perm_within(D, "departure_pct", +1, rng, reps)     # drier (lower) -> fewer returns: r > 0
    rB = perm_within(D, "rel_growth", +1, rng, reps)
    rC = perm_years(D, "cpi_inflation_pct", -1, rng, reps)
    rD = perm_within(D, "abs_rain", -1, rng, reps)
    adj = holm(np.array([rA[1], rB[1], rC[1]]))
    rows = []
    for lab, res, a, col, hyp in [("H16a rain departure (drier hurts)", rA, adj[0], "departure_pct", "r > 0"),
                                  ("H16b relative GSDP growth", rB, adj[1], "rel_growth", "r > 0"),
                                  ("H16c national CPI inflation", rC, adj[2], "cpi_inflation_pct", "r < 0"),
                                  ("H16d |rain departure| (secondary)", rD, np.nan, "abs_rain", "r < 0 (two-sided reported)")]:
        b, lo, hi = per_sd_effect(D, col) if col != "cpi_inflation_pct" else (np.nan, np.nan, np.nan)
        if col == "cpi_inflation_pct":
            X = D.dropna(subset=[col])
            m = sm.OLS(X.ret, sm.add_constant((X[col] - X[col].mean()) / X[col].std())).fit(cov_type="cluster", cov_kwds={"groups": X.cpi_year})
            b, (lo, hi) = m.params.iloc[1], m.conf_int().iloc[1]
        p_show = min(1, 2 * min(res[1], 1 - res[1])) if col == "abs_rain" else res[1]
        holds = (not np.isnan(a)) and a < 0.05 and abs(b) >= 0.05
        rows.append({"test": lab, "n": res[2], "r": res[0], "p_one_sided": res[1], "p_holm": a, "effect_per_sd": b, "lo": lo, "hi": hi})
        L.append(f"{lab:38s} n={res[2]:3d}  r={res[0]:+.3f} ({hyp})  p={p_show:.3f}" + ("" if np.isnan(a) else f"  Holm p={a:.3f}")
                 + f"  return prob. per SD {b:+.3f} [{lo:+.3f}, {hi:+.3f}]" + ("" if np.isnan(a) else f"  -> {'HOLDS UP' if holds else 'does not hold up'}"))
    L += ["", "Robustness: logit of return on all three exposures (standardised) + BJP/NDA incumbent, polls with all data:"]
    X = D.dropna(subset=["departure_pct", "rel_growth", "cpi_inflation_pct"])
    Z = X[["departure_pct", "rel_growth", "cpi_inflation_pct"]].apply(lambda s: (s - s.mean()) / s.std())
    Z["nda_inc"] = X.nda_inc
    try:
        m = sm.Logit(X.ret, sm.add_constant(Z)).fit(disp=0)
        ci = m.conf_int()
        for k in Z.columns:
            L.append(f"  {k:18s} coef {m.params[k]:+.2f} [{ci.loc[k, 0]:+.2f}, {ci.loc[k, 1]:+.2f}]  p={m.pvalues[k]:.3f}")
        L.append(f"  n = {len(X)} polls ({int(X.poll_year.min())}-{int(X.poll_year.max())})")
    except Exception as e:  # noqa
        L.append(f"  logit failed: {e}")
    L += ["", f"coverage: rain {D.departure_pct.notna().sum()}/{len(D)}, GSDP {D.rel_growth.notna().sum()}/{len(D)} "
              f"(FY2012-13..2022-23 only), CPI {D.cpi_inflation_pct.notna().sum()}/{len(D)}",
          "Link: CURIOSITY-LAB's monsoon chain (C1) found r = -0.02 for sitting MPs, Lok Sabha 1967-2019."]
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(rows).round(4).to_csv(OUT / "economic_voting_tests.csv", index=False)
    D[["key", "state", "poll_year", "ret", "nda_inc", "departure_pct", "rel_growth", "g", "cpi_inflation_pct"]].round(3).to_csv(
        OUT / "economic_voting_rows.csv", index=False)
    (OUT / "economic_voting_summary.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return D, rows


if __name__ == "__main__":
    main()
