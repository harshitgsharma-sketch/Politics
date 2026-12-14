# Politics knowledge base

Built from YouTube channels with the `youtube-channel-insights` skill (`.claude/skills/`). A channel's framing is evidence, not truth: cross-check claims with primary sources (ECI results, PIB, court orders), and give more weight where independent channels agree.

## Layout

- `channels/<handle>.md`: what the channel is, its formats, how it covers politics, the bias check, the track record and what was skipped
- `forecasts.csv`: the repo's own dated probabilities, locked 2026-12-14 and scored by `tools/score_forecasts.py`
- `predictions.csv`: dated, checkable calls (`date,channel,video_id,claim,horizon,check_by,status,evidence`)
- `timeline.md`: political events as reported by the channels, with the source video
- `../data/youtube/<handle>/`: raw inventory (`videos_inventory.csv`), the search queries used, and notes on each video read (`videos_read.csv`)

## Channels studied

| Channel | Studied | Listed / read | One-line takeaway |
|---|---|---|---|
| [@TheLallantop](channels/TheLallantop.md) | 2026-12-06 | 3,121 / 17 | India Today group's Hindi channel (35M subs): centrist and the most 'median' of five Hindi channels measured; tough teasers but only 41% of interview openers adversarial; no measurable shift after Saurabh Dwivedi left, reads elections through caste, nationalist on security; its exit-poll relays (Axis My India) missed badly in UP 2024; founder-editor Saurabh Dwivedi resigned 2026-01-05; 11/13 reported events independently confirmed |

## Dashboard

[India Politics 2016–2031](https://claude.ai/artifact/RiMg3KMBtabSGo72NJWPTL) has seven tabs, each telling the story a different way: Today (snapshot), The decade (six chapters), Shifting map (then vs now), Ballot box (election scorecard, exit-poll accuracy, cash schemes for women), 2027–2031 (2029 scenarios, calendar, locked odds, the UP 2027 swing curve, delimitation), The Lallantop (media lens, five-channel stance comparison, interview openers, attention vs votes) and Tested (the ten research ideas, a forecast benchmark and the provenance audit). Its page source and data files are in `../dashboard/`. The research files there are built by `tools/build_dashboard_data.py` from the results in `research/results/`; run it, then `tools/audit_provenance.py`, then the builder again. To update the live page, re-upload the changed file to the dashboard.

## Research

[`research/`](../research/) holds the pre-registered hypotheses ([01](../research/01_hypotheses.md)), the results ([02](../research/02_findings.md)), the coding sheets and every result file. The scripts live in `analysis/` (one per idea) and `tools/` (forecast scorer, provenance audit). Key results:
- Exit polls under-state the winner (10/11 elections).
- Women's cash schemes don't beat anti-incumbency, but BJP incumbency does.
- The delimitation bill under-represents the Hindi belt by 57 seats against population.
- The BJP needs about a +2 pp swing back from 2024 to keep UP in 2027.

Every value in `dashboard/data/` is traced in `data/provenance/` and checked by `tools/audit_provenance.py`.
