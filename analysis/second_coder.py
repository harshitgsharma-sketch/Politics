"""Second coder: agreement and the H2/H4 re-runs (research/01_hypotheses.md section 14).

Usage: .venv/bin/python analysis/second_coder.py [--titles research/coding/second_coder_titles.csv]
                                                 [--openers research/coding/second_coder_openers.csv]
Inputs: the owner's downloads from research/coding/second_coder/index.html, plus the first coder's
title_codes.csv / interview_openers.csv. Until the owner's files exist the script says so and exits 0.
Output: research/results/second_coder_summary.txt
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
COD = ROOT / "research/coding"
CH = ["TheLallantop", "aajtak", "RepublicBharat", "ndtvindia", "ravishkumar.official"]
VEC = ["gov_crit", "gov_fav", "opp_crit", "opp_fav"]
BAR = 0.60


def kappa(x, y):
    x, y = pd.Series(x).astype(str).values, pd.Series(y).astype(str).values
    cats = sorted(set(x) | set(y))
    po = (x == y).mean()
    pe = sum((x == c).mean() * (y == c).mean() for c in cats)
    return po, (po - pe) / (1 - pe) if pe < 1 else np.nan


def kappa_ci(x, y, reps=2000, seed=2028):
    x, y = np.asarray(x).astype(str), np.asarray(y).astype(str)
    rng = np.random.default_rng(seed)
    ks = []
    for _ in range(reps):
        i = rng.integers(0, len(x), len(x))
        ks.append(kappa(x[i], y[i])[1])
    ks = np.array(ks, float)
    ks = ks[~np.isnan(ks)]
    return (np.percentile(ks, 2.5), np.percentile(ks, 97.5)) if len(ks) else (np.nan, np.nan)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def prep(D):
    D = D.copy()
    for c in ["gov", "opp"]:
        D[c] = D[c].astype(int)
    D["gov_crit"], D["gov_fav"] = (D.gov == -1).astype(int), (D.gov == 1).astype(int)
    D["opp_crit"], D["opp_fav"] = (D.opp == -1).astype(int), (D.opp == 1).astype(int)
    return D[D.topic != "non"]


def h2a(P):
    tab = pd.crosstab(P.channel, P.gov)
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    return chi2, p, np.sqrt(chi2 / (tab.values.sum() * (min(tab.shape) - 1)))


def centroid_dist(P):
    M = P.groupby("channel")[VEC].mean().reindex(CH)
    return np.sqrt(((M - M.mean()) ** 2).sum(1))


def h2d(P, reps=2000, seed=2026):
    rng = np.random.default_rng(seed)
    d0 = centroid_dist(P)
    closest = [centroid_dist(pd.concat([g.sample(len(g), replace=True, random_state=int(rng.integers(1e9)))
                                        for _, g in P.groupby("channel")])).idxmin() for _ in range(reps)]
    return d0.idxmin(), d0["TheLallantop"], (pd.Series(closest) == "TheLallantop").mean()


def h4(D):
    k, n = int(D.adversarial.sum()), len(D)
    a = D[D.bloc == "NDA"].adversarial
    b = D[D.bloc != "NDA"].adversarial
    p1, p0 = a.mean(), b.mean()
    se = np.sqrt(p1 * (1 - p1) / len(a) + p0 * (1 - p0) / len(b))
    d = p1 - p0
    tost = max(stats.norm.sf((d + 0.20) / se), stats.norm.cdf((d - 0.20) / se)) if se > 0 else np.nan
    return k, n, stats.binomtest(k, n, 0.5).pvalue, p1, p0, tost


def run(titles_f, openers_f, reps=2000):
    L = ["SECOND CODER: agreement and re-runs (pre-registered in research/01_hypotheses.md section 14)", ""]
    key = pd.read_csv(COD / "title_sample_key.csv", dtype=str)
    first = pd.read_csv(COD / "title_codes.csv", dtype={"code_id": str})
    have_t, have_o = Path(titles_f).exists(), Path(openers_f).exists()
    if not have_t and not have_o:
        L.append("awaiting the second coder's files (research/coding/second_coder_titles.csv, second_coder_openers.csv).")
        L.append("Open research/coding/second_coder/index.html, code, download both CSVs into research/coding/, re-run.")
        return L
    flags = {}
    if have_t:
        sample = pd.read_csv(COD / "second_coder_sample.csv", dtype=str)
        sec = pd.read_csv(titles_f, dtype={"code_id": str}).dropna(subset=["gov", "opp", "topic"])
        sec = sec[sec.code_id.isin(sample.code_id)]
        J = sec.merge(first, on="code_id", suffixes=("_2", "_1"))
        L.append(f"TITLES: {len(J)} of {len(sample)} sample titles double-coded")
        for c in ["gov", "opp", "topic"]:
            a, b = J[c + "_1"].astype(str).str.replace(r"\.0$", "", regex=True), J[c + "_2"].astype(str).str.replace(r"\.0$", "", regex=True)
            po, k = kappa(a, b)
            lo, hi = kappa_ci(a, b, reps)
            prev = (a != "0").mean() if c != "topic" else np.nan
            flags[c] = k
            L.append(f"  {c:6s} agreement {po:.0%}  kappa {k:.2f} [{lo:.2f}, {hi:.2f}]  {'>= bar' if k >= BAR else 'BELOW the 0.60 bar'}"
                     + (f"  (first coder non-zero in {prev:.0%})" if c != "topic" else ""))
            L.append("    confusion (rows first coder, columns second):\n" + "\n".join(
                "      " + s for s in pd.crosstab(a, b).to_string().splitlines()))
        if flags["gov"] < BAR:
            L.append("  -> gov kappa below 0.60: every H2 stance claim is labelled coder-dependent")
        # re-runs
        D = key.merge(first, on="code_id")
        agree = J[(J.gov_1.astype(int) == J.gov_2.astype(int)) & (J.opp_1.astype(int) == J.opp_2.astype(int)) & (J.topic_1 == J.topic_2)]
        drop = set(J.code_id) - set(agree.code_id)
        A = D[~D.code_id.isin(drop)]
        B = D.set_index("code_id")
        sub = J.set_index("code_id")[["gov_2", "opp_2", "topic_2"]].rename(columns=lambda c: c[:-2])
        B.update(sub)
        B = B.reset_index()
        L.append("")
        L.append("H2 re-runs on the 800 titles (pre-registered: a = drop disagreements, b = second coder's codes substituted)")
        for lab, X in [("original", D), ("(a) agreed", A), ("(b) substituted", B)]:
            P = prep(X)
            chi2, p, V = h2a(P)
            cl, dl, share = h2d(P, reps)
            L.append(f"  {lab:16s} n={len(P):3d}  H2a chi2={chi2:6.1f} p={p:.2g} V={V:.2f}  "
                     f"H2d closest={cl}, Lallantop distance {dl:.3f}, P(closest) {share:.0%}")
        L.append("  verdict change: H2a flips if p >= 0.05; H2d changes if the Lallantop's P(closest) < 50%")
        L.append("")
    if have_o:
        O1 = pd.read_csv(COD / "interview_openers.csv", dtype={"video_id": str}).dropna(subset=["adversarial"])
        O2 = pd.read_csv(openers_f, dtype={"video_id": str})
        O2 = O2[O2.cant_code.fillna(0).astype(int) == 0].dropna(subset=["adversarial", "damaging_issue"])
        J = O2.merge(O1, on="video_id", suffixes=("_2", "_1"))
        L.append(f"OPENERS: {len(J)} of {len(O1)} codable interviews double-coded")
        for c in ["adversarial", "damaging_issue"]:
            a, b = J[c + "_1"].astype(int), J[c + "_2"].astype(int)
            po, k = kappa(a, b)
            lo, hi = kappa_ci(a, b, reps)
            flags[c] = k
            L.append(f"  {c:15s} agreement {po:.0%}  kappa {k:.2f} [{lo:.2f}, {hi:.2f}]  {'>= bar' if k >= BAR else 'BELOW the 0.60 bar'}")
        if flags["adversarial"] < BAR:
            L.append("  -> adversarial kappa below 0.60: H4a/H4b are labelled coder-dependent")
        ag = J[(J.adversarial_1.astype(int) == J.adversarial_2.astype(int))]
        S = O1.set_index("video_id")
        S.update(J.set_index("video_id")[["adversarial_2"]].rename(columns={"adversarial_2": "adversarial"}))
        L.append("H4 re-runs (a = agreed openers only, b = second coder's codes substituted)")
        for lab, X in [("original", O1), ("(a) agreed", O1[O1.video_id.isin(ag.video_id) | ~O1.video_id.isin(J.video_id)]),
                       ("(b) substituted", S.reset_index())]:
            X = X.assign(adversarial=X.adversarial.astype(int))
            k, n, p, p1, p0, tost = h4(X)
            lo, hi = wilson(k, n)
            L.append(f"  {lab:16s} H4a {k}/{n} = {k / n:.0%} [{lo:.0%}, {hi:.0%}] binomial p={p:.2f}   "
                     f"H4b NDA {p1:.0%} vs others {p0:.0%}, TOST p={tost:.2f} -> {'equivalent' if tost < 0.05 else 'equivalence not shown'}")
    return L


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles", default=str(COD / "second_coder_titles.csv"))
    ap.add_argument("--openers", default=str(COD / "second_coder_openers.csv"))
    ap.add_argument("--out", default=str(ROOT / "research/results/second_coder_summary.txt"))
    ap.add_argument("--reps", type=int, default=2000)
    a = ap.parse_args()
    lines = run(a.titles, a.openers, a.reps)
    print("\n".join(lines))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
