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

## 11. 2027 seat models (pre-registered 2026-12-30, before any model was run)

Written before the code in `analysis/forecast_2027.py` existed. The ECI had not announced the 2027 schedule on 2026-12-30; the earliest assembly term ends on 2027-03-13 (Manipur), so every forecast below is locked before any polling day.

**Data.** `data/elections/seat_results_2007_2022.csv` (seat level) and `state_assembly_2004_2026.csv` / `state_assembly_parties.csv` (state level), from PR group A. UP also uses `data/up/ls2024_segments.csv`.

**UP (probabilistic).** Blocs as of polling: NDA = BJP, AD(S), RLD, SBSP, NISHAD; PDA = SP + INC. Seat margin = NDA share − PDA share (top-two approximation of `analysis/up_model.py`, unchanged).
- Two baselines, drawn with probability ½ each in every simulation:
  - (a) *assembly history*: 2022 assembly margins with 2027 alliances (RLD and SBSP reclassified to the NDA). Statewide swing drawn from the empirical distribution of the incumbent's statewide margin change between consecutive assembly elections, all states 2004–2026 (defined below).
  - (b) *latest vote*: 2024 Lok Sabha segment margins. Statewide swing ~ Normal(0, 4 pp): no expected change since the latest vote.
- Seat-level noise: resampled from the centred seat-level swing distribution of 2022 → 2024 in clean NDA-vs-PDA seats, × 0.6 (as in `up_model.py`; part of that dispersion was the alliance switch).
- Two swing rules, ½ weight each: uniform (margin + swing) and proportional (each bloc's seat share scaled by its statewide ratio; seats where a bloc is not top-two keep the uniform rule).
- Seats where neither bloc is in the top two keep their 2022/2024 holder.
- 20,000 simulations, seed 2027. Reported: P(NDA ≥ 202 of 403), the median and the 80% and 95% intervals of NDA seats, P(PDA ≥ 202).

**Incumbent margin change (the "past-margin distribution").** For each pair of consecutive assembly elections in the same state, d = (incumbent party's vote % − strongest other party's vote %) at election t, minus the same difference for the same two parties at t−1. Both parties must be listed in both infoboxes. The incumbent party is `incumbent_party`; elections under President's rule are skipped.

**Punjab, Uttarakhand, Goa, Manipur (simple).** One question per state: does the incumbent CM's party win a majority on its own? (AAP ≥ 59/117, BJP ≥ 36/70, BJP ≥ 21/40, BJP ≥ 31/60.) Manipur has been under President's rule since February 2025; the BJP is treated as the incumbent party because it formed the last government.
- Seat margin = incumbent party % − best other party % in 2022. If the incumbent is not in the top two, the margin is −(winner % − runner-up %) − 5.
- Statewide swing drawn from the incumbent-margin-change distribution above. Seat noise resampled from that state's own 2017 → 2022 seat-level change in the incumbent's margin, centred (pooled over the four states if fewer than 20 seats match). Uniform swing only.
- Seat tables with `totals_match_infobox == "no"` are used as they are, and that is flagged in the output (Uttarakhand 2022 is missing one seat; Manipur 2022 is missing two, which count as lost).

**Locked outputs.** New rows in `knowledge/forecasts.csv`, dated 2026-12-30, forecaster "repo model (forecast_2027.py)": the five majority probabilities plus a 4-band UP NDA seat forecast (< 150, 150–201, 202–250, > 250), scored as one multi-category forecast. The existing judgement rows (e.g. `uttar-pradesh-2027` at 0.65) are not touched.

**Resolution.** ECI final results for all seats (countermanded seats are excluded from the denominator only if the ECI does not poll them before the result). Party labels are as of polling day. The bloc membership above is fixed now: if an ally leaves before polling, its seats are not counted for the NDA.

**What would show the model wrong.** If the result falls outside the 95% interval, the seat model is mis-specified (most likely the baseline mixture). Over the five majority calls, the Brier score is reported against two references: a coin flip and the existing judgement rows.

## 12. Exit-poll correction (pre-registered 2026-12-30, before the backtest was run)

From the finding that exit polls under-stated the winner in 10 of 11 elections, 2024–26 (sign test p = 0.012).

**Rule R1** (applied on exit-poll night, to each pollster's projection; the result is not known then):
1. Work in % of the House. For the alliance a pollster puts first (highest midpoint), the corrected midpoint = raw midpoint + b. Here b = the median historical error of that pollster's *poll leader* (actual − midpoint, % of House), if the pollster has ≥ 4 past elections in `data/exit_polls/`; otherwise the pooled median across all pollsters.
2. Every other alliance in that poll is reduced pro rata, so the poll's total stays the same.
3. The corrected 80% range = corrected midpoint ± the pooled 80th percentile of |actual − corrected midpoint| over past leader projections (computed leave-one-election-out in the backtest).
4. Poll of polls = median of the corrected midpoints across pollsters, with the same half-width.

**H12a (coverage):** in a leave-one-election-out backtest over the 11 elections, the corrected 80% ranges contain the leader's actual seats at least 60% of the time, and more often than the raw ranges do.
**H12b (error):** the corrected midpoint has a lower absolute error than the raw midpoint for the leader in at least 7 of 11 elections (poll-of-polls level).
**Falsification:** either condition fails. Then R1 is reported as not validated, and exit-poll night shows raw and corrected side by side with a warning.
**Threats:** 11 elections, and pollsters overlap across them. If the polls' bias depends on the 2024–26 environment (for example a wave against incumbents), it may not persist in 2027.

**Results-time scoring (no hypothesis):** `tools/score_results.py` scores whatever is on file for a resolved election:
- the repo's forecasts (Brier, log score);
- raw and corrected exit polls (leader's seats: absolute error, interval hit);
- channel calls in `knowledge/predictions.csv` whose claim names the state.

## 13. Women's cash transfers in the 2027 round (H7, pre-registered 2026-12-30, before any 2027 result exists)

**Coding of each scheme (`data/welfare/women_cash_transfers.csv`, extended columns):**
- *size* = monthly ₹ per beneficiary ÷ the state's per-capita NSDP per month (current prices, latest year before the poll, RBI Handbook of Statistics on Indian States); blank where the NSDP is not in the repo;
- *timing* = months from the first payment to the first polling day (a scheme announced but unpaid counts as `announced_unpaid`, not in force);
- *coverage* = beneficiaries ÷ women aged 18+ (Census-projection denominators), coded in bands: < 10%, 10–30%, 30–60%, > 60%;
- *kind*: unconditional monthly / annual lump sum / conditional;
- *challenger_outbid* = the main challenger's manifesto promised a larger monthly amount for the same group.

Coding uses official scheme orders and budget speeches where available, otherwise news reports, and is recorded with a confidence level. It is done for UP, Punjab, Uttarakhand, Goa, Manipur, Gujarat and Himachal Pradesh **before their polling days** and committed before results.

**H7-27a (confirmatory, replacing the exploratory H7d):** across 2016–2027, incumbents with a *fresh* scheme (first paid ≤ 12 months before polling) are returned more often than incumbents with no scheme. Fisher exact, one-sided, α = 0.05. The 2027 elections count as out-of-sample cases: the result is reported separately for 2027 alone and for the pooled sample.
**H7-27b (dose):** among incumbents with a scheme in force, return rises with size (logit on size; reported with a CI and no significance claim at this N).
**H7-27c (falsification):** (i) `announced_unpaid` schemes show no effect compared with no scheme; (ii) a scheme first paid after polling day 1 is coded as no scheme, and any "effect" of such schemes on earlier outcomes is a red flag for coding leakage; (iii) old schemes (> 24 months) show no larger effect than no scheme.
**Also pre-registered (data expansion, before running):** `cash_transfers.csv` is extended to every 2016–2026 state election in `data/elections/state_assembly_2004_2026.csv` (the 12 missing elections are mainly the North-East and Puducherry). H7a is re-run on that sample as a robustness check, and reported next to the original 54-election result, which stands.

---

## 14. Second coder for titles and interview openers (pre-registered 2026-12-30, before any second code exists)

**Why.** Every title and opener code so far comes from one coder (Claude). The only reliability figure is a test-retest by that same coder. A human second coder, blind to the first coder's codes, tests whether H2 and H4 depend on who codes.

**Sample.**
- *Titles:* 80 of the 800 coded titles, stratified as 8 per channel × period cell. Drawn by `research/coding/build_second_coder.py` with seed 2028 from `title_sample_key.csv` and frozen in `research/coding/second_coder_sample.csv` before the owner codes anything. The page shows only the code_id, the title and the codebook; channel, period and the first coder's codes stay hidden.
- *Interviews:* every codable row of `interview_openers.csv` (27). The page gives only the YouTube link at the welcome timestamp and the guest's name; the first coder's summary and codes are not shown. The second coder watches the opener and codes `adversarial` and `damaging_issue` by the codebook. They may mark a row "can't code".

**Agreement measures** (`analysis/second_coder.py`):
- Cohen's κ with a 95% bootstrap CI (2,000 resamples, seed 2028) for gov, opp, topic, adversarial and damaging_issue;
- percent agreement and a confusion table for each field.
- **Bar:** κ ≥ 0.60 counts as acceptable. If gov κ < 0.60, every H2 stance claim is labelled "coder-dependent" in the findings. If adversarial κ < 0.60, H4a/H4b are labelled the same way.

**Agreed codes and the re-runs.**
- (a) *Agreed set:* the double-coded items where both coders agree. Disagreements are dropped, not adjudicated.
- (b) *Owner substitution:* the second coder's codes replace the first coder's for the 80 titles and the 27 openers.
- H2a (χ² across channels on gov, Cramér's V) and H2d (the Lallantop closest to the five-channel centroid, bootstrap share) are re-run on the 800 titles under (a) and (b).
- H4a (adversarial share, binomial vs 50%) and H4b (NDA vs others, TOST ±20 points) are re-run on the openers under (a) and (b).
- **A conclusion "changes"** if a verdict in the findings scorecard flips (supported ↔ not supported), or if H2d's Lallantop P(closest) falls below 50%.

**Threats.** The second coder is the repo owner, not an independent stranger. 80 titles give wide κ intervals when stance codes are rare (most titles are `0`), so κ for gov is reported with its prevalence. Title language can reveal the channel (Ravish's English titles).

## 15. Media stance tracker: ten channels, month by month (pre-registered 2026-12-30, before the new inventories were fetched)

**Channels.**
- The five Hindi channels above.
- Three English siblings, chosen so that each pairs with a Hindi channel of the same group: India Today (@IndiaToday ↔ Aaj Tak), NDTV (@NDTV ↔ NDTV India), Republic World (@RepublicWorld ↔ Republic Bharat).
- Two regional channels: ABP Sanjha (@ABPSanjha, Punjabi; Punjab polls in 2027) and Puthiya Thalaimurai (@PuthiyathalaimuraiTV, Tamil). Ownership is noted in `knowledge/` when reported.

**Monthly inventory.** `tools/media_tracker.py inventory` runs the shared query list for each channel; the regional channels also get state queries listed in their `queries.txt`. Long-form rows that may fall in the tracked months are enriched with exact publish dates by `tools/enrich_watch.py`. A video belongs to a month by its exact `publish_date`, never by "N months ago".

**Fixed-size coded sample.**
- *Months:* 2026-07 to 2026-12 for the first release (December runs to 2026-12-30); one more month each month after.
- *Draw:* n = 15 long-form political titles per channel-month, by seeded random draw (seed 2027). "Political" uses the `title_lexicon` filter for Hindi and English channels; for the two regional channels it is the query match alone, because the lexicon is Hindi and English.
- If fewer than 15 are eligible, all are taken and the cell is flagged.
- Titles are coded blind with the codebook, shuffled across channels and months.
- *Codebook addendum for regional channels:* a non-NDA state government (e.g. AAP in Punjab) is coded on the opp scale only when the title casts it against the Centre. Otherwise its actions are coded on gov when it is the subject of praise or blame. The addendum is logged in the codebook.

**Series.** For each channel-month: the government-critical share, the opposition-critical share and the mean slant (gov − opp) among titles not coded `non`, with Wilson 95% intervals. A cell with fewer than 8 political titles is shown but greyed out.

**Tests (descriptive first; all two-sided, α = 0.05):**
- **H15a (language siblings):** pooled over the six months, each English channel's government-critical share differs from its Hindi sibling's (Fisher exact per pair). No direction is predicted.
- **H15b (stability):** a channel's government-critical share is homogeneous across months (χ² homogeneity across the six months, or Fisher–Freeman–Halton where expected counts < 5). Rejections are listed. With 15 titles a month this has power only for large swings.
- **H15c (continuity check):** for the five Hindi channels, the pooled Jul–Dec 2026 government-critical share lies within the 95% interval of the same channel's Feb–Dec 2026 share in the 800-title sample. A miss suggests drift, or coder drift between the two codings.

**Threats.** Search inventories are relevance-ranked, not a census of uploads; every channel gets the same queries, so the bias is shared but not removed. One coder (Claude) codes the tracker; section 14 measures how much that matters. Regional-language titles are coded by a non-native coder.

## 16. Economic voting: growth, inflation and rain vs incumbent return (pre-registered 2026-12-30, before any economic series was fetched)

**Question.** Are state governments returned more often after good economic times? This is the state-assembly analogue of CURIOSITY-LAB's monsoon chain. Its C1 test found no link between the pre-election monsoon and sitting MPs' re-election (Lok Sabha 1967–2019: r = −0.02, p = 0.60). Cole, Healy & Werker (2012) found that rain shocks hurt incumbent parties in state elections (1977–1999), so 2004–2026 is an out-of-sample check of their result.

**Outcome.** `incumbent_govt_returned` (yes/no) in `data/elections/state_assembly_2004_2026.csv`. Rows coded NA (President's rule, splits) are dropped.

**Exposures**, each fixed before fetching:
- **Rain (R):** ERA5 June–September precipitation from Open-Meteo, at the same two points per state that CURIOSITY-LAB uses. States it doesn't cover get one or two points at the capital and a second large city, listed in `analysis/economic_voting.py` before the fetch. The measure is the departure from the state's 1971–2020 normal, in %. "Pre-election monsoon": the same year if polling ends in October or later, otherwise the previous year (CURIOSITY-LAB's rule).
- **Growth (G):** nominal GSDP growth in the last full financial year before polling (e.g. a February 2022 poll uses FY2020-21), minus the median growth across states in that FY. Subtracting the median removes national inflation and the national cycle. Source: PRS state budgets via Wikipedia's "List of Indian states and union territories by GDP" (historical tables, FY2011-12 to 2022-23). This limits G to polls in 2013–2024.
- **Inflation (I):** India's CPI inflation (World Bank, FP.CPI.TOTL.ZG) in the calendar year before polling. No open state-level CPI series in text form was found, so I is national and varies only by year.

**Tests** (one-sided as stated; Holm across the three primaries):
- **H16a (primary):** a drier pre-election monsoon lowers incumbent return. Statistic: correlation between rain departure and return, both demeaned within polling year. Null: rain shuffled across states within each polling year (10,000 permutations, seed 2016).
- **H16b (primary):** higher relative GSDP growth raises return. Same statistic and permutation.
- **H16c (primary):** higher national inflation lowers return. Statistic: correlation of inflation with return across elections. Null: inflation values permuted across polling years (year blocks kept). Low power: about 20 distinct years.
- **H16d (secondary, two-sided):** extreme rain either way hurts (|departure| in place of departure).
- **Robustness:** a logit with all three exposures and a BJP/NDA-incumbent indicator (the strongest predictor in H7). Effect sizes are reported with 95% intervals.
- **"Holds up"** requires the Holm-adjusted p < 0.05 and an effect of at least 5 points of return probability per standard deviation of the exposure.

**Prior.** Honest prior: 30% that H16a passes, 25% for H16b, 15% for H16c. CURIOSITY-LAB found nothing for MPs, and two decades of welfare schemes may have muted rain effects.

**Threats.**
- Two reanalysis points per state is a crude rain measure for big states.
- Nominal GSDP mixes in state price differences, and revised GSDP figures are not the figures voters saw at the time.
- With about 130 elections, only large effects are detectable.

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
12. **Section 13 coding decisions (data, before any 2027 result).** One-off grants (UP CM Kamal Yojana ₹20,000, Uttarakhand Beni-Bhuli ₹20,000) are recorded as `amount_total_inr` with `amount_monthly_inr` blank, not converted to a monthly figure. `size_vs_nsdp` is left blank because per-capita NSDP is not in the repo, so the dose test H7-27b uses the coverage band only. Manipur is under President's rule and has no incumbent government, so it is excluded from H7-27a/b (its seat model still forecasts the BJP, the last elected government).
13. **Section 13 expanded sample (data).** `women_cash_transfers.csv` grew from 54 to 66 elections (every 2016-2026 state election). `analysis/cash_transfers.py` keeps the original 54 by joining on `dashboard/data/assembly.csv`, so the published H7a result is unchanged; the 65 elections with an incumbent government are a robustness re-run in `analysis/cash_transfers_2027.py`. The dashboard's `cash_transfers.csv` now carries the 65.
14. **Section 12 result (reporting).** R1 met H12a but not H12b, so by the pre-registered rule it is not validated. `tools/exit_poll_night.py` therefore prints raw and corrected figures side by side with a warning; the rule was not re-tuned after the backtest.
15. **Section 15 enrichment capped (data, before any tracker title was sampled or coded).** Fetching exact dates for every candidate would take about 10 hours at YouTube's pace (one watch page every ~2.5 s; 1,084 candidates for the Lallantop alone). So `tools/media_tracker.py` enriches a seeded random subset of at most 30 lexicon-political long-form rows per channel and approximate month. The n = 15 draw is then made from the rows whose exact date falls in the month. It stays a random draw from the eligible pool, but the pool per month is smaller, so more cells may fall below 15 and be flagged.
16. **Section 15 tracker: two fixes and two diagnostics after the first series run (method).**
    - H15b first used χ² for every channel. Every channel had expected counts below 5, where the pre-registration asks for Fisher–Freeman–Halton. `tools/media_tracker.py` now reports a seeded permutation p with margins fixed (the Monte Carlo form of that test, 10,000 reps). The χ² first run gave Puthiya Thalaimurai p = 0.042; the permutation test gives p = 0.020. No other channel was below 0.05 in either run.
    - H15c flagged Ravish Kumar (tracker 21% vs 49% [38%, 60%] in the 800-title sample). Two diagnostics were added, neither pre-registered:
      - The 800-title sample restricted to the same months gives 39% [27%, 53%], still above the tracker.
      - 73 videos fell into both samples and were coded blind twice by the same coder: gov agreement 93%, κ 0.72. Four went from −1 to 0, one from 0 to −1.
    - So part of the gap is coder drift: the second coding was stricter. Levels from the two codings should not be compared directly. Comparisons inside the tracker, which was coded in one pass, are unaffected.
17. **Section 16 data decisions (before any economic variable was joined to an election outcome).**
    - The rain points were written into `tools/fetch_econ.py` (not `analysis/economic_voting.py`) before the first fetch.
    - Andhra Pradesh gets two series: undivided (CURIOSITY-LAB's Hyderabad and Ongole points) for polls before 2014, and Vijayawada and Ongole from 2014. Telangana gets Hyderabad and Warangal.
    - GSDP growth uses the article's own growth table where it has a value, because it is more precise than growth computed from rounded levels; computed growth fills the gaps.
    - Open-Meteo answered HTTP 429 after five of eight requests, so the remaining points are fetched one per request, waiting out the quota window.
18. **Section 16 first run used incomplete polling dates (data bug, found after the first run).** The dataset had no polling date for 18 of 138 elections, because `poll_dates` in `tools/wikiparse.py` missed `{{Start date|df=yes|…}}` (a named parameter before the date) and abbreviated months ("3 Mar 2008"). Those elections had no monsoon or CPI year and dropped out. The parser was fixed and the dataset rebuilt: the 18 gain dates, and Bihar 2025's end date moves from 6 to 11 November (its second phase). No other field changed. The tests were re-run unchanged. First run (n = 111): H16a r = −0.002, p = 0.50; H16b r = +0.05, p = 0.38; H16c r = +0.11 (wrong sign), p = 0.83. Final run (n = 128/63/130): H16a r = +0.04, p = 0.34; H16b r = +0.01, p = 0.46; H16c r = +0.06, p = 0.70. Neither run holds up, so the verdict does not depend on the fix.
