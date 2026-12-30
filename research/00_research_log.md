# Research log: expanding the Politics repo (10 ideas)

Started 2026-12-12. Phase 1 (research, hypotheses, feasibility) is in progress. Phase 2 (building) has not started.

## Feasibility findings so far

| Need | Finding | Consequence |
|---|---|---|
| Python stats | System Python 3.9 has no pandas. A local `.venv/` (gitignored) now has pandas 2.3, statsmodels 0.14, scipy, matplotlib | Run analysis with `.venv/bin/python` |
| Exact video dates | The inventory gives only the year for videos older than 12 months. A plain-HTTP watch-page fetch returns `publishDate`, `viewCount`, `lengthSeconds`, `keywords` and `category` (tested on `TlvKX41DFEM` → 2024-01-18) | Enrich all long-form inventory rows with exact dates in a background job (~2.5K fetches, throttled). Needed for idea 1 (the pre/post 2026-01-05 split) |
| Full transcripts on disk | The transcript panel loads in the built-in browser, but POSTing from youtube.com to a local sink (`tools/transcript_sink.py`, 127.0.0.1:8765) fails with "Failed to fetch". Chrome blocks public-to-localhost requests (private network access) | Compute features **inside the page**: return the opening question plus keyword/lexicon counts as compact JSON, then store those derived rows. The sink is kept in case a later workaround appears |
| Seat-level election data | LokDhaba (TCPD) refuses connections from this machine. The Wikipedia API is rate-limited, but `index.php?action=raw` works: the UP 2022 article has a full "Results by constituency" table (winner, runner-up, margin) citing ECI pages. results.eci.gov.in is reachable | Idea 5: parse Wikipedia raw tables for UP 2017/2022 AC and LS 2024, spot-checked against ECI |
| Raw transcripts in a public repo | The repo is PUBLIC | `data/transcripts/` and `data/cache/` are gitignored; only derived stats get committed |

## Delimitation (idea 6): facts gathered (PRS, Wikipedia; checked 2026-12-12)

- Constitution (132nd Amendment) Bill 2026: the Lok Sabha goes from **543 to 824**, with **every state and UT up 50%, rounding up**. UP 80→120, Bihar 40→60, TN 39→59, Kerala 20→30, Maharashtra 48→72, WB 42→63, etc. State shares are **frozen until 2051** (in effect the 1971 shares). The cap rises from 550 to 850. A majority becomes 413.
- Assemblies also go up 50% (UP 403→605). PRS flags the Art 170 integral-multiple conflict (Rajasthan 300 assembly seats vs 38 LS seats).
- Constituencies are redrawn on the latest published census when the bill commences (2011 if immediate). The SC/ST reservation basis was not found. Women get one third of seats for 15 years, starting after the first delimitation. Whether any of this applies in 2029 is **unresolved**.
- Votes: LS 363–166 on 1 Dec 2026; RS 177–65 on 3 Dec (one source says 2 Dec). The 14-state ratification threshold was reached on about 10 Dec (ThePrint). Kerala rejected. Presidential assent is pending.
- PRS's counterfactual using 2027 populations scaled to 824 seats: UP 137 (bill: 120), Bihar 75 (60), TN 43 (59), Kerala 21 (30). TN is 32% over-represented and Bihar 22% under-represented.
- **The idea changes because of this:** the bill does *not* move seats north. The calculator should therefore compare three regimes: the frozen ×1.5 bill, a 2011-census apportionment and a 2027-projection apportionment. It should then run the 2029 scenarios on each regime. The real swing story is inside states (redrawn boundaries, reserved seats, women's rotation), not between them.

## Cash transfers to women (idea 7): literature scan

- Only journalism so far (The Quint, The Wire, IDS blog). The descriptive pattern: incumbents won the next election after launching a women's cash scheme in Assam, MP 2023, Jharkhand 2024 and Maharashtra 2024. Counter-examples: Andhra 2024 (Jagan) and at least one 2023 loss. No causal study found yet. A Kent working paper ("Cash for Votes: Evidence from India") is a lead to read.
- Plan: expand `assembly.csv` from 55 rows to every state election from 2004 to 2026, code the scheme's existence, timing and size, and test the incumbent-return rate with controls (GDP growth, alliance changes). Use a falsification check: schemes launched after the election, or ones that are not cash.

## Still to do in phase 1

1. Write per-idea hypotheses with falsification criteria and pre-registered tests, for ideas 1–10.
2. Choose comparison channels for idea 2 (pro-government Hindi, opposition-leaning, English, regional) and run `inventory.py` on each.
3. Exact-date enrichment job (watch pages).
4. In-page transcript feature extractor (opening question, lexicons for caste, nationalism and criticism of government vs opposition).

## 2026-12-30: foundations and the bigger election dataset (PR group A)

- CI (`.github/workflows/ci.yml`): provenance audit, forecast scorer and pytest on every push and PR, from `requirements-dev.txt`. The raw Wikipedia cache stays gitignored; CI reads the parsed infobox fields committed in `data/provenance/wiki_infoboxes.json`, and the audit gives byte-identical output with or without the cache.
- `data/elections/`: 138 state assembly elections 2004-2026 at state level plus seat-level winner/runner-up tables for the five early-2027 states (2007-2022). Built from Wikipedia raw wikitext (the API returns HTTP 429 here; LokDhaba refuses connections), every row traced to its article and a SHA-256 of the text parsed. 36 hand corrections, each with a reason, in `assembly_overrides.csv`. Incumbency coding agrees with the curated `dashboard/data/assembly.csv` on all 55 overlapping elections.
- Seat-level quality varies by article layout; each election carries `eci_cited` and `totals_match_infobox` flags (13 of 20 elections match the infobox party totals exactly). See `data/elections/README.md`.
- Weekly pulse gained `--print-only` (writes nothing) for an unattended, read-only scheduled task; the task text is in `tools/weekly_pulse.md`.

## 2026-12-30: 2027 forecasts, exit-poll night and H7 for 2027 (PR group B)

- Pre-registered sections 11-13 (commit 67eed28), then locked nine model forecasts (96b1b12). The ECI had not announced the 2027 schedule on 2026-12-30; terms end Manipur 13 Mar, Goa 14 Mar, Punjab 16 Mar, Uttarakhand 28 Mar and UP 22 May 2027.
- Exit-poll rule R1 backtested: not validated (H12b missed, 6/11). `tools/exit_poll_night.py` shows raw and corrected side by side; `tools/score_results.py` scores every forecast row, exit poll and open channel call for a state once results are in.
- Cash transfers coded for all 2016-2026 state elections and the 2027 states.

## 2026-12-30: second-coder kit and media stance tracker (PR group C)

- `research/coding/second_coder/index.html`: 80 blind titles and 27 interview openers for the owner to code, with the codebook. `analysis/second_coder.py` computes κ and re-runs H2 and H4 when the owner's two CSV files arrive. Until then it reproduces the original numbers.
- Media tracker: ten channels (five Hindi, three English siblings, ABP Sanjha and Puthiya Thalaimurai), Jul–Dec 2026, 883 titles coded blind. Government-critical titles are rare outside Ravish Kumar; English and Hindi siblings do not differ. Ravish's level is below the earlier 800-title sample, partly because the second coding was stricter (test-retest κ 0.72 on 73 videos). That is the reason the second coder matters.
