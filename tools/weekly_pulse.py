"""Idea 10: weekly pulse. One dated note that says what needs attention this week.

Usage: .venv/bin/python tools/weekly_pulse.py [--today YYYY-MM-DD] [--print-only]
  --print-only  read-only run: print the note, write nothing (the audit runs with --no-write too). This is the mode
                for an unattended scheduled task.
Offline by default: it reads what is in the repo. Refreshing the channel inventories is a separate, slower step
(tools/run_inventories.sh) - see tools/weekly_pulse.md for the full loop.
Output: research/pulse/<date>.md
"""
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
today = sys.argv[sys.argv.index("--today") + 1] if "--today" in sys.argv else date.today().isoformat()
PRINT_ONLY = "--print-only" in sys.argv
soon = (date.fromisoformat(today) + timedelta(days=60)).isoformat()
out = [f"# Weekly pulse, {today}", ""]

# 1. forecasts and calls coming due
F = pd.read_csv(ROOT / "knowledge/forecasts.csv")
opn = F[F.outcome.isna()]
over = opn[opn.resolves_by < today]
due = opn[(opn.resolves_by >= today) & (opn.resolves_by <= soon)]
out += ["## Forecasts", f"- {len(F)} locked, {len(F) - len(opn)} resolved, {len(opn)} open."]
out += [f"- **Overdue:** `{r.id}` ({r.question}; resolve by {r.resolves_by}). Rule: {r.resolution_rule}" for r in over.itertuples()]
out += [f"- Due within 60 days: `{r.id}` ({r.resolves_by}, p = {r.p})" for r in due.itertuples()]
if over.empty and due.empty:
    nxt = opn.sort_values("resolves_by").iloc[0] if len(opn) else None
    out.append("- Nothing due in the next 60 days." + (f" Next: `{nxt.id}` on {nxt.resolves_by}." if nxt is not None else ""))
C = pd.read_csv(ROOT / "knowledge/predictions.csv")
cd = C[(C.status == "open") & (C.check_by < today)]
out += ["", "## Channel calls", f"- {len(C)} logged: " + ", ".join(f"{k} {v}" for k, v in C.status.value_counts().items()) + "."]
out += [f"- **Check now:** {r.date} {r.channel}: '{r.claim}' (check by {r.check_by})" for r in cd.itertuples()]

# 2. data freshness: newest dated video per studied channel
out += ["", "## Channel data freshness"]
for d in sorted((ROOT / "data/youtube").iterdir()):
    meta, inv = d / "videos_meta.csv", d / "videos_inventory.csv"
    if not inv.exists():
        continue
    iv = pd.read_csv(inv, dtype=str)
    newest = iv.approx_date.dropna()[iv.approx_date.dropna().str.match(r"^\d{4}-\d{2}")].max() if "approx_date" in iv else ""
    n = len(iv)
    age = (date.fromisoformat(today[:7] + "-01") - date.fromisoformat(newest[:7] + "-01")).days if newest else None
    flag = " **stale (newest upload > 1 month old): refresh the inventory**" if age is None or age > 31 else ""
    out.append(f"- {d.name}: {n} inventory rows, newest upload month {newest[:7] or 'unknown'}{flag}")

# 3. provenance audit
r = subprocess.run([PY, str(ROOT / "tools/audit_provenance.py")] + (["--no-write"] if PRINT_ONLY else []),
                   capture_output=True, text=True, cwd=ROOT)
tail = [l.strip() for l in r.stdout.splitlines() if __import__("re").match(r"(FAIL \d|values cross-checked)", l.strip())]
out += ["", "## Provenance audit", f"- exit code {r.returncode} ({'clean' if r.returncode == 0 else 'FAILURES - fix before the next dashboard upload'})"]
out += [f"- {l}" for l in tail]

# 4. what to do
out += ["", "## This week's to-do (generated)"]
todo = []
if len(over):
    todo.append("Resolve the overdue forecasts: fill `outcome` (1/0) and `resolved_on` in knowledge/forecasts.csv, then run tools/score_forecasts.py.")
if len(cd):
    todo.append("Score the due channel calls in knowledge/predictions.csv, then run tools/audit_provenance.py (it checks that dashboard/data/calls.csv matches).")
if r.returncode:
    todo.append("Fix the provenance failures listed above.")
todo.append("Skim new Lallantop uploads for dated, checkable calls and add them to knowledge/predictions.csv.")
out += [f"{i}. {t}" for i, t in enumerate(todo, 1)]

print("\n".join(out))
if not PRINT_ONLY:
    p = ROOT / "research/pulse" / f"{today}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(out) + "\n")
    print(f"\nwrote {p.relative_to(ROOT)}")
