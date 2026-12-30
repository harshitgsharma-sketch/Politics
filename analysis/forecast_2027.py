"""2027 seat models, as pre-registered in research/01_hypotheses.md section 11 (committed 67eed28 before this file).

UP: probabilistic seat model (two baselines x two swing rules, empirical statewide and seat-level swing distributions).
Punjab, Uttarakhand, Goa, Manipur: simple uniform-swing model for "incumbent party wins a majority alone".

Usage: .venv/bin/python analysis/forecast_2027.py
Outputs: research/results/forecast_2027_summary.txt, research/results/forecast_2027.csv (one row per question),
         research/results/forecast_2027_up_seats.csv (simulated NDA seat distribution)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/results"
EL = ROOT / "data/elections"
N, SEED = 20000, 2027
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


# ------------------------------------------------------------------ incumbent margin change, all states 2004-2026
def incumbent_margin_changes(parties, elections):
    """d = (incumbent % - strongest other %) at t minus the same two parties' difference at t-1 (section 11)."""
    E = elections.sort_values(["state", "year", "poll_start"])
    out = []
    for st, g in E.groupby("state"):
        g = g.reset_index(drop=True)
        for i in range(1, len(g)):
            cur, prev = g.loc[i], g.loc[i - 1]
            inc = cur.incumbent_party
            if not isinstance(inc, str) or inc in ("PR", ""):
                continue
            pc = parties[(parties.key == cur.key) & parties.vote_pct.notna()].set_index("party").vote_pct
            pp = parties[(parties.key == prev.key) & parties.vote_pct.notna()].set_index("party").vote_pct
            pc, pp = pc[~pc.index.duplicated()], pp[~pp.index.duplicated()]
            if inc not in pc.index or inc not in pp.index:
                continue
            others = pc.drop(inc)
            if others.empty:
                continue
            rival = others.idxmax()
            if rival not in pp.index:
                continue
            out.append({"key": cur.key, "state": st, "incumbent": inc, "rival": rival,
                        "d": (pc[inc] - pc[rival]) - (pp[inc] - pp[rival])})
    return pd.DataFrame(out)


# ------------------------------------------------------------------ UP
sys.path.insert(0, str(ROOT / "analysis"))
NDA_NOW = {"Bharatiya Janata Party", "Apna Dal (Sonelal)", "Rashtriya Lok Dal", "Suheldev Bharatiya Samaj Party", "NISHAD Party"}
PDA_NOW = {"Samajwadi Party", "Indian National Congress", "Trinamool Congress"}
NDA_2022 = {"Bharatiya Janata Party", "Apna Dal (Sonelal)", "NISHAD Party"}
SP_2022 = {"Samajwadi Party", "Rashtriya Lok Dal", "Suheldev Bharatiya Samaj Party", "Indian National Congress"}
# statewide bloc vote shares (%) for the proportional rule. 2022: infobox alliance shares NDA 43.82, SP+ 36.60, moved to 2027
# alliances with RLD 2.85, SBSP 1.36 and INC 2.33 (ECI 2022 party shares). 2024: 'Indian general election in UP' infobox.
STATE_SHARE = {"2022": (43.82 + 2.85 + 1.36, 36.60 - 2.85 - 1.36 + 2.33), "2024": (43.69, 43.52)}


def bloc_margin(d, nda, pda):
    """Same top-two approximation as analysis/up_model.py: NDA minus PDA lead in pp, and a mask of clean seats."""
    wn, rn = d.winner_party.isin(nda), d.runner_party.isin(nda)
    wp, rp = d.winner_party.isin(pda), d.runner_party.isin(pda)
    lead = d.winner_pct - d.runner_pct
    m = pd.Series(np.nan, index=d.index)
    m[wn & rp] = lead[wn & rp]
    m[wp & rn] = -lead[wp & rn]
    m[wn & ~rp] = lead[wn & ~rp]
    m[wp & ~rn] = -lead[wp & ~rn]
    m[~wn & ~wp & rn] = -lead[~wn & ~wp & rn] - 5
    m[~wn & ~wp & rp] = lead[~wn & ~wp & rp] + 5
    clean = (wn & rp) | (wp & rn)
    nda_share = pd.Series(np.where(wn, d.winner_pct, np.where(rn, d.runner_pct, np.nan)), index=d.index)
    pda_share = pd.Series(np.where(wp, d.winner_pct, np.where(rp, d.runner_pct, np.nan)), index=d.index)
    other_held = ~wn & ~wp  # a third party holds the seat
    return m, clean, nda_share, pda_share, other_held


def up_model(D):
    a22 = pd.read_csv(ROOT / "data/up/ac2022.csv").sort_values("ac_no").reset_index(drop=True)
    s24 = pd.read_csv(ROOT / "data/up/ls2024_segments.csv").sort_values("ac_no").reset_index(drop=True)
    assert len(a22) == len(s24) == 403
    base = {}
    for name, d in [("2022", a22), ("2024", s24)]:
        m, c, ns, ps, oth = bloc_margin(d, NDA_NOW, PDA_NOW)
        base[name] = dict(m=m.values, clean=c.values, n=ns.values, p=ps.values, other=oth.values)
    # seat-level swing distribution 2022 -> 2024 in seats clean in both, with 2022-time alliances (as in up_model.py)
    m22_then, c22_then, *_ = bloc_margin(a22, NDA_2022, SP_2022)
    dd = (base["2024"]["m"] - m22_then.values)[c22_then.values & base["2024"]["clean"]]
    seat_dev = (dd - np.median(dd)) * 0.6
    rng = np.random.default_rng(SEED)
    seats = np.zeros(N, int)
    pda_seats = np.zeros(N, int)
    detail = []
    for k in range(N):
        bname = "2022" if rng.random() < 0.5 else "2024"
        b = base[bname]
        s = rng.choice(D) if bname == "2022" else rng.normal(0, 4)
        e = rng.choice(seat_dev, size=403, replace=True)
        if rng.random() < 0.5:
            rule = "uniform"
            m = b["m"] + s + e
        else:
            rule = "proportional"
            V, P = STATE_SHARE[bname]
            both = ~np.isnan(b["n"]) & ~np.isnan(b["p"])
            m = b["m"] + s + e
            prop = b["n"] * (V + s / 2) / V - b["p"] * (P - s / 2) / P + e
            m = np.where(both, prop, m)
        held_other = b["other"] & (m < 0) & (b["m"] < 0)  # third-party seats stay with the third party unless the NDA overtakes
        nda = (m > 0)
        seats[k] = int(nda.sum())
        pda_seats[k] = int((~nda & ~held_other).sum())
        if k < 2000:
            detail.append((bname, rule))
    return seats, pda_seats, seat_dev, base


# ------------------------------------------------------------------ small states
SMALL = {"Punjab": ("AAP", 59, 117), "Uttarakhand": ("BJP", 36, 70), "Goa": ("BJP", 21, 40), "Manipur": ("BJP", 31, 60)}


def seat_margin(r, party):
    """Incumbent party % minus best other % in one seat (section 11 rule); None if shares are missing."""
    if pd.isna(r.winner_pct) or pd.isna(r.runner_pct):
        return None
    if r.winner_party == party:
        return r.winner_pct - r.runner_pct
    if r.runner_party == party:
        return r.runner_pct - r.winner_pct
    return -(r.winner_pct - r.runner_pct) - 5


def small_state(S, st, party, need, house, D, rng):
    s22 = S[(S.state == st) & (S.year == 2022)].sort_values("ac_no")
    s17 = S[(S.state == st) & (S.year == 2017)].set_index("ac_no")
    flag = s22.totals_match_infobox.iloc[0]
    m = []
    missing_pct = 0
    for r in s22.itertuples():
        x = seat_margin(r, party)
        if x is None:  # shares missing: keep the seat's 2022 holder with a 5-point margin (flagged)
            missing_pct += 1
            x = 5.0 if r.winner_party == party else -5.0
        m.append(x)
    m = np.array(m)
    n_absent = house - len(m)  # seats the parsed table lacks count as lost (section 11)
    dev = []
    for r in s22.itertuples():
        if r.ac_no in s17.index:
            a, b = seat_margin(r, party), seat_margin(s17.loc[r.ac_no], party)
            if a is not None and b is not None:
                dev.append(a - b)
    return m, np.array(dev), flag, missing_pct, n_absent, s22


def main():
    P = pd.read_csv(EL / "state_assembly_parties.csv")
    E = pd.read_csv(EL / "state_assembly_2004_2026.csv")
    S = pd.read_csv(EL / "seat_results_2007_2022.csv")
    MC = incumbent_margin_changes(P, E)
    D = MC.d.values
    say("2027 SEAT MODELS (pre-registered in research/01_hypotheses.md section 11)")
    say(f"Incumbent statewide margin change between consecutive assembly polls, 2004-2026: n = {len(D)}, "
        f"median {np.median(D):+.1f} pp, mean {D.mean():+.1f}, sd {D.std(ddof=1):.1f}, 10-90% [{np.percentile(D,10):+.1f}, {np.percentile(D,90):+.1f}]")
    say("")
    rows = []
    seats, pda, dev, base = up_model(D)
    pm = (seats >= 202).mean()
    q = np.percentile(seats, [2.5, 10, 50, 90, 97.5]).astype(int)
    say("UTTAR PRADESH (403 seats, majority 202): NDA = BJP, AD(S), RLD, SBSP, NISHAD; PDA = SP + INC")
    for b in ("2022", "2024"):
        say(f"  baseline {b}: NDA leads in {(base[b]['m'] > 0).sum()} seats at zero swing")
    say(f"  seat-level swing sd (2022->24, centred, x0.6): {dev.std():.1f} pp over {len(dev)} seats")
    say(f"  P(NDA >= 202) = {pm:.2f}   P(PDA >= 202) = {(pda >= 202).mean():.2f}")
    say(f"  NDA seats: median {q[2]}, 80% interval {q[1]}-{q[3]}, 95% interval {q[0]}-{q[4]}")
    bands = [("lt150", seats < 150), ("150-201", (seats >= 150) & (seats <= 201)), ("202-250", (seats >= 202) & (seats <= 250)), ("gt250", seats > 250)]
    say("  bands: " + ", ".join(f"{n} {m.mean():.2f}" for n, m in bands))
    rows.append({"id": "up-2027-nda-majority-model", "state": "Uttar Pradesh", "p": round(pm, 2), "median": q[2], "lo80": q[1], "hi80": q[3]})
    for n, m in bands:
        rows.append({"id": f"up-2027-nda-seats-{n}", "state": "Uttar Pradesh", "p": round(m.mean(), 2)})
    pd.DataFrame({"nda_seats": seats, "pda_seats": pda}).to_csv(OUT / "forecast_2027_up_seats.csv", index=False)
    say("")
    rng = np.random.default_rng(SEED + 1)
    pooled = []
    prepared = {}
    for st, (party, need, house) in SMALL.items():
        prepared[st] = small_state(S, st, party, need, house, D, rng)
        pooled.extend(prepared[st][1])
    pooled = np.array(pooled)
    for st, (party, need, house) in SMALL.items():
        m, dev, flag, miss, absent, s22 = prepared[st]
        dev = dev if len(dev) >= 20 else pooled
        dev = dev - np.median(dev)
        sw = rng.choice(D, N)
        e = rng.choice(dev, (N, len(m)))
        won = ((m[None, :] + sw[:, None] + e) > 0).sum(1)
        p = (won >= need).mean()
        q = np.percentile(won, [10, 50, 90]).astype(int)
        held = int((m > 0).sum())
        say(f"{st.upper()} ({house} seats, majority {need}): incumbent party {party}, held {held} in 2022 on this table")
        say(f"  seat table: {len(s22)} rows (totals match infobox: {flag}); {miss} rows without vote shares; {absent} seats absent (counted as lost)")
        say(f"  seat-level deviation: {'own 2017->22' if len(prepared[st][1]) >= 20 else 'pooled'} ({len(dev)} values, sd {dev.std():.1f} pp)")
        say(f"  P({party} >= {need}) = {p:.2f}; {party} seats median {q[1]}, 80% interval {q[0]}-{q[2]}")
        say("")
        rows.append({"id": f"{st.lower()}-2027-{party.lower()}-majority-model", "state": st, "p": round(p, 2), "median": q[1], "lo80": q[0], "hi80": q[2]})
    say("Caveats: top-two seat shares only; third parties are held fixed; the statewide swing distribution pools every state")
    say("since 2004 (anti-incumbency, not this year's campaign); no polls are used. Read the numbers as structural base rates.")
    pd.DataFrame(rows).to_csv(OUT / "forecast_2027.csv", index=False)
    MC.to_csv(OUT / "incumbent_margin_changes.csv", index=False)
    (OUT / "forecast_2027_summary.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
