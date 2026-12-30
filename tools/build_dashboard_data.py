"""Builds the research datasets of the dashboard (dashboard/data/) from the analysis outputs.

Run after the analysis scripts: .venv/bin/python tools/build_dashboard_data.py
Every file written here is derived; edit the analysis, not these files.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES, DD = ROOT / "research/results", ROOT / "dashboard/data"


def out(df, name):
    df.to_csv(DD / name, index=False)
    print(f"{name}: {len(df)} rows")


# 1. scorecard of the ten ideas (verdicts from research/02_findings.md)
F = [
    ("1", "Lallantop after Saurabh Dwivedi", "Did it turn more critical of the government, relative to Aaj Tak?", "Not supported", "bad", "5.0% → 6.4% critical; the gap is Aaj Tak falling to 0% (p = 0.13)"),
    ("2", "Five-channel media prism", "Do Hindi channels differ in stance, and who sits in the middle?", "Supported", "ok", "Cramér's V 0.40; the Lallantop is closest to the centre in 95% of resamples"),
    ("3", "Forecast ledger", "Do relayed exit polls beat a base rate at naming the winner?", "Supported", "ok", "Brier 0.18 vs 0.26; 22 of our own forecasts now locked"),
    ("4", "Interview hot seat", "Are most interviews opened with a hostile question, equally across sides?", "Not supported", "bad", "41% of 27 openers adversarial; NDA 44%, others 39%, evenness not proven"),
    ("5", "UP 2027 swing model", "Does uniform swing work in UP, and what does 2027 need?", "Supported", "ok", "Calls 79% of seats; NDA needs +2.2 pts of margin back from 2024"),
    ("5b", "Yogi's 2022 claim", "Did the BJP win ~70% of the seats it lost in 2017?", "Miss", "bad", "It won 17 of 78 (22%)"),
    ("6", "Delimitation what-if", "Does the 824-seat bill under-represent the Hindi belt?", "Supported", "ok", "308 seats vs 365 on 2026 population"),
    ("7", "Women's cash transfers", "Are incumbents with a cash scheme for women returned more often?", "Not supported", "bad", "58% vs 48% (p = 0.75); BJP incumbency matters more (odds ×4)"),
    ("8", "Attention vs votes", "Does YouTube attention track vote share?", "Supported", "ok", "r = 0.88 across 33 party-elections; new parties over-attended"),
    ("8c", "Attention before the vote", "Does pre-vote attention predict the result?", "Bihar only", "warn", "Bihar: ρ = 0.79 over 8 parties; 2026 elections have under 10 pre-vote titles each"),
    ("9", "Provenance layer", "Can every dashboard number name its source?", "Done", "ok", "1,114 values sourced; 286 cross-checked, 0 failures"),
]
out(pd.DataFrame(F, columns=["id", "idea", "question", "verdict", "tone", "key_result"]), "findings.csv")

# 2. media prism, per channel and period
M = pd.read_csv(RES / "media_channel_profile.csv")
M["period"] = M.period.map({"pre": "2025", "post": "2026"})
M = M[["channel", "period", "n_political", "gov_crit", "gov_crit_lo", "gov_crit_hi", "slant_mean"]].copy()
for c in ["gov_crit", "gov_crit_lo", "gov_crit_hi"]:
    M[c] = (M[c].clip(lower=0) * 100).round(1) + 0.0
M["slant_mean"] = M.slant_mean.round(3)
M["key"] = M.channel + " " + M.period
out(M, "media_channels.csv")

# 3. interview openers (coded rows only)
I = pd.read_csv(ROOT / "research/coding/interview_openers.csv").dropna(subset=["adversarial"])
I["group"] = I.bloc.map(lambda b: "NDA" if b == "NDA" else "INDIA and others")
I = I[["video_id", "guest", "party_at_time", "bloc", "group", "year", "first_q_summary", "adversarial", "damaging_issue"]]
I[["adversarial", "damaging_issue"]] = I[["adversarial", "damaging_issue"]].astype(int)
out(I, "interview_openers.csv")

# 4. attention vs votes (wide spec)
A = pd.read_csv(RES / "attention_votes.csv")
A = A[A.spec == "wide"].assign(attn_pct=lambda d: (d.attn_share * 100).round(1), hype=lambda d: (d.attn_share / d.vote_share).round(2))
A = A[["election", "party", "pct", "attn_pct", "hype", "kind", "n_titles"]].rename(columns={"pct": "vote_pct"})
A["key"] = A.election + " " + A.party
out(A, "attention_votes.csv")

# 5. exit polls by election, and the winner-call benchmark
E = pd.read_csv(RES / "exit_polls_by_election.csv")
E["election"] = E.election.str.replace(" Legislative Assembly election", "").str.replace(" Indian general election", " Lok Sabha")
E["winner_called_pct"] = (E.winner_called * 100).round(0).astype(int)
E["winner_understated_pct"] = E.median_winner_err_pct.round(1)
out(E[["election", "polls", "winner_called_pct", "winner_understated_pct"]], "exit_polls.csv")
out(pd.read_csv(RES / "forecast_benchmark.csv"), "forecast_benchmark.csv")

# 6. UP 2027 swing curve
out(pd.read_csv(RES / "up_swing_curve.csv"), "up_swing.csv")

# 7. delimitation by state
D = pd.read_csv(RES / "delimitation_by_state.csv")[["state", "region", "ls_seats_now", "bill", "pop2026"]]
out(D, "delimitation.csv")

# 8. women's cash transfers joined to results: every 2016-2026 state election (incumbency from data/elections/)
W = pd.read_csv(ROOT / "data/welfare/women_cash_transfers.csv")
S = pd.read_csv(ROOT / "data/elections/state_assembly_2004_2026.csv").rename(columns={"incumbent_govt_returned": "incumbent_returned"})
S = S[S.year >= 2016]
W = W.merge(S[["year", "state", "incumbent_returned"]], on=["year", "state"], validate="1:1")
W = W[W.incumbent_returned.isin(["yes", "no"])]
W = W.assign(key=W.year.astype(str) + " " + W.state, scheme=W.in_force_before_poll.astype(int),
             bjp_incumbent=W.incumbent.str.contains("BJP|NDA|Mahayuti").astype(int))
out(W[["key", "year", "state", "incumbent", "scheme", "bjp_incumbent", "incumbent_returned"]], "cash_transfers.csv")

# 7b. delimitation simulator: four maps x 2024 seats by state and party (dashboard/delimitation.html)
def huntington_hill(p, house):
    import heapq, math
    seats, heap = [1] * len(p), [(-x / math.sqrt(2), i) for i, x in enumerate(p)]
    heapq.heapify(heap)
    for _ in range(house - len(p)):
        _, i = heapq.heappop(heap)
        seats[i] += 1
        heapq.heappush(heap, (-p[i] / math.sqrt(seats[i] * (seats[i] + 1)), i))
    return seats


POP = pd.read_csv(ROOT / "data/delimitation/state_population.csv")
POP["pop_2027"] = (POP.pop_2026 * (POP.pop_2031 / POP.pop_2026) ** 0.2).round(-3).astype(int)  # geometric interpolation
POP["hh2011"] = huntington_hill(POP.pop_2011.tolist(), 824)
POP["hh2027"] = huntington_hill(POP.pop_2027.tolist(), 824)
PB = pd.read_csv(ROOT / "data/delimitation/ls2024_party_by_state.csv")
SIM = PB.merge(POP[["state", "region", "ls_seats_now", "ls_seats_bill", "hh2011", "hh2027", "pop_2011", "pop_2027"]],
               on="state", validate="m:1").rename(columns={"seats": "seats_2024", "ls_seats_bill": "bill"})
SIM.insert(0, "key", SIM.state + "|" + SIM.party)
out(SIM[["key", "state", "region", "party", "bloc", "seats_2024", "ls_seats_now", "bill", "hh2011", "hh2027", "pop_2011", "pop_2027"]],
    "delimitation_sim.csv")

# 9. provenance status by file (from the audit's output)
P = json.loads((DD / "provenance.json").read_text())
rows = [{"file": f["file"], "values": f["values"], **{k: f["status"].get(k, 0) for k in ["compiled", "estimate", "approximate", "unverified"]},
         "cross_checked": f["cross_checked"], "check_failures": f["check_failures"]} for f in P["files"]]
out(pd.DataFrame(rows), "provenance_status.csv")
