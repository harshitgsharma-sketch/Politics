# Election datasets

Built from Wikipedia election articles, whose results sections cite the Election Commission of India (ECI). LokDhaba/TCPD refuses connections from the build machine, so Wikipedia's raw wikitext is the access route; the numbers are ECI's. Every row names the article it came from, its URL and a SHA-256 of the wikitext that was parsed, so any row can be traced and re-checked.

Rebuild (network only for the first step; the raw cache is gitignored):

```bash
python3 -I tools/fetch_wiki.py data/elections/election_list.csv     # caches data/cache/wiki/*.txt
.venv/bin/python -I tools/build_assembly_dataset.py                  # state-level files + data/provenance/wiki_infoboxes.json
.venv/bin/python -I tools/parse_wiki_seats.py                        # seat-level file
.venv/bin/python tools/audit_provenance.py                           # C8 checks these files
```

## `state_assembly_2004_2026.csv`: one row per state assembly election (138 rows)

Every general election to a state or UT legislative assembly from 2004 to 2026 (28 states, Delhi, Puducherry, Jammu and Kashmir; Bihar 2005 had two). By-elections are not included.

| column | meaning |
|---|---|
| `key` | `"<year> <state>"`, or `"2005 Bihar (Feb)"` / `"(Oct)"`. Same keys as `dashboard/data/assembly.csv` |
| `year`, `state` | year of polling; state or UT name |
| `poll_start`, `poll_end` | first and last polling day (ISO date) from the infobox; blank where the infobox gives none |
| `house_size` | elected seats in the assembly (AP 294 until the 2014 split, then 175; J&K 87, then 90 from the 2022 delimitation) |
| `seats_polled_infobox` | seats the infobox says went to the polls (can be lower: countermanded or unopposed seats) |
| `majority`, `turnout_pct` | from the infobox |
| `winner_party`, `winner_party_seats`, `winner_party_vote_pct` | party with the most seats, its seats and statewide vote share (%) |
| `winner_party_alliance` | its pre-poll alliance label in the infobox, if any |
| `runner_party`, `runner_party_seats`, `runner_party_vote_pct` | second party by seats |
| `largest_bloc`, `largest_bloc_seats`, `largest_bloc_seats_basis` | largest pre-poll bloc (an alliance, or a party contesting alone) and its seats. Basis says where the seats come from: the infobox's own "alliance seats" row, the sum over the parties the infobox lists (can undercount small allies), the party alone, or an article section (overrides) |
| `cm_before`, `incumbent_party` | chief minister and their party before the poll. `PR` = President's rule in force |
| `cm_after`, `govt_party_after` | chief minister and their party after the result (the government formed after the poll) |
| `incumbent_party_returned` | `yes` if the CM's party before and after is the same, `no` if not, blank if no incumbent (President's rule or a new state) |
| `incumbent_govt_returned` | same, except where a coalition was returned with the CM post passing to a partner (Maharashtra 2024, Bihar 2025): `yes`. Agrees with the hand-curated `dashboard/data/assembly.csv` on all 55 overlapping rows |
| `parties_listed` | parties shown in the infobox (usually 2-6) |
| `source`, `source_article`, `source_url`, `source_sha256`, `accessed_on` | provenance of the row |
| `override_note` | every hand correction applied from `assembly_overrides.csv`: field, old → new value, reason, source |

Hand corrections (`assembly_overrides.csv`, 36 field values) fix the 2014 Andhra Pradesh / Telangana split (one article covers both states), President's-rule incumbents the infobox mislabels (Bihar Oct 2005, Jharkhand 2009), the 2013 Delhi government (AAP, not BJP), the BSP's alliance label in UP 2007, and the two coalition continuations above.

## `state_assembly_parties.csv`: one row per party listed in each infobox (466 rows)

`key, year, state, slot, party` (short label), `party_full` (Wikipedia name), `alliance, leader, seats, vote_pct, votes, alliance_seats_infobox, source_article`. The infobox lists the main parties only, so seat and vote columns do not sum to the house total.

## `seat_results_2007_2022.csv`: winner and runner-up in every constituency (2,733 rows)

The five states that vote in early 2027 (Uttar Pradesh, Punjab, Uttarakhand, Goa, Manipur), for 2007, 2012, 2017 and 2022. Boundaries changed in the 2008 delimitation, so 2007 constituency numbers do not line up with later years.

`state, year, ac_no, ac_name, reserved (SC/ST), winner_party, winner_votes, winner_pct, runner_party, runner_votes, runner_pct, margin_votes, margin_pct, eci_cited, table_cites, totals_match_infobox, source_article, source_url`

Two quality flags, both per election:
- `eci_cited`: the table (or the 4,000 characters before it) cites ECI. `table_cites` lists what it cites otherwise (often news sites).
- `totals_match_infobox`: the table has a row for every seat and its seats per party equal the infobox's party totals.

| election | rows | ECI cited | totals match | note |
|---|---|---|---|---|
| UP 2007 / 2012 / 2017 / 2022 | 403 / 381 / 403 / 403 | yes / no / no / yes | yes / no / yes / yes | 2017 and 2022 reuse `data/up/ac20xx.csv` (already checked against the official tallies); 2012 misses 22 rows |
| Punjab 2007 / 2012 / 2017 / 2022 | 116 / 117 / 117 / 117 | no / yes / yes / no | no / yes / yes / yes | the 2012 table names parties only (no votes) |
| Uttarakhand 2007 / 2012 / 2017 / 2022 | 69 / 70 / 70 / 69 | no / no / yes / no | no / yes / yes / no | one row missing in 2007 and 2022 |
| Goa 2007 / 2012 / 2017 / 2022 | 40 each | yes / yes / yes / no | yes, all four | |
| Manipur 2007 / 2012 / 2017 / 2022 | 60 / 60 / 60 / 58 | yes / no / no / no | no / yes / no / no | 2012 names parties only; the 2017 table's layout defeats the parser (do not use) |

For modelling, use elections with `totals_match_infobox == "yes"`. The rest are kept so the gaps are visible, not hidden.

## For other repos

The files are plain UTF-8 CSV with one header row and ISO dates; party labels are short ECI-style abbreviations (`BJP`, `INC`, `SP`, `BRS` for TRS/BRS, `SHS` for Shiv Sena before the 2022 split, `PR` for President's rule). CURIOSITY-LAB's anti-incumbency and monsoon pages can join on `state` and `year` (or `poll_start` for monsoon timing).

Licence: the underlying results are ECI public records; Wikipedia text is CC BY-SA, and only facts (counts, names, dates) are copied here.
