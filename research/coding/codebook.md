# Title codebook (ideas 1 and 2)

Written before coding, 2026-12-14. The coder sees only `code_id` and the title (`title_sample_blind.csv`). Channel and period stay hidden in `title_sample_key.csv` until coding is finished.

Every title gets three codes:

**gov** is the title's valence towards the ruling side. That means the BJP/NDA, the Union government, the PM and Union ministers, and BJP/NDA state governments and their CMs.
- `-1`: the title's own words cast them negatively: failure, scandal, setback ("झटका"), "exposed", or a pointed question implying wrongdoing ("क्या सरकार छिपा रही है?"). It also covers a criticism the title adopts as fact.
- `+1`: the title's own words cast them positively: achievement, strength, "masterstroke", or praise adopted as fact. It also covers an attack on opponents that the title frames as vindicated.
- `0`: neutral or informational. This includes a reported statement with neutral verbs ("X ने कहा", "X attacks Y" with no evaluative words), and titles that don't mention the ruling side.

**opp** is the same scale for the opposition: INC, SP, TMC, RJD, AAP, DMK, the Left, the INDIA bloc and their leaders. It also covers non-NDA state governments when they are cast as opposition to the Centre.

**topic** (one value):
- `acc`: accountability and institutions: EC/SIR/vote chori, paper leaks, protests, corruption, agencies, courts against govt
- `sec`: security, war or foreign threat
- `ele`: elections, horse-race, alliances, results, defections, delimitation as seat politics
- `rel`: religion, caste or identity
- `pol`: policy, economy, governance announcements
- `oth`: other political content (interviews without a clear topic, history, personality)
- `non`: not political (sports, cinema, foreign news with no Indian angle, etc.)

Decision rules:
1. Code what the **title** says, not what the coder knows about the story.
2. A question mark alone is not negative. A question that implies wrongdoing is negative ("चुप क्यों है सरकार?").
3. Quoted speech is the speaker's view, not the channel's. Code `0` unless the channel adds an evaluative frame ("बड़ा खुलासा", "पोल खुल गई", "EXPOSE", "हकीकत", "झटका", "बौखलाए").
4. A loss or setback described as fact ("X को झटका", "X की हार") counts as `-1` for X. A win described as fact counts as `+1` only if it is framed as a triumph ("बंपर जीत", "लहर", "धमाकेदार").

---

# Interview opener codebook (idea 4)

**Unit.** One full-length, one-on-one Lallantop interview with a serving or aspiring politician (Jamghat, Guest in the Newsroom, Chunav Yatra sit-downs). Excluded: panels, stage events (UP Adda), news bulletins, videos with no captions.

**What is coded.** The first substantive question the interviewer asks *after* the intro. Lallantop interviews open with a teaser montage of the sharpest moments, then a welcome ("स्वागत", "नमस्कार") and a scene-setting intro. The teaser is not the opener and is noted separately. Courtesy openers ("how is the campaign going?") count as the first question only if the next turn is the guest's answer.

**Fields** (`research/coding/interview_openers.csv`):
- `adversarial` = 1 if the question raises an allegation, scandal, failure, contradiction, internal rift, a switch of sides, or a critic's charge against the guest or their party; 0 for biography, campaign logistics, strategy or a neutral "how big is the challenge" question.
- `damaging_issue` = 1 if it targets the guest's headline controversy at the time (the issue a well-informed viewer would name first); requires `adversarial` = 1.
- `bloc` = the guest's alignment at the time of the interview (NDA / INDIA / INDIA-Other / Other), not today's.
- `welcome_t` = seconds at which the welcome line is spoken, to let others find the same question.

**Edge rules.** A jab inside a friendly question (e.g. "not every worker gets a BCCI seat") counts as adversarial. A question that relays a rival's claim neutrally ("your uncle says you split the party") counts as adversarial.

**Reliability.** Coded by one coder (Claude). No second coder was available; read H4 as indicative.

---

# Tracker addendum (section 15, written 2026-12-30 before the tracker sample was drawn)

The title codebook above applies unchanged to the ten-channel tracker (`research/coding/tracker/`), with three additions:
- **English titles** follow the same rules; evaluative frames include "exposed", "slams" adopted as fact, "big blow", "masterstroke", "U-turn".
- **Regional channels.** In Punjab, AAP runs the state government. Code it on **opp** when the title casts it against the Centre or the BJP. Otherwise code praise or blame of the state government on **gov** only if it is NDA-run. Praise or blame of a non-NDA state government that is not about the Centre goes on **opp**: it is a non-NDA party. The same rule applies to the DMK, the AIADMK and the TVK in Tamil Nadu, whichever of them governs.
- **Language.** Punjabi and Tamil titles are coded by a non-native coder; when the meaning is unclear, code `0`.
