"""Idea 3: forecast ledger. Scores our own locked forecasts and the tracked channel calls, and runs the
retro benchmark (H3b): relayed exit polls vs a naive incumbency base rate vs a coin flip.

Usage: .venv/bin/python tools/score_forecasts.py [--today YYYY-MM-DD]
Inputs:  knowledge/forecasts.csv (outcome 1/0 once resolved), knowledge/predictions.csv (status hit/miss/open),
         data/exit_polls/exit_polls_2024_2026.csv, dashboard/data/assembly.csv
Output:  research/results/forecast_scores.txt
Scoring: Brier = (p - outcome)^2, lower is better (0.25 = coin flip); log score = ln(p of what happened).
         The four 2029 'scenario-*' rows are one 4-way forecast and get a multi-category Brier.
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
today = sys.argv[sys.argv.index("--today") + 1] if "--today" in sys.argv else date.today().isoformat()
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def brier(p, o):
    return (np.asarray(p, float) - np.asarray(o, float)) ** 2


def logscore(p, o):
    p = np.clip(np.asarray(p, float), 1e-3, 1 - 1e-3)
    o = np.asarray(o, float)
    return np.log(np.where(o == 1, p, 1 - p))


# ------------------------------------------------------------------ A. our own ledger
F = pd.read_csv(ROOT / "knowledge/forecasts.csv", dtype={"outcome": "float"})
say(f"FORECAST LEDGER as of {today}: {len(F)} locked forecasts")
res = F[F.outcome.notna()]
opn = F[F.outcome.isna()]
over = opn[opn.resolves_by < today]
say(f"  resolved {len(res)}, open {len(opn)}, overdue for resolution {len(over)}")
for r in over.itertuples():
    say(f"  OVERDUE {r.id}: '{r.question}' (resolve by {r.resolves_by}) - rule: {r.resolution_rule}")
nxt = opn[opn.resolves_by >= today].sort_values("resolves_by").head(5)
say("  next to resolve: " + "; ".join(f"{r.id} ({r.resolves_by}, p={r.p})" for r in nxt.itertuples()))
SETS = F.notes.fillna("").str.extract(r"set=([\w-]+)")[0]
binary = res[~res.id.str.startswith("scenario-") & SETS.loc[res.index].isna()]
if len(binary):
    say(f"  binary: mean Brier {brier(binary.p, binary.outcome).mean():.3f}, mean log score {logscore(binary.p, binary.outcome).mean():.3f} (n={len(binary)})")
    bins = pd.cut(binary.p, [0, .2, .4, .6, .8, 1.0])
    cal = binary.groupby(bins, observed=True).agg(n=("p", "size"), mean_p=("p", "mean"), hit=("outcome", "mean"))
    say("  calibration:\n" + cal.round(2).to_string())
sc = F[F.id.str.startswith("scenario-")]
assert abs(sc.p.sum() - 1) < 1e-9, "scenario probabilities must sum to 1"
if sc.outcome.notna().all():
    say(f"  2029 scenarios multi-category Brier: {brier(sc.p, sc.outcome).sum():.3f} (uniform guess = 0.75)")
else:
    say(f"  2029 scenarios: unresolved; a uniform 4-way guess would score 0.750 multi-category Brier")
for name, g in F[SETS.notna()].groupby(SETS[SETS.notna()]):
    assert abs(g.p.sum() - 1) < 1e-9, f"set {name}: probabilities must sum to 1"
    if g.outcome.notna().all():
        say(f"  set {name}: multi-category Brier {brier(g.p, g.outcome).sum():.3f} (uniform guess = {1 - 1 / len(g):.3f})")
    else:
        say(f"  set {name}: {len(g)} bands, unresolved")
say("")

# ------------------------------------------------------------------ B. channel calls
C = pd.read_csv(ROOT / "knowledge/predictions.csv")
say(f"CHANNEL CALLS (knowledge/predictions.csv): {len(C)} logged")
for ch, g in C.groupby(C.channel.str.split(" ").str[0]):
    vc = g.status.value_counts()
    k, m = vc.get("hit", 0), vc.get("miss", 0)
    say(f"  {ch}: hit {k}, miss {m}, open {vc.get('open', 0)}" + (f"; hit rate {k / (k + m):.0%} of {k + m} scored" if k + m else ""))
due = C[(C.status == "open") & (C.check_by < today)]
for r in due.itertuples():
    say(f"  DUE: {r.date} '{r.claim}' (check by {r.check_by})")
say("  caution: these are calls we happened to log while studying the channel, not a census of its calls")
say("")

# ------------------------------------------------------------------ C. retro benchmark H3b
INC = {  # election -> (incumbent alliance label in the exit-poll file, incumbent returned?)
    "2024 Indian general election": ("NDA", 1),
    "2024 Haryana Legislative Assembly election": ("BJP", 1),
    "2024 Maharashtra Legislative Assembly election": ("Mahayuti", 1),
    "2024 Jharkhand Legislative Assembly election": ("MGB", 1),
    "2025 Bihar Legislative Assembly election": ("NDA", 1),
    "2025 Delhi Legislative Assembly election": ("AAP", 0),
    "2026 Assam Legislative Assembly election": ("NDA", 1),
    "2026 Kerala Legislative Assembly election": ("LDF", 0),
    "2026 Tamil Nadu Legislative Assembly election": ("SPA", 0),
    "2026 West Bengal Legislative Assembly election": ("AITC+", 0),
}
E = pd.read_csv(ROOT / "data/exit_polls/exit_polls_2024_2026.csv")
E["mid"] = (E.proj_low + E.proj_high) / 2
A = pd.read_csv(ROOT / "dashboard/data/assembly.csv")
A = A[A.incumbent_returned.isin(["yes", "no"])]
rows = []
for el, (inc, out) in INC.items():
    yr = int(el[:4])
    g = E[E.election == el].dropna(subset=["mid"])
    calls = []
    for _, pg in g.groupby("pollster"):
        if inc in set(pg.alliance) and len(pg) > 1:
            top = pg.loc[pg.mid.idxmax(), "alliance"]
            calls.append(1.0 if top == inc else 0.0)
    p_exit = np.mean(calls) if calls else np.nan
    prior = A[A.year < yr]
    p_base = (prior.incumbent_returned == "yes").mean()
    rows.append({"election": el, "incumbent": inc, "returned": out, "n_polls": len(calls),
                 "p_exit": p_exit, "p_base": p_base, "p_coin": 0.5})
R = pd.DataFrame(rows)
say("H3b RETRO BENCHMARK: probability that the incumbent is returned, 10 elections 2024-2026 (J&K had no incumbent govt)")
say("  p_exit = share of pollsters whose projection midpoint put the incumbent first; p_base = incumbent return rate in")
say("  all earlier assembly elections since 2016 (dashboard/data/assembly.csv); p_coin = 0.5")
for r in R.itertuples():
    say(f"  {r.election[:4]} {r.election[5:].replace(' Legislative Assembly election', ''):24s} returned={r.returned}  "
        f"exit {r.p_exit:.2f} (n={r.n_polls})  base {r.p_base:.2f}")
for col in ["p_exit", "p_base", "p_coin"]:
    ok = R[col].notna()
    acc = "n/a" if col == "p_coin" else f"{((R.loc[ok, col] > .5) == (R.loc[ok, 'returned'] == 1)).mean():.0%}"
    say(f"  {col:7s} mean Brier {brier(R.loc[ok, col], R.loc[ok, 'returned']).mean():.3f}   mean log score "
        f"{logscore(R.loc[ok, col], R.loc[ok, 'returned']).mean():+.3f}   winner-side accuracy {acc}")
say("  seat-range calibration of the same polls is in research/results/exit_polls_summary.txt (11% of ranges contained the result)")
(ROOT / "research/results").mkdir(parents=True, exist_ok=True)
(ROOT / "research/results/forecast_scores.txt").write_text("\n".join(lines) + "\n")
R.assign(election=R.election.str.replace(" Legislative Assembly election", "").str.replace(" Indian general election", " Lok Sabha"))\
 .round(3).to_csv(ROOT / "research/results/forecast_benchmark.csv", index=False)
