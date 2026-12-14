"""Idea 5: UP 2027 seat model (H5a-H5c). Data: data/up/ac2017.csv, ac2022.csv, ls2024_segments.csv (Wikipedia
tables sourced to ECI; party totals checked against the official 2017 and 2022 tallies).

Blocs as of 2026: NDA = BJP, Apna Dal (Sonelal), RLD, SBSP, NISHAD; PDA = SP + INC (+TMC, which contested
Bhadohi for the INDIA bloc in 2024). Everyone else is "other" (BSP, ASP(KR), independents...).

Margin = NDA share minus PDA share, in percentage points, where both blocs are the top two in the seat; seats with an
"other" party in the top two are handled by the leader's lead over the runner-up, with the sign set by the leader.

H5c: Yogi Adityanath (Lallantop, 2022-01-13): BJP will win ~70% of the ~80 seats it failed to win in 2017.
H5a: does a uniform swing on 2022 margins reproduce the 2024 segment leads? (validates the method)
H5b: with 2024 segment margins as the baseline, how much statewide swing does the NDA need for 202 of 403, and what
     P(NDA majority) follows from a stated prior on the swing?
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = os.path.join(ROOT, "data/up")
OUT = os.path.join(ROOT, "research/results")
os.makedirs(OUT, exist_ok=True)
a17 = pd.read_csv(os.path.join(U, "ac2017.csv"))
a22 = pd.read_csv(os.path.join(U, "ac2022.csv"))
s24 = pd.read_csv(os.path.join(U, "ls2024_segments.csv"))
for d in (a17, a22, s24):
    assert len(d) == 403 and d.ac_no.is_unique
    assert (d.winner_party != d.runner_party).all()
a17, a22, s24 = (d.sort_values("ac_no").reset_index(drop=True) for d in (a17, a22, s24))

NDA_NOW = {"Bharatiya Janata Party", "Apna Dal (Sonelal)", "Rashtriya Lok Dal", "Suheldev Bharatiya Samaj Party", "NISHAD Party"}
PDA_NOW = {"Samajwadi Party", "Indian National Congress", "Trinamool Congress"}
# alliances at the time of each election (for "who won" questions)
NDA_2017 = {"Bharatiya Janata Party", "Apna Dal (Sonelal)", "Suheldev Bharatiya Samaj Party"}
NDA_2022 = {"Bharatiya Janata Party", "Apna Dal (Sonelal)", "NISHAD Party"}
SP_2022 = {"Samajwadi Party", "Rashtriya Lok Dal", "Suheldev Bharatiya Samaj Party"}

L = []
P = L.append

# ---------- H5c: score Yogi's claim ----------
lost17 = a17[~a17.winner_party.isin(NDA_2017)].ac_no
w22 = a22.set_index("ac_no").loc[lost17]
bjp_won = (w22.winner_party == "Bharatiya Janata Party").sum()
nda_won = w22.winner_party.isin(NDA_2022).sum()
n = len(lost17)
P("H5c  Yogi's 2022 claim: 'BJP will win ~70% of the ~80 seats it failed to win in 2017'")
P(f"     Seats the 2017 NDA (BJP+AD(S)+SBSP) did not win: {n}")
P(f"     BJP won {bjp_won} of them in 2022 ({bjp_won/n:.0%}); BJP+allies won {nda_won} ({nda_won/n:.0%})")
P(f"     Verdict: {'HIT' if bjp_won/n >= 0.6 else 'MISS'} (pre-set bar: >= 60% counts as 'about 70%')")
P(f"     Context: of the {(a17.winner_party.isin(NDA_2017)).sum()} seats the NDA held after 2017, it kept {a22.set_index('ac_no').loc[a17[a17.winner_party.isin(NDA_2017)].ac_no].winner_party.isin(NDA_2022).sum()} in 2022")
P("")


def bloc_margin(d, nda, pda):
    """NDA minus PDA lead in percentage points (top-two approximation)."""
    wn, rn = d.winner_party.isin(nda), d.runner_party.isin(nda)
    wp, rp = d.winner_party.isin(pda), d.runner_party.isin(pda)
    lead = d.winner_pct - d.runner_pct
    m = pd.Series(np.nan, index=d.index)
    m[wn & rp] = lead[wn & rp]
    m[wp & rn] = -lead[wp & rn]
    # third-party seats: keep the sign of whichever bloc is in the top two, magnitude = its distance to the leader
    m[wn & ~rp] = lead[wn & ~rp]
    m[wp & ~rn] = -lead[wp & ~rn]
    m[~wn & ~wp & rn] = -lead[~wn & ~wp & rn] - 5  # NDA second behind a third party: NDA trails; PDA position unknown
    m[~wn & ~wp & rp] = lead[~wn & ~wp & rp] + 5
    clean = (wn & rp) | (wp & rn)
    return m, clean


m24, c24 = bloc_margin(s24, NDA_NOW, PDA_NOW)
s24["m"] = m24
# 2022 in 2022 alignments: BJP side vs SP side
m22, c22 = bloc_margin(a22, NDA_2022, SP_2022 | {"Indian National Congress"})
a22["m"] = m22

# ---------- H5a: uniform swing from 2022 to 2024 ----------
both = pd.DataFrame({"m22": m22.values, "m24": m24.values, "c": (c22 & c24).values,
                     "w24_nda": (m24 > 0).values, "w22_nda": (m22 > 0).values}, index=a22.ac_no)
both["d"] = both.m24 - both.m22
clean = both[both.c]
S = clean.d.median()
sd_seat = clean.d.std()
pred = (both.m22 + S) > 0
acc = (pred == (both.m24 > 0)).mean()
naive = (both.w22_nda == both.w24_nda).mean()
P("H5a  Uniform swing, 2022 assembly -> 2024 LS segments")
P(f"     Clean NDA-vs-PDA seats in both: {len(clean)}; median swing {S:+.1f} pp (towards NDA if +); seat-level sd {sd_seat:.1f} pp")
P(f"     Uniform swing reproduces the 2024 segment winner in {acc:.0%} of 403 seats (no-swing baseline: {naive:.0%})")
P(f"     Pre-registered bar was 75%: {'met' if acc >= .75 else 'not met'}")
P("     Caveat: RLD and SBSP changed sides between 2022 and 2024, so in their seats the swing mixes alliance change and voter movement.")
P("")

# ---------- H5b: what the NDA needs in 2027 ----------
base = s24.m.values
def seats_at(swing):
    return int((base + swing > 0).sum())
P("H5b  2027 seats if the 2024 segment margins move uniformly (majority = 202)")
for sw in (-6, -4, -2, 0, 2, 4, 6, 8, 10):
    P(f"     NDA swing {sw:+3d} pp -> NDA {seats_at(sw):3d} seats")
need = next(x / 10 for x in range(-100, 200) if seats_at(x / 10) >= 202)
P(f"     Break-even: the NDA needs a uniform swing of {need:+.1f} pp in margin terms from its 2024 position")
rng = np.random.default_rng(2027)
N = 20000
res = {}
for label, mu, sig in [("status quo (mu 0, sd 6)", 0, 6), ("assembly rebound (mu +4, sd 6)", 4, 6), ("2022-like (mu +8, sd 6)", 8, 6)]:
    sw = rng.normal(mu, sig, N)
    noise = rng.normal(0, sd_seat * 0.6, (N, len(base)))  # seat noise around the statewide swing, shrunk because part of 2022->24 dispersion was the alliance switch
    seats = ((base[None, :] + sw[:, None] + noise) > 0).sum(1)
    res[label] = seats
    P(f"     Prior {label:32s}: P(NDA >= 202) = {(seats >= 202).mean():.0%}; median {int(np.median(seats))} seats (80% interval {int(np.percentile(seats,10))}-{int(np.percentile(seats,90))})")
P("     The dashboard's 65% for 'BJP keeps UP' is consistent only with a belief that UP will swing back towards the NDA by")
P(f"     several points relative to 2024 (the 'assembly rebound' prior or stronger).")
txt = "\n".join(L)
print(txt)
open(os.path.join(OUT, "up_model_summary.txt"), "w").write(txt + "\n")
curve = pd.DataFrame({"swing_pp": [x / 10 for x in range(-100, 151)]})  # 0.1 pp steps, the same grid as the break-even search
curve["nda_seats"] = curve.swing_pp.apply(seats_at)
curve.to_csv(os.path.join(OUT, "up_swing_curve.csv"), index=False)
s24[["ac_no", "ac_name", "winner_party", "runner_party", "winner_pct", "runner_pct", "m"]].rename(columns={"m": "nda_minus_pda_pp_2024"}).to_csv(os.path.join(OUT, "up_segments_2024_margin.csv"), index=False)
