# Findings: ten ideas, tested

Run on 2026-12-14 against the hypotheses in [01_hypotheses.md](01_hypotheses.md), which were written before any test. Deviations from the plan are in that file's change log. Each result links to the script that produces it and the output file it writes; every number below can be regenerated with `.venv/bin/python <script>`.

**Read this first.** These are the results of tests written down before they were run; the method comes before the verdict.
- One coder (Claude) coded the titles and interview openers. A second-coder study is set up (`research/coding/second_coder/`), but no second codes exist yet.
- Channel inventories are relevance-ranked search results, not every upload.
- "Not supported" means the data did not show the effect, not that the effect is absent.

**Scorecard**

| # | Idea | Hypothesis | Verdict |
|---|---|---|---|
| 1 | Lallantop after Saurabh Dwivedi | H1a more government-critical vs Aaj Tak | **Not supported** (p = 0.13; the gap comes from Aaj Tak, not Lallantop) |
| | | H1b accountability topics rise | **Not supported** |
| | | H1c interview guests shift | **Untestable** (too few interview titles) |
| 2 | Five-channel media prism | H2a channels differ in stance | **Supported** (V = 0.40) |
| | | H2b they diverge more on vote chori than on Sindoor | **Not supported** |
| | | H2c accountability share differs | **Supported** |
| | | H2d Lallantop is closest to the centre | **Supported** (robust) |
| 3 | Forecast ledger | H3a forecasts locked | **Done**: 22 forecasts, scorer built |
| | | H3b exit-poll relays beat the base rate on winners | **Supported**: Brier 0.18 vs 0.26 |
| 4 | Interview hot seat | H4a most openers adversarial | **Not supported**: 41% |
| | | H4b even across blocs | **Inconclusive**: 44% vs 39%, equivalence not shown |
| | | H4c opener hits the headline issue | **Not supported**: 19% |
| 5 | UP 2027 | H5a uniform swing works | **Supported**: 79% of seats |
| | | H5b 2027 needs a rebound | **Supported**: break-even +2.2 pp |
| | | H5c Yogi's 2022 claim | **Miss**: 22%, not ~70% |
| 6 | Delimitation | the bill under-represents the Hindi belt vs population | **Supported**: 308 vs 365 seats |
| 7 | Women's cash transfers | H7a schemes beat anti-incumbency | **Not supported** (p = 0.75) |
| 8 | Attention vs votes | H8a correlates | **Supported** (r = 0.88) |
| | | H8b new entrants over-attended | **Partial** |
| | | H8c lead-lag | **Testable for Bihar only** |
| 9 | Provenance | 100% of values sourced | **Met**: 1,114 values; 286 cross-checked, 0 failures |
| 10 | Weekly pulse | operational | see `tools/weekly_pulse.md` |
| 11 | Media tracker (2026-12-30) | H15a English vs Hindi sibling differ; H15b stable by month; H15c continuous with the 800-title sample | **H15a not supported; H15b holds (1 of 9 rejects); H15c holds for 4 of 5** (Ravish misses, partly coder drift) |
| 12 | Economic voting (2026-12-30) | H16a-c rain, growth, inflation raise or lower incumbent return | **Not supported** (all Holm p = 1.0; BJP/NDA incumbency still matters) |

---

## 1–2. The media prism (ideas 1 and 2)

**Data.** 800 political titles: 80 per channel × period. The channels are Lallantop, Aaj Tak, Republic Bharat, NDTV India and Ravish Kumar. The periods are 2025 and Feb–Dec 2026. Titles were drawn reproducibly by `research/coding/draw_sample.py` and blind-coded from `title_sample_blind.csv`, without channel or date, using the [codebook](coding/codebook.md). Intra-coder re-code of 80 titles: κ = 0.79 for government stance (all 4 disagreements were implicit criticism), 0.95 for opposition stance and 0.95 for topic. Script: `analysis/media_prism.py` → `results/media_prism_summary.txt`.

**Who criticises the government (share of political titles):**

| Channel | 2025 | 2026 (post) | Mean slant (gov − opp) |
|---|---|---|---|
| Ravish Kumar | 42% | 49% | −0.44 |
| The Lallantop | 5.0% | 6.4% | +0.08 |
| Aaj Tak | 5.1% | **0%** | +0.04 |
| NDTV India | 0% | 1.3% | +0.08 |
| Republic Bharat | 0% | 2.6% | +0.22 |

- **H1a (Lallantop turned more critical after Dwivedi left, relative to sister channel Aaj Tak): not supported.**
  - DiD: +6.5 pp [−2.3, +15.4]; corrected ratio of odds ratios 12.2 [0.5, 302], p = 0.13.
  - The positive sign comes entirely from **Aaj Tak dropping to zero** government-critical titles in 2026; Lallantop barely moved (5.0% → 6.4%).
  - Placebo DiDs of other channels against Aaj Tak are similar (+6 to +12 pp). Against Republic or NDTV as the control, Lallantop's DiD is about 0.
  - Slant DiD −0.06, p = 0.52.
  - With base rates of about 5%, the test has little power: it could miss a change of a few points.
- **H1b (accountability topics up): not supported.** DiD −14.5 pp [−32, +3.5], i.e. if anything down. The population-level lexicon on every title gives OR 1.22, p = 0.53.
- **H1c: untestable.** Interview titles name guests too rarely (Fisher p = 1.0).
- **H2a: supported.** The channels differ sharply in stance (χ² p ≈ 10⁻⁵⁰, Cramér's V 0.40). Ravish is the outlier; the four TV-group channels sit within 0.2 slant of each other. NDTV India is less critical than the pre-registered order assumed.
- **H2b: not supported.** Topic divergence across channels is no higher for vote chori/SIR (JSD 0.145) than for Operation Sindoor (0.189); the difference is −0.03 with 38% of bootstraps > 0. The channels frame these events differently in stance, but they cover the same sub-topics.
- **H2c: supported.** Accountability topics (jobs, prices, exams, institutions) vary by channel: χ² = 24.9, p = 5 × 10⁻⁵.
- **H2d: supported.** The Lallantop is the channel closest to the five-channel centroid: distance 0.057, closest in 95% of bootstraps. This holds in each period alone, leaving each channel out, and without Ravish.

**Read-out.** Six months of output after Saurabh Dwivedi left show no measurable editorial shift at the Lallantop. Its sister channel Aaj Tak, by contrast, dropped government-critical titles to zero. Of the five channels studied, the Lallantop is the most "median" Hindi news channel.

## 3. Forecast ledger

- `knowledge/forecasts.csv` locks 22 dated forecasts with resolution rules: every outlook.json probability plus the four 2029 scenarios. `tools/score_forecasts.py` scores them (Brier, log score, calibration bins, multi-category Brier for the scenarios), lists overdue rows, and writes `results/forecast_scores.txt`. The first ones resolve in April 2027 (UP 0.65, Punjab 0.35).
- **H3b retro benchmark (10 elections, 2024–26, "is the incumbent returned?"):**

  | Forecaster | Mean Brier | Log score | Winner-side accuracy |
  |---|---|---|---|
  | Exit polls (share of pollsters putting the incumbent first) | **0.180** | −0.49 | 70% |
  | Base rate (incumbents returned in earlier assembly polls since 2016, ≈ 0.5) | 0.259 | −0.71 | 20% |
  | Coin flip | 0.250 | −0.69 | n/a |

  Exit polls beat both, but they failed badly where it mattered: Haryana 2024 (0.14 for the eventual winner) and Tamil Nadu 2026 (0.73 for the DMK, which lost). The base rate sits near 0.5, so its "accuracy" is close to arbitrary. On seat ranges the same polls are badly calibrated (`analysis/exit_polls.py`):
  - only 11% of stated alliance ranges contained the result;
  - the winner's seats were under-stated in 10 of 11 elections (sign test p = 0.012);
  - Axis My India called 9/9 winners, but its error advantage over the field is not significant (p = 0.16).
- **Channel calls** (`knowledge/predictions.csv`): the Lallantop has 1 hit and 2 misses of 3 scored, plus 2 open. Yogi Adityanath's 2022 claim is now resolved as a **miss** (see 5). These are the calls we happened to log, not a census of the channel's calls.

## 4. Interview hot seat

`analysis/interview_hotseat.py` → `results/interview_hotseat_summary.txt`. Data: 27 coded interviews, 2020–2026, in `research/coding/interview_openers.csv`.

- **H4a: not supported.** 11/27 = 41% [25%, 59%] of first questions are adversarial (binomial vs 50%: p = 0.44). The **teaser montages** before the welcome are almost always adversarial, and that is likely where the channel's "tough on everyone" reputation comes from. The first real question is as often biographical (Gadkari, Jaishankar, Gehlot, Mehbooba) or logistical.
- **H4b: inconclusive.** NDA guests got adversarial openers 4/9 (44%), INDIA/other guests 7/18 (39%); Fisher p = 1.0. The 90% CI for the difference is [−28, +39] pp, so equivalence within ±20 pp is **not shown** (TOST p = 0.24). There is no sign of favouring one side, but 27 interviews cannot prove evenness.
- **H4c: not supported.** 5/27 = 19% target the guest's headline controversy: Tejashwi (land-for-jobs), Selja (Hooda rift), Owaisi 2022 (B-team), Pappu Yadav 2024 and Chirag Paswan 2021. None of the six BJP guests got a headline-controversy opener; 1 of 6 got an adversarial one, against 10 of 21 others (exploratory, Fisher p = 0.35).
- Caveats:
  - one coder;
  - guest selection (who agrees to sit down);
  - two Kanhaiya interviews and two Owaisi, Pappu Yadav and Chirag Paswan interviews each weigh the sample.

## 5. UP 2027

`analysis/up_model.py` → `results/up_model_summary.txt`.
- **H5c: Yogi's claim was a miss.** He claimed in January 2022 that the BJP would win about 70% of the 78 seats the NDA lost in 2017. The BJP won 17 of them (22%), and BJP plus allies won 20 (26%).
- **H5a: uniform swing works.** Moving from the 2022 assembly result to the 2024 Lok Sabha segments, uniform swing calls 79% of seats (no-swing baseline 70%; the bar was 75%).
- **H5b: the 2027 math.** On the 2024 segment margins the NDA leads in 174 of 403 seats. It needs a uniform +2.2 pp margin swing back to reach 202. The dashboard's 65% "BJP keeps UP" therefore assumes a rebound of about +4 pp. That assumption is plausible: assembly polls have favoured the BJP over Lok Sabha polls before. But it is an assumption, not a base case.

## 6. Delimitation

`analysis/delimitation.py` → `results/delimitation_summary.txt`.
- The passed 132nd Amendment map scales every state ×1.5, which preserves the 1971 shares. The Hindi belt gets 308 of 824 seats, against 365 under 2026 population. UP is short by 20, Bihar by 16; Tamil Nadu gains 14 and Kerala 9.
- Malapportionment (Loosemore–Hanby) is 8.67% on the bill map against 0.60% on a fresh population map. The bill is *more* malapportioned than today's House (8.32%).
- Replaying 2024: NDA 444/824 on the bill map, 463 on the population map. The bill costs the NDA about 19 seats against a population redraw. That fits the political bargain: the South's consent was bought with shares, not seats.

## 7. Women's cash transfers

`analysis/cash_transfers.py` → `results/cash_transfers_summary.txt`.
- **H7a: not supported.** Incumbents with a women's cash scheme in force were returned 7/12 (58%), against 20/42 without one (48%); OR 1.5, p = 0.75.
- The stronger predictor is a **BJP/NDA incumbent** (OR 4.0, p = 0.017). BJP incumbents with a scheme were returned 6/6, and non-BJP incumbents with one 1/6.
- Exploratory: fresh schemes (≤ 12 months before the poll) 5/7, against old schemes 2/5. This is not significant; it is a hypothesis for 2027.
- **2027 round (section 13, coded 2026-12-30 before polling).** Fresh schemes in UP, Punjab and Uttarakhand; Goa's is old; Manipur is excluded (President's rule). The confirmatory test waits for the results. Robustness on all 65 elections 2016-2026 with an incumbent government: scheme in force 9/14 (64%) vs none 21/51 (41%), OR 2.6, p = 0.14. Still not significant; the original 54-election result stands.

## 8. Attention vs votes

`analysis/attention_votes.py` → `results/attention_votes_summary.txt`. Attention is titles × median views across the five channels within each election's window, compared with vote share across 33 party-elections in 2025–26.
- **H8a: supported.** Pearson r = 0.88, Spearman ρ = 0.78 (narrow spec without national leaders: ρ = 0.76). The median absolute gap is 4.7 points of share.
- **H8b: partial.** New entrants are over-attended: median hype ×1.25; Jan Suraaj ×2.5 (3.3% of votes); AIMIM ×5.7; TVK ×1.2. Established regional parties are under-attended in 10 of 14 cases (median ×0.24; sign p = 0.09; Mann–Whitney vs entrants p = 0.13). Hindi channels give the BJP outsized attention in Kerala (×2.3) and Assam (×1.4), and too little in Bihar (×0.3), where the JD(U)/RJD story dominated.
- **H8c: testable for Bihar only.** The 2026 elections have 3–9 pre-vote titles each. Bihar has 34 exactly dated pre-vote titles (after the date enrichment finished): pre-vote attention ranks the parties well (ρ = 0.79 across 8 parties), with RJD first on both. But the JD(U) got 2% of pre-vote attention against 23% of the vote, and Congress 27% against 11%. One election can't settle whether attention predicts votes.
- Caveat: the windows include post-result coverage.

## 9. Provenance

- `data/provenance/sources.csv` registers 11 sources; `ledger.csv` maps every field of `dashboard/data/*` to one of them, with a status (compiled, unverified, estimate, approximate).
- `tools/audit_provenance.py` covers **100% of 1,114 data values**.
- It cross-checks 286 of them against independent material in the repo (Wikipedia/ECI infoboxes, the Delimitation Order, the forecast ledger, the calls ledger): 264 pass and 4 are explained. Odisha 2019 and Bengal 2021 count results-day seats before deferred polls; Nagaland 2023 and Arunachal 2024 had seats won unopposed. The remaining 18 are alliance totals the infoboxes don't list. **0 fail.**
- The audit caught one real error. `calls.csv` still showed the Yogi call as "open" after the ledger resolved it; this has been fixed.
- Still unverified: GDP (MoSPI), the calendar, the events timeline and CM names (359 values). Labelling these is the point of the layer: the page can now say which numbers are checked.

## 10. 2027 forecasts and exit-poll night

- **Locked 2026-12-30** (`analysis/forecast_2027.py`, nine rows in `knowledge/forecasts.csv`, hashed in `knowledge/forecasts.lock`). UP: P(NDA majority) 0.39, P(SP+INC majority) 0.58, NDA median 185 seats with a very wide 80% interval (107-318), because the 2022 assembly and 2024 Lok Sabha baselines disagree by 115 seats. Punjab AAP majority 0.77, Uttarakhand BJP 0.48, Goa BJP 0.33, Manipur BJP 0.33.
- The models use only past results and a historical anti-incumbency swing (median -7 pp margin change over 86 elections). They carry no polls and, outside UP, no 2024 signal; that is why the Punjab model (0.77) sits far above the judgement forecast (0.35).
- **Exit-poll correction R1: not validated.** In a leave-one-election-out backtest over 11 elections the corrected 80% ranges covered 69% of outcomes (raw ranges 10%), but the corrected poll of polls beat the raw one in only 6 of 11 elections (7 needed). Exit polls in India miss by about a fifth of the House either way; a bias correction does not fix that.

## 11. Media stance tracker, Jul–Dec 2026 (section 15)

`tools/media_tracker.py` → `results/media_tracker_summary.txt`, `dashboard/data/media_tracker.csv`. Ten channels, six months, a seeded draw of 15 political long-form titles per channel-month (883 titles, 831 political). Coded blind by one coder (Claude). Punjabi and Tamil titles were coded by a non-native coder.
- **Government-critical titles are rare everywhere except Ravish Kumar** (21% of his political titles). Every other channel is between 0% and 5%. Titles that criticise the opposition are more common than titles that criticise the government on Republic Bharat (18% vs 1%), Republic World (11% vs 0%) and NDTV India (10% vs 4%).
- **H15a, English vs Hindi sibling: no difference.** India Today vs Aaj Tak 1% vs 2% (p = 0.62); NDTV vs NDTV India 1% vs 4% (p = 0.36); Republic World vs Republic Bharat 0% vs 1% (p = 0.49). With rates this low, the test can only rule out large gaps.
- **H15b, month-to-month stability: holds for 8 of 9 testable channels.** Puthiya Thalaimurai is the exception (p = 0.02, two critical titles in July, none later). With ten tests, one hit at p < 0.05 is about what chance gives.
- **H15c, continuity with the 800-title sample: four of five Hindi channels inside, Ravish Kumar outside** (21% vs 49%). Part of the gap is timing, since his critical share was already lower from August. Part is coder drift: on 73 videos coded twice, the second coding was stricter (κ 0.72; change log 16). Treat the tracker's levels as one coding's levels; the owner's second coding (section 14) is the check.
- Channel ownership is in `knowledge/channels/tracker_channels.md`. It is noted for context, not as an explanation that was tested.

## 12. Economic voting (section 16)

`analysis/economic_voting.py` → `results/economic_voting_summary.txt`. The outcome is whether the incumbent government was returned, across 130 state elections from 2004 to 2026 (52% were).
- **H16a rain: not supported.** A drier pre-election monsoon does not lower incumbent return. Within polling year r = +0.04 (one-sided p = 0.34, n = 128): +2 points of return probability per SD of rain [−7, +11]. This matches CURIOSITY-LAB's monsoon chain, which found nothing for sitting MPs (r = −0.02). Cole, Healy & Werker's 1977–1999 result for state assemblies does not show up in 2004–2026.
- **H16b growth: not supported.** Nominal GSDP growth relative to the same year's state median, in the last full financial year before the poll: r = +0.01 (p = 0.46, n = 63, polls 2013–2024 only).
- **H16c inflation: not supported.** National CPI inflation in the year before the poll has the wrong sign (r = +0.06). With about 20 distinct years, this test has little power.
- H16d (extreme rain either way, secondary): r = +0.14 in the direction opposite to the prediction, two-sided p = 0.17.
- **BJP/NDA incumbency is again the strongest predictor** (logit coefficient +1.3 [0.2, 2.4] with all three exposures in the model, n = 65), as in H7.
- Caveats: rain is two reanalysis points per state; GSDP is revised and nominal; state-level inflation was not available. An earlier run with 18 polling dates missing gave the same verdicts (change log 18).

## What would change these conclusions

- **H1:** a full uploads census (not search-page inventories) with exact dates, giving 2025 month-level data and the power to detect a 3–5 pp shift.
- **H4:** a second coder and the next 15–20 interviews (2027 UP and Punjab campaigns).
- **H3:** the first resolved forecasts (April 2027). The scenario Brier needs the 2029 result.
- **H7:** the 2027 round (UP, Punjab, Gujarat, HP, Uttarakhand), which adds about 7 cases, several with fresh schemes.
