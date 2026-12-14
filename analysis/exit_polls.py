"""Idea 3 / H3b: how good are Indian exit polls? (11 elections, 2024-2026)

Reads data/exit_polls/exit_polls_2024_2026.csv and writes research/results/exit_polls_*.csv plus a printed summary.
Measures, per pollster x election:
  - winner_called: the alliance with the highest projected midpoint is the alliance that actually won most seats
  - covered: the actual tally falls inside the projected range (per alliance row)
  - winner_err: actual minus projected midpoint for the eventual winner, in seats and as % of the House
Pre-registered expectation: winners called mostly right; ranges badly under-covering; the winner's scale under-stated.
"""
import os
import numpy as np
import pandas as pd
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
df = pd.read_csv(os.path.join(ROOT, "data/exit_polls/exit_polls_2024_2026.csv"))
df = df.dropna(subset=["proj_low", "proj_high"]).copy()
df["mid"] = (df.proj_low + df.proj_high) / 2
df["width"] = df.proj_high - df.proj_low
df["covered"] = (df.actual >= df.proj_low) & (df.actual <= df.proj_high)
df["err"] = df.actual - df["mid"]
df["err_pct"] = 100 * df.err / df.total_seats
AGG = {"Poll of Polls", "Average", "Aggregate poll", "Overall Average"}
df["is_aggregate"] = df.pollster.isin(AGG)
df["is_axis"] = df.pollster.str.contains("Axis", case=False)

# actual winner per election = alliance with the most actual seats among listed rows
win = df.groupby("election").apply(lambda g: g.loc[g.actual.idxmax(), "alliance"]).rename("winner")
df = df.join(win, on="election")

per_poll = []
for (e, p), g in df.groupby(["election", "pollster"]):
    if len(g) < 2:
        continue
    called = g.loc[g["mid"].idxmax(), "alliance"]
    w = g[g.alliance == g.winner.iloc[0]]
    per_poll.append({
        "election": e, "pollster": p, "is_axis": g.is_axis.iloc[0], "is_aggregate": g.is_aggregate.iloc[0],
        "winner": g.winner.iloc[0], "called": called, "winner_called": called == g.winner.iloc[0],
        "winner_err": float(w.err.iloc[0]) if len(w) else np.nan,
        "winner_err_pct": float(w.err_pct.iloc[0]) if len(w) else np.nan,
        "all_covered": bool(g.covered.all()), "rows_covered": int(g.covered.sum()), "rows": len(g),
        "mean_abs_err_pct": float(g.err_pct.abs().mean()),
    })
pp = pd.DataFrame(per_poll)
ind = pp[~pp.is_aggregate]

out = os.path.join(ROOT, "research/results")
os.makedirs(out, exist_ok=True)
pp.to_csv(os.path.join(out, "exit_polls_by_pollster_election.csv"), index=False)

by_el = ind.groupby("election").agg(polls=("pollster", "size"), winner_called=("winner_called", "mean"),
                                    median_winner_err_pct=("winner_err_pct", "median"),
                                    any_range_covers_all=("all_covered", "any")).reset_index()
by_el.to_csv(os.path.join(out, "exit_polls_by_election.csv"), index=False)

lines = []
P = lines.append
P(f"Pollster-election pairs (excluding aggregates): {len(ind)} across {ind.election.nunique()} elections")
P(f"Winner called correctly: {ind.winner_called.mean():.0%} ({ind.winner_called.sum()}/{len(ind)})")
rows = df[~df.is_aggregate]
P(f"Alliance rows where the actual tally fell inside the stated range: {rows.covered.mean():.0%} ({rows.covered.sum()}/{len(rows)})")
P(f"Polls whose ranges covered every alliance: {ind.all_covered.mean():.0%}")
we = ind.winner_err_pct.dropna()
P(f"Winner's seats vs projected midpoint: median {we.median():+.1f}% of House; under-stated in {(we > 0).mean():.0%} of polls")
# sign test across elections (one value per election: median error) -> independence at election level
el_med = ind.groupby("election").winner_err_pct.median()
k = int((el_med > 0).sum()); n = int((el_med != 0).sum())
P(f"Elections where the median poll under-stated the winner: {k}/{n}; sign test p = {stats.binomtest(k, n, 0.5).pvalue:.3f}")
ax = ind[ind.is_axis]; oth = ind[~ind.is_axis]
P(f"Axis My India: winner called {ax.winner_called.mean():.0%} ({ax.winner_called.sum()}/{len(ax)}), mean |err| {ax.mean_abs_err_pct.mean():.1f}% of House")
P(f"Other pollsters: winner called {oth.winner_called.mean():.0%} ({oth.winner_called.sum()}/{len(oth)}), mean |err| {oth.mean_abs_err_pct.mean():.1f}% of House")
# Axis vs field, paired by election: Axis |err| minus median of others
paired = []
for e, g in ind.groupby("election"):
    a = g[g.is_axis]
    if len(a):
        paired.append(a.mean_abs_err_pct.iloc[0] - g[~g.is_axis].mean_abs_err_pct.median())
paired = np.array(paired)
if len(paired) >= 3:
    P(f"Axis minus field-median |err| (pp of House), {len(paired)} elections: mean {paired.mean():+.1f}; Wilcoxon p = {stats.wilcoxon(paired).pvalue:.3f}")
P("")
P(by_el.to_string(index=False))
txt = "\n".join(lines)
open(os.path.join(out, "exit_polls_summary.txt"), "w").write(txt + "\n")
print(txt)
