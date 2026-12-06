---
name: youtube-channel-insights
description: Study a political / news YouTube channel (given a channel URL or @handle) - inventory its videos, read the public transcripts of the core political ones, map how it covers politics (formats, framing, interview style, lens on elections), check its bias and sponsorship, log its dated election calls and score them, and write it into knowledge/. Use when the user shares a news or politics YouTube channel or asks "what can we learn from this channel", "how biased is it" or "how good are their election calls".
---

# YouTube political channel → knowledge for the Politics repo

Adapted from the Automobiles / Time-Cycles skill of the same name. The browser method is the same; the domain, the scripts and the outputs changed. Goal: (1) what the channel is and which formats carry its politics, (2) **how it covers politics**: interview style, the lens it uses on elections, its tone on government vs opposition and on institutions, (3) its **dated, checkable calls** (exit polls, ground reports, seat predictions) and how they turned out, (4) a **bias check** and (5) a timeline of events it reported. A channel's framing is evidence, not truth.

## 0. Ground rules

- Use the **built-in browser** for transcripts. Load `anthropic-skills:built-in-browser` first.
- **Transcripts come from the page's own "Show transcript" panel** (`scripts/transcript_extract.js`). Don't call YouTube's internal `get_transcript`/`timedtext` endpoints and don't install yt-dlp without the user's OK.
- **Inventory from the shell:** `scripts/inventory.py` fetches `/@handle/search?query=…` with plain HTTP and parses `ytInitialData`. No browser is needed, and the output goes straight to CSV without passing through context. It returns about 30 results per query, relevance-ranked: use 100–150 queries (politicians, parties, states, elections, issues, show names). The full run takes 5–7 minutes, so run it in the background.
- News channels are huge (Lallantop has about 93K videos). Never scroll the grid for the inventory. Scroll it about 12 times only to measure recent cadence.
- Hindi channels: transcripts are Devanagari auto-captions and read fine. The extractor's keywords cover English plus Devanagari Hinglish (सीट, बहुमत, एग्जिट पोल, समीकरण, आरोप, वोट चोरी…).
- **Strip sponsor reads**, but count them first. Results and exit-poll streams repeat the sponsor jingles (पावर्ड बाय, brand names) dozens of times, so filter those segments before keyword hits or the tail will be all ads.
- **Long streams** (3–7 hr results nights): keep HEAD plus keyword hits only; the END is often ads.
- **Interviews:** the host's framing sits in the first 8–12 segments, which hold the hardest question. Use a question-word filter (क्या आप, आरोप, कहा जाता, विपक्ष) on the rest.
- Every `navigate` reloads the page, so paste the extractor into each `javascript_tool` call (4 videos per `browser_batch`).
- Inventory ages: "N years ago" gives the year only; "11mo" must parse as months (that bug is fixed in the script). Exact dates come from `publishDate` on the watch page.
- Check host changes. Lallantop's founder-editor left in about Jan 2026, which splits the editorial into two eras.

## 1. Inventory

1. Confirm the channel (handle, subscriber count, video count) in the browser header.
2. Write `data/youtube/<handle>/queries.txt` (one query per line, `#` comments allowed), then run:
   `python3 -I .claude/skills/youtube-channel-insights/scripts/inventory.py <handle> data/youtube/<handle>/queries.txt data/youtube/<handle>/videos_inventory.csv`
3. Profile it with pandas or csv: long-form vs Shorts, year mix, show counts from title tags, top videos by views, and titles and median views per politician.

## 2. Read the core videos (15–25)

Mix the following:
- long interviews across parties (to test whether the toughness is even)
- exit-poll and ground-report shows (these hold the calls)
- results nights
- panel shows across eras
- security and war coverage
- coverage of institutions (the EC, the courts)

Record for each video in `videos_read.csv`: date, id, show, type, key points, sponsored.

## 3. Write

- `knowledge/channels/<handle>.md`: what it is, formats table, framework, bias check (coverage share, views share, lean, sponsorship, corporate ties), track record, skipped.
- `knowledge/predictions.csv`: dated calls. Mark `hit` / `miss` / `open` with evidence.
- `knowledge/timeline.md`: events as reported, with the video id. Mark anything not verified against ECI or PIB.
- `knowledge/README.md`: the channels-studied row.

## 4. Score (optional)

Check due rows in `predictions.csv` against ECI results with a web search, and compare with other channels studied.

## 5. Deliver

Summarise in chat and commit locally. Don't push unless asked.
