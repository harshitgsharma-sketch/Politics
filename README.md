# Indian politics 2016–2031: tested, sourced, scored

A research repo on Indian elections and political media. It is built so a reader can check every claim: what was predicted before the data were seen, where each number comes from, and how often the forecasts turn out right.

## How results are produced

1. **Pre-registration first.** Every test is written down in [`research/01_hypotheses.md`](research/01_hypotheses.md), with what would count as support or refutation, and committed *before* it is run. Changes made after seeing data are listed in that file's change log, each with its reason. A result that goes against a hypothesis is reported as it came out.
2. **Sources for every number.** Every value in `dashboard/data/` is mapped to a registered source in [`data/provenance/`](data/provenance/). `tools/audit_provenance.py` cross-checks what it can against independent material (ECI results via Wikipedia, the Delimitation Order, the repo's ledgers) and fails on a mismatch. Raw third-party text (transcripts, page caches) stays out of the repo; only titles and derived figures are committed.
3. **Blind coding.** Media titles are coded from a sheet that hides the channel and date, using a written [codebook](research/coding/codebook.md). So far one coder (Claude) did the coding. A second-coder study ([section 14](research/01_hypotheses.md)) measures how much the results depend on who codes, and the coding page is in [`research/coding/second_coder/`](research/coding/second_coder/index.html).
4. **Forecasts are locked and scored.** Probabilities go into [`knowledge/forecasts.csv`](knowledge/forecasts.csv) with a resolution rule and a date, are hashed in `knowledge/forecasts.lock`, and are never edited; updates are new rows. `tools/score_forecasts.py` and `tools/score_results.py` compute Brier and log scores as results come in.
5. **Checks on every change.** CI runs the provenance audit, a wording check for loaded language and unequal treatment of parties (`tools/wording_check.py`), the forecast scorer and the test suite.

## Limits to keep in mind

- Channel inventories come from each channel's own search results. They are not a census of uploads, so popular and recent videos are over-represented; every channel gets the same queries, so the bias is shared.
- Several samples are small: 27 interview openers, about 130 state elections, 11 exit-poll elections. Intervals are reported alongside p-values, and "not shown" is not the same as "shown not to exist".
- The 2027 seat models use past results only, with no polls. They are baselines to score, not predictions to bet on.
- Neutrality is a design goal: the same rules apply to every party, and the wording check enforces part of that. If you find a place where the repo treats one side differently, please open an issue.

## Where things are

| What | Where |
|---|---|
| Hypotheses, then results | [`research/01_hypotheses.md`](research/01_hypotheses.md), [`research/02_findings.md`](research/02_findings.md), [`research/results/`](research/results/) |
| Research log | [`research/00_research_log.md`](research/00_research_log.md) |
| State elections 2004–2026, seat-level tables for the 2027 states | [`data/elections/`](data/elections/README.md) |
| Locked forecasts and channel calls | [`knowledge/`](knowledge/README.md) |
| Delimitation simulator (static page) | [`dashboard/delimitation.html`](dashboard/delimitation.html) |
| Analysis scripts / tools | [`analysis/`](analysis/), [`tools/`](tools/) |

## Reproduce

```bash
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python tools/audit_provenance.py --no-write && .venv/bin/python -m pytest -q
```

Each analysis script writes its output to `research/results/`, and its docstring names its inputs. Scripts that fetch data (`tools/fetch_wiki.py`, `tools/fetch_econ.py`, `tools/media_tracker.py inventory`) are slow on purpose, so they stay within the sites' rate limits.
