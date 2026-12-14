# Hypotheses and pre-registered tests

Written 2026-12-14, **before** any of the tests below were run. Each idea states its hypotheses, what would count as support or refutation, and the known threats to validity. If a result comes back against a hypothesis, it gets reported as it is; the hypothesis isn't rewritten to fit. Changes made after seeing data are logged at the bottom with the reason.

Conventions: two-sided tests, α = 0.05. With small N we report effect sizes with 95% intervals (bootstrap or exact) rather than leaning on p-values. "Political" video = long-form (≥ 2 min) and matched by a political query, or tagged with a political show.

---

## 1. Did The Lallantop change after Saurabh Dwivedi left (2026-01-05)?

**Question.** Did the channel's political editorial line shift when its founder-editor left?

- **H1a (tone):** after the exit, the share of political titles critical of the *government* falls relative to titles critical of the *opposition*.
- **H1b (agenda):** the share of political titles about accountability topics (EC/SIR/vote chori, paper leaks, unemployment, corruption, ED/CBI) falls relative to security/nationalism and personality topics.
- **H1c (platform):** the mix of interview guests shifts towards ruling-side figures.
- **H1d (null to beat):** any shift is explained by the 2026 news cycle (Bengal/TN/Kerala/Assam polls, delimitation), not by the editor. Test: difference-in-differences against **Aaj Tak**. It is the same group (India Today), sees the same news cycle and had no editor change. A second, weaker contrast is a different-ownership pair (NDTV India, Republic Bharat).

**Measures.**
- Title stance coding: each political title is labelled with its target (government/BJP/NDA, opposition/INDIA parties, neutral/other) and its valence (critical, favourable, neutral). Coding uses a transparent Hindi+English lexicon plus manual review of a random 10% for agreement.
- Agenda: topic dictionary.
- Guests: party of the person in interview titles (Jamghat/GITN/"interview").

**Windows.** Pre: 2025-01-01 to 2026-01-04. Post: 2026-01-05 to 2026-12-10. Robustness: drop the ±30 days around the exit, and drop election-result weeks.

**Test.** Logistic regression of critical-of-government (among stance-bearing titles) on post × channel (Lallantop vs Aaj Tak), with month fixed effects. Report the DiD odds ratio with a CI.
- **Support:** OR < 1 with a CI excluding 1.
- **Refute:** CI includes 1, or OR > 1.

**Threats.** The inventory is relevance-ranked search results, not a census, so newer and popular videos are over-represented. Mitigation: the same queries are run for every channel, so the selection bias is shared. Other threats: title wording ≠ content (partly addressed by transcript openers in idea 4), and few exact dates before 2025 (addressed by watch-page enrichment).

## 2. Media prism: the same events through five channels

Channels (verified 2026-12-14): The Lallantop (35M), Aaj Tak (75.7M), Republic Bharat (32.1M), NDTV India (27.5M), Ravish Kumar Official (15M). All are Hindi, so one lexicon works for all of them.

- **H2a:** channels differ significantly in government-critical share (chi-square across channels). Expected order: Ravish > NDTV India ≈ Lallantop > Aaj Tak > Republic Bharat.
- **H2b:** framing diverges most on accountability events (vote chori/SIR, CEC, NEET) and least on security events (Sindoor) and results days. Measured as Jensen–Shannon divergence of stance distributions on event-matched titles.
- **H2c:** coverage *volume* also differs. Pro-government channels under-cover accountability stories relative to their total political output (agenda-setting by omission).
- **H2d:** The Lallantop sits closest to the cross-channel centroid ("centrist" claim in the channel file). Test: its distance to the mean stance vector is the smallest of the five.

**Outputs.**
- one-row-per-channel profile: coverage shares, stance shares and views per topic
- event × channel framing table for the 13 timeline events
- a "prism" view on the dashboard

**Threats.** Search ranking differs per channel. Stance lexicons miss sarcasm. Ravish's channel is one person's commentary, not a newsroom.

## 3. Forecast ledger: scoring the channel and ourselves

- **H3a:** the dashboard's own probabilities (outlook.json, scenarios.json) are logged as dated forecasts with resolution rules *before* resolution. Brier scores become computable as events resolve.
- **H3b (retro test, measurable now):** for elections that already happened, a naive base rate (the "coin flip" from assembly.csv) and a "relayed exit poll" benchmark are both scored on 2024–2026 calls. Exit-poll relays are expected to beat the base rate on winner calls but be badly calibrated on seat ranges (UP 2024).
- Every call gets `resolution_rule`, `resolves_on`, `p` (our probability, where one exists) and `source`. A script computes Brier and log scores and a calibration table once outcomes are filled in.

**Pre-registered forecasts to lock now (dated 2026-12-14):** every row of outlook.json, plus the 2029 scenario probabilities. They will not be edited after locking. Updates become new rows with new dates.

## 4. Interview hot seat: is the toughness even across parties?

- **H4a:** the opening question (first ~12 transcript segments) is adversarial for most guests. Measured as the share of openers containing allegation, failure, scandal or contradiction terms.
- **H4b (evenness):** adversarial-opener rate does not differ by guest bloc (NDA vs INDIA/other). Equivalence test with a ±20-point margin. A significant difference refutes the "tough on everyone" claim.
- **H4c:** the opener's topic is the guest's most damaging recent issue (validated by hand on a subsample).

**Data.** Openers and question-word counts for Jamghat, GITN-politician and other interview videos. Features are computed inside the browser page; only derived fields leave the page. Target N ≥ 40 political interviews.

**Threats.** Guest selection (hard-to-get guests may extract softer terms). Auto-caption errors. Small N per bloc, so report the CI, not just p.

## 5. UP 2027 seat simulator

- **H5a:** a uniform-swing model from 2022 assembly results, adjusted by the 2024 LS swing at PC level, reproduces 2024 assembly-segment leads with ≥ 75% seat accuracy (validation on known data before forecasting).
- **H5b:** the BJP's 2027 majority probability is sensitive mainly to the SP–BJP two-party swing. Each 1 point of swing moves ~X seats; X is estimated, not assumed. The dashboard's 65% is checked against the simulator's output under stated swing priors.
- **H5c (resolves an open call):** Yogi's 2022 claim ("BJP wins ~70% of the seats it failed to win in 2017") is scored from seat-level data.

**Data.** Wikipedia constituency tables (sourced to ECI) for UP AC 2017, AC 2022 and LS 2024, with spot checks against results.eci.gov.in.

## 6. Delimitation what-if calculator

Facts fixed: 543 → 824 seats, each state ×1.5 rounded up, shares frozen to 2051 (research log).

- **H6a:** under the bill, the *between-state* allocation leaves 2029 scenario seat shares unchanged within rounding: NDA share of 824 ≈ NDA share of 543.
- **H6b:** under a population-based allocation (2011, and 2027-projected), Hindi-belt states gain and the South loses. Each 2029 scenario's NDA seat share rises by a computable amount, because the NDA is stronger in the gaining states. This quantifies what the freeze "costs" the ruling side and "saves" the South.
- **H6c:** the majority threshold changes from 272 to 413. Scenario bands are rescaled to 824 and the flip points recomputed.

**Method.** Huntington–Hill apportionment (the standard method) for population counterfactuals; state-level 2024 seat shares by bloc as the base; scenario swings applied per region.

## 7. Do cash transfers to women beat anti-incumbency?

- **H7a:** incumbents with a large women-targeted cash transfer (DBT) in place ≥ 6 months before polling are returned more often than incumbents without one (2018–2026 state elections).
- **H7b (dose):** the effect rises with the transfer's size relative to state per-capita income.
- **H7c (falsification/placebo):** non-cash, non-targeted welfare launched just as late shows no such effect. Schemes launched after the election do not "predict" the earlier outcome.

**Data.** Expand assembly.csv to every state election 2014–2026 (~70), coding the scheme, its launch date and the monthly amount.

**Threats.** Tiny N, confounding (schemes are adopted by incumbents who expect trouble, which biases *against* finding an effect), alliance changes. Report this as descriptive plus a logistic model with a small set of controls, not causal proof.

## 8. Attention vs votes (hype index)

- **H8a:** a leader's or party's share of YouTube attention (titles × median views, pooled across the five channels) correlates positively with vote share, but with large residuals.
- **H8b:** new entrants (PK/Jan Suraaj, TVK/Vijay) are over-attended relative to votes in their first election. Established regional parties are under-attended.
- **H8c (lead-lag):** for TVK (won 108 in TN 2026) and Jan Suraaj (0 in 2025, Bankipur 2026), attention before the vote does not reliably predict the vote. Attention measures salience, not support.

## 9. Provenance layer

Not a hypothesis but an audit.
- Every number in `dashboard/data/*` gets a source id, a source type (ECI, PRS, news, channel, estimate) and a checked date.
- **Target:** 100% of figures sourced, and every "estimate" labelled as one.
- **Audit metric:** the share of dashboard figures that trace to a primary source.

## 10. Weekly pulse

Not a hypothesis. It is the operational loop that keeps 1–3 and 8 current: new uploads → inventory delta → candidate claims → due-call check → weekly note.

---

## Change log (post-registration)

Every change below was made after the hypotheses were written; the reason is given so a reader can judge whether it helped the result.

1. **Enrichment narrowed (data, before any test).** Exact publish dates were fetched only for 2025 long-form rows of each channel. The rest stay year-only, because YouTube rate-limits watch pages (HTTP 429).
2. **No month fixed effects in H1 (method, before H1 was run).** The 2025 pre-period is dated by year only in the inventories, so the planned month fixed effects could not be built. The DiD compares 2025 with Feb–Dec 2026 as two blocks.
3. **Ratio of odds ratios instead of a logit (method, after seeing the data).** Aaj Tak had zero government-critical political titles after Jan 2026, so the logit separated and returned infinite odds. Replaced with the Haldane–Anscombe-corrected ratio of odds ratios (+0.5 per cell) with Woolf SEs, plus bootstrap CIs for the percentage-point DiD. Same direction, finite numbers.
4. **H2b events skipped (data).** NEET, results/exit polls and Waqf had fewer than 3 titles in at least one channel's sample, so no divergence was computed for them. The comparison is vote chori/SIR/EC vs Sindoor/Pakistan (plus delimitation as context).
5. **H2a ordering (reporting).** NDTV India came out less government-critical than the pre-registered order expected. The order is reported as found; the hypothesis was not reworded.
6. **H8 windows include post-result coverage (data).** The inventories hold too few pre-vote titles per election (1–5) to measure pre-vote attention. H8a/H8b are therefore computed on windows that include result-day and post-result titles, so attention partly follows the outcome (reverse causality). **H8c** could be run only for Bihar, the one election with enough exactly dated pre-vote titles (34) once the date enrichment finished. The 2026 elections need a full uploads census, not search-page inventories.
11. **H8 figures re-run after the date enrichment finished (2026-12-14).** Earlier drafts quoted r = 0.90 and Mann–Whitney p = 0.12; the final run gives r = 0.88 and p = 0.13. The conclusions are unchanged.
7. **H4 transcript method (method).** In-page feature extraction (question-word counts) proved unreliable on Hindi ASR captions: the interviews open with a teaser montage, then a welcome, then the first question, and the montage dominates the first 12 segments. Instead the first substantive question after the welcome was **hand-coded** from captions read in the browser. Excerpts were read for coding only and not stored. N reached 27 codable interviews (target was 40): the inventory holds only 31 full-length one-on-one politician interviews.
8. **H5c threshold (before scoring).** "About 70%" was operationalised as ≥ 60% before the seat-level data were joined.
9. **Exploratory additions (labelled as such where reported):** H7d (fresh vs old scheme), H7e (challenger outbid), the BJP-only split in H4, and the placebo-channel DiDs in H1.
10. **Yogi 2022 call resolved.** knowledge/predictions.csv moved it from `open` to `miss` using the H5c seat-level result.
