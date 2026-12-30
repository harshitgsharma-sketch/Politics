# Weekly pulse (idea 10)

The operational loop that keeps the forecast ledger, the channel calls and the provenance audit current.

## Every week (offline, about 5 seconds)

```bash
.venv/bin/python tools/weekly_pulse.py
```

This writes `research/pulse/<date>.md` with:
- forecasts overdue or due within 60 days;
- channel calls past their check date;
- the newest upload month in each channel inventory;
- the provenance audit result;
- a generated to-do list.

## Once a month (network, slow; YouTube rate-limits)

1. Refresh inventories: `sh tools/run_inventories.sh TheLallantop aajtak RepublicBharat ndtvindia ravishkumar.official`
2. Read the new Lallantop political uploads (built-in browser transcript panel; see the youtube-channel-insights skill). Log dated, checkable calls in `knowledge/predictions.csv`.
3. As events resolve, fill `outcome` and `resolved_on` in `knowledge/forecasts.csv`; then run `tools/score_forecasts.py`. Never edit a locked `p`: add a new row with a new date instead.
4. After changing anything in `dashboard/data/`, run `tools/audit_provenance.py`, and re-upload the dashboard only if it exits 0.

## Scheduling (read-only)

`--print-only` makes the weekly step read-only: it prints the note and writes nothing (the provenance audit inside it
runs with `--no-write`). That is the mode for an unattended Claude scheduled task. The owner creates the task; this
repo does not create it.

Suggested schedule: Mondays 09:00 local time. Task text:

> Read-only weekly pulse for the Politics research repo. In /Users/Personal/Documents/GitHub/Politics run
> `.venv/bin/python tools/weekly_pulse.py --print-only` and nothing else. Report in at most five lines: first anything
> overdue (forecasts past their resolve-by date, channel calls past their check date) or a non-zero audit exit code;
> then forecasts due within 60 days; then any channel inventory marked stale. Quote ids and dates exactly as printed.
> Do not edit, create, delete, commit or push any file, do not run any other command, do not fetch anything from the
> network, and do not resolve forecasts yourself: list what needs the owner.

To keep a dated copy of the note, run the script yourself without `--print-only`; it writes `research/pulse/<date>.md`.
