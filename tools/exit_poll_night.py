#!/usr/bin/env python3
"""Exit-poll night, one command: raw exit polls in, raw and R1-corrected ranges out.

Usage: .venv/bin/python tools/exit_poll_night.py <raw_polls.csv> [--slug 2027-uttar-pradesh]
  raw_polls.csv columns: election,total_seats,majority,pollster,alliance,proj_low,proj_high   (one row per pollster x alliance)
Writes research/exit_polls_night/<slug>_raw.csv and <slug>_corrected.csv and prints the poll of polls.
R1 is re-fitted on every election in data/exit_polls/exit_polls_2024_2026.csv (add each new election's actual seats there
after results, so the rule learns). The leave-one-out backtest (analysis/exit_poll_correction.py) did NOT validate R1 on
2024-26, so both columns are always shown, with a warning.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from exitpoll import correct, fit  # noqa: E402


def main(argv):
    src = Path(argv[1])
    raw = pd.read_csv(src)
    need = {"election", "total_seats", "majority", "pollster", "alliance", "proj_low", "proj_high"}
    missing = need - set(raw.columns)
    if missing:
        sys.exit(f"missing columns: {sorted(missing)}")
    if raw.election.nunique() != 1:
        sys.exit("one election per file")
    slug = argv[argv.index("--slug") + 1] if "--slug" in argv else re.sub(r"[^a-z0-9]+", "-", raw.election.iloc[0].lower()).strip("-")
    hist = pd.read_csv(ROOT / "data/exit_polls/exit_polls_2024_2026.csv")
    hist = hist[hist.election != raw.election.iloc[0]]
    model = fit(hist)
    rule = ROOT / "research/results/exit_poll_rule.json"
    validated = json.loads(rule.read_text()).get("validated", False) if rule.exists() else False
    C, pop = correct(raw, model)
    out = ROOT / "research/exit_polls_night"
    out.mkdir(parents=True, exist_ok=True)
    raw.to_csv(out / f"{slug}_raw.csv", index=False)
    C.round(1).to_csv(out / f"{slug}_corrected.csv", index=False)
    pop.round(1).to_csv(out / f"{slug}_poll_of_polls.csv", index=False)
    maj = raw.majority.iloc[0]
    print(f"{raw.election.iloc[0]}: {C.pollster.nunique()} pollsters; majority {maj} of {raw.total_seats.iloc[0]}")
    print(f"R1 fitted on {model['n_elections']} past elections: pooled leader correction {model['pooled_b']:+.1f}% of House, "
          f"80% half-width {model['half_width_pct']:.1f}% of House")
    if not validated:
        print("WARNING: R1 was not validated in the 2024-26 backtest (H12b failed). Treat the corrected column as a "
              "sensitivity check, not a forecast.")
    print("\nPoll of polls (median across pollsters)")
    for r in pop.itertuples():
        print(f"  {r.alliance:14s} raw mid {r.raw_mid:6.1f}   corrected {r.corr_mid:6.1f}  [{r.corr_low:.0f}-{r.corr_high:.0f}]"
              f"   {'majority' if r.corr_mid >= maj else ''}")
    print("\nPer pollster (leader only)")
    for r in C[C.is_leader].itertuples():
        print(f"  {r.pollster:26s} {r.alliance:12s} raw {r.raw_low:.0f}-{r.raw_high:.0f} -> corrected {r.corr_low:.0f}-{r.corr_high:.0f} "
              f"(b {r.b_pct:+.1f}% from {r.b_source})")
    print(f"\nwrote research/exit_polls_night/{slug}_*.csv")


if __name__ == "__main__":
    main(sys.argv)
