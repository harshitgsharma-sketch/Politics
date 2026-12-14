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

## Scheduling

The weekly step can run as a Claude scheduled task (for example Mondays 09:00) with this prompt:

> In /Users/Personal/Documents/GitHub/Politics run `.venv/bin/python tools/weekly_pulse.py` and summarise the generated note in three lines. If anything is overdue or the audit fails, say so first. Do not edit, commit or push anything.
