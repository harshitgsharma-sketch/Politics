# Politics knowledge base

Built from YouTube channels with the `youtube-channel-insights` skill (`.claude/skills/`). A channel's framing is evidence, not truth: cross-check claims with primary sources (ECI results, PIB, court orders), and give more weight where independent channels agree.

## Layout

- `channels/<handle>.md`: what the channel is, its formats, how it covers politics, the bias check, the track record and what was skipped
- `predictions.csv`: dated, checkable calls (`date,channel,video_id,claim,horizon,check_by,status,evidence`)
- `timeline.md`: political events as reported by the channels, with the source video
- `../data/youtube/<handle>/`: raw inventory (`videos_inventory.csv`), the search queries used, and notes on each video read (`videos_read.csv`)

## Channels studied

| Channel | Studied | Listed / read | One-line takeaway |
|---|---|---|---|
| [@TheLallantop](channels/TheLallantop.md) | 2026-12-06 | 3,121 / 17 | India Today group's Hindi channel (35M subs): centrist, opens interviews with a tough question to every party, reads elections through caste, nationalist on security; its exit-poll relays (Axis My India) missed badly in UP 2024; founder-editor Saurabh Dwivedi resigned 2026-01-05; 11/13 reported events independently confirmed |

## Dashboard

[India Politics 2016–2031](https://claude.ai/artifact/RiMg3KMBtabSGo72NJWPTL) covers the decade's events, where things stand in December 2026, the 2027–2031 calendar, outlook estimates, and The Lallantop's coverage. Its page source and data files are in `../dashboard/`. To update it, edit `dashboard/data/*` and re-upload the changed file to the dashboard.
