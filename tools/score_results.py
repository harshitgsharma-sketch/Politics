#!/usr/bin/env python3
"""Results time: score everything on file for one election, in one command.

Usage: .venv/bin/python tools/score_results.py --state "Uttar Pradesh" --year 2027 --results results.csv --govt BJP [--slug ...] [--write]
  results.csv columns: party,seats   (ECI final result; one row per party, plus optional bloc rows such as NDA)
  --govt     the party of the chief minister sworn in after the result (decides the judgement rows)
  --write    fill outcome / resolved_on in knowledge/forecasts.csv for the rows scored here (review the printout first).
             Locked p values are never touched.
Scores:
  1. repo forecasts for that state and year (knowledge/forecasts.csv): outcome, Brier, log score
  2. raw and R1-corrected exit polls saved on exit-poll night (research/exit_polls_night/<slug>_*.csv): leader error, hit
  3. channel calls (knowledge/predictions.csv) that are open and name the state: listed for hand scoring
"""
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BLOCS = {"NDA": {"BJP", "AD(S)", "RLD", "SBSP", "NISHAD"}}  # UP 2027 NDA as fixed in the pre-registration


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def outcome_for(row, seats, govt, state):
    """1/0 for a ledger row, from its id pattern; None if the rule needs a human."""
    fid = row.id
    m = re.match(r".*-2027-(\w+)-majority-model$", fid)
    if m:
        party = m.group(1).upper()
        need = int(re.search(r"(\d+) or more of", row.resolution_rule).group(1))
        return int(seats.get(party, 0) >= need)
    m = re.match(r"up-2027-nda-seats-(lt150|150-201|202-250|gt250)$", fid)
    if m:
        n = seats.get("NDA", 0)
        lo, hi = {"lt150": (0, 149), "150-201": (150, 201), "202-250": (202, 250), "gt250": (251, 10_000)}[m.group(1)]
        return int(lo <= n <= hi)
    keeps = {"uttar-pradesh-2027": "BJP", "punjab-2027": "AAP", "gujarat-2027": "BJP", "karnataka-2028": "INC"}
    if fid in keeps:
        return int(govt == keeps[fid])
    return None


def main():
    state, year = arg("--state"), int(arg("--year"))
    res = pd.read_csv(arg("--results"))
    seats = dict(zip(res.party, res.seats))
    for bloc, members in BLOCS.items():
        if state == "Uttar Pradesh" and bloc not in seats:
            seats[bloc] = int(sum(seats.get(p, 0) for p in members))
    govt = arg("--govt")
    slug = arg("--slug", f"{year}-{state.lower().replace(' ', '-')}")
    F = pd.read_csv(ROOT / "knowledge/forecasts.csv", dtype={"outcome": "float"})
    stub = state.lower().replace(" ", "-")
    mine = F[F.id.str.contains(stub) & F.id.str.contains(str(year))]
    print(f"1. REPO FORECASTS for {state} {year}: {len(mine)} rows")
    scored = {}
    for r in mine.itertuples():
        o = outcome_for(r, seats, govt, state)
        if o is None:
            print(f"   {r.id}: needs a human ({r.resolution_rule})")
            continue
        scored[r.id] = o
        p = np.clip(r.p, 1e-3, 1 - 1e-3)
        print(f"   {r.id:40s} p={r.p:.2f} outcome={o}  Brier {(r.p - o) ** 2:.3f}  log {np.log(p if o else 1 - p):+.3f}")
    bands = mine[mine.id.str.startswith("up-2027-nda-seats-")]
    if len(bands) and all(b in scored for b in bands.id):
        print(f"   UP seat bands, multi-category Brier {sum((r.p - scored[r.id]) ** 2 for r in bands.itertuples()):.3f} (uniform 0.750)")
    night = ROOT / "research/exit_polls_night"
    cor = night / f"{slug}_corrected.csv"
    print(f"\n2. EXIT POLLS ({cor.relative_to(ROOT) if cor.exists() else 'none saved for ' + slug})")
    if cor.exists():
        C = pd.read_csv(cor)
        L = C[C.is_leader]
        rows = []
        for r in L.itertuples():
            a = seats.get(r.alliance)
            if a is None:
                continue
            rows.append({"pollster": r.pollster, "leader": r.alliance, "actual": a,
                         "raw_err_pct": 100 * abs(a - r.raw_mid) / r.total, "corr_err_pct": 100 * abs(a - r.corr_mid) / r.total,
                         "raw_hit": r.raw_low <= a <= r.raw_high, "corr_hit": r.corr_low <= a <= r.corr_high})
        R = pd.DataFrame(rows)
        if len(R):
            print(R.round(1).to_string(index=False))
            print(f"   raw: median error {R.raw_err_pct.median():.1f}% of House, {R.raw_hit.mean():.0%} of ranges hit; "
                  f"corrected: {R.corr_err_pct.median():.1f}%, {R.corr_hit.mean():.0%} hit")
            print("   Then append this election's rows, with actual seats, to data/exit_polls/exit_polls_2024_2026.csv.")
        else:
            print("   no leader alliance matches a row of results.csv; add bloc rows (e.g. NDA) to results.csv")
    P = pd.read_csv(ROOT / "knowledge/predictions.csv")
    due = P[(P.status == "open") & P.claim.str.contains(state, case=False)]
    print(f"\n3. CHANNEL CALLS naming {state}: {len(due)} open (score by hand in knowledge/predictions.csv)")
    for r in due.itertuples():
        print(f"   {r.date} {r.channel}: {r.claim}")
    if "--write" in sys.argv and scored:
        F2 = pd.read_csv(ROOT / "knowledge/forecasts.csv", dtype=str)
        for fid, o in scored.items():
            m = F2.id == fid
            if F2.loc[m, "outcome"].isna().all():
                F2.loc[m, "outcome"] = str(o)
                F2.loc[m, "resolved_on"] = date.today().isoformat()
        F2.to_csv(ROOT / "knowledge/forecasts.csv", index=False)
        print(f"\nwrote outcomes for {len(scored)} rows to knowledge/forecasts.csv; now run tools/score_forecasts.py")


if __name__ == "__main__":
    main()
