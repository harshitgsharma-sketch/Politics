"""H12a/H12b: leave-one-election-out backtest of exit-poll correction rule R1 (pre-registered, section 12).

For each of the 11 elections in data/exit_polls/exit_polls_2024_2026.csv: fit R1 on the other 10, correct that
election's polls, and compare raw vs corrected for the poll leader:
  coverage  - does the leader's actual seat count fall inside the raw range / the corrected 80% range? (per poll)
  error     - |actual - midpoint| in % of House at poll-of-polls level (median across pollsters), raw vs corrected
Output: research/results/exit_poll_correction_summary.txt, research/results/exit_poll_correction_backtest.csv,
        research/results/exit_poll_rule.json (R1 fitted on all 11 elections: what exit-poll night uses)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from exitpoll import correct, fit, leader_rows, prepare  # noqa: E402

D = pd.read_csv(ROOT / "data/exit_polls/exit_polls_2024_2026.csv")
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


per_poll, per_el = [], []
for e in D.election.unique():
    model = fit(D[D.election != e])
    polls = D[D.election == e]
    C, pop = correct(polls, model)
    act = polls.dropna(subset=["actual"]).groupby("alliance").actual.first()
    total = polls.total_seats.iloc[0]
    for r in C[C.is_leader].itertuples():
        a = act.get(r.alliance)
        if a is None:
            continue
        per_poll.append({"election": e, "pollster": r.pollster, "alliance": r.alliance, "actual": a,
                         "raw_hit": r.raw_low <= a <= r.raw_high, "corr_hit": r.corr_low <= a <= r.corr_high,
                         "raw_err_pct": 100 * abs(a - r.raw_mid) / total, "corr_err_pct": 100 * abs(a - r.corr_mid) / total})
    lead = pop.iloc[0]
    a = act.get(lead.alliance)
    raw_lead = pop.sort_values("raw_mid", ascending=False).iloc[0]
    per_el.append({"election": e, "leader": lead.alliance, "actual": a, "raw_mid": lead.raw_mid, "corr_mid": lead.corr_mid,
                   "raw_err_pct": 100 * abs(a - lead.raw_mid) / total, "corr_err_pct": 100 * abs(a - lead.corr_mid) / total,
                   "corr_hit": lead.corr_low <= a <= lead.corr_high, "b_used_pct": lead.corr_mid / total * 100 - lead.raw_mid / total * 100,
                   "same_leader_raw": raw_lead.alliance == lead.alliance})
PP, PE = pd.DataFrame(per_poll), pd.DataFrame(per_el)
say("EXIT-POLL CORRECTION R1: leave-one-election-out backtest (pre-registered, research/01_hypotheses.md section 12)")
say(f"  {len(PE)} elections, {len(PP)} pollster leader projections")
say(f"H12a coverage of the leader's actual seats, per poll: raw range {PP.raw_hit.mean():.0%} ({PP.raw_hit.sum()}/{len(PP)}), "
    f"corrected 80% range {PP.corr_hit.mean():.0%} ({PP.corr_hit.sum()}/{len(PP)})")
h12a = PP.corr_hit.mean() >= 0.60 and PP.corr_hit.mean() > PP.raw_hit.mean()
say(f"     pre-registered bar: corrected >= 60% and above raw -> {'MET' if h12a else 'NOT MET'}")
better = int((PE.corr_err_pct < PE.raw_err_pct).sum())
say(f"H12b poll-of-polls leader error (% of House): raw median {PE.raw_err_pct.median():.1f}, corrected median {PE.corr_err_pct.median():.1f}; "
    f"corrected better in {better}/{len(PE)} elections (sign test p = {stats.binomtest(better, len(PE), 0.5).pvalue:.3f})")
h12b = better >= 7
say(f"     pre-registered bar: better in >= 7 of 11 -> {'MET' if h12b else 'NOT MET'}")
say(f"  verdict: R1 {'validated' if h12a and h12b else 'NOT validated: exit-poll night must show raw and corrected side by side with a warning'}")
say("")
say(PE.round(1).to_string(index=False))
full = fit(D)
say("")
say(f"R1 fitted on all {full['n_elections']} elections (used on exit-poll night): pooled b = {full['pooled_b']:+.1f}% of House; "
    f"80% half-width {full['half_width_pct']:.1f}% of House; pollster-specific b: " +
    ", ".join(f"{k} {v:+.1f}" for k, v in sorted(full["pollster_b"].items())))
out = ROOT / "research/results"
PP.to_csv(out / "exit_poll_correction_backtest.csv", index=False)
(out / "exit_poll_rule.json").write_text(json.dumps({**full, "fitted_on": "data/exit_polls/exit_polls_2024_2026.csv",
                                                     "validated": bool(h12a and h12b)}, indent=1) + "\n")
(out / "exit_poll_correction_summary.txt").write_text("\n".join(lines) + "\n")
