"""Idea 4: are Lallantop's interview openers equally tough on both sides? (H4a-c, research/01_hypotheses.md section 4)

Input: research/coding/interview_openers.csv - the first substantive question after the intro of each full-length
Lallantop interview with a politician, hand-coded from YouTube's Hindi auto-captions read in the browser
(excerpts not stored). adversarial = the question raises an allegation, failure, scandal, contradiction, rift or a
critic's charge against the guest or their party. damaging_issue = it targets the guest's headline controversy.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/results"
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


D = pd.read_csv(ROOT / "research/coding/interview_openers.csv")
excl = D[D.adversarial.isna()]
D = D.dropna(subset=["adversarial"]).copy()
D["adversarial"] = D.adversarial.astype(int)
D["damaging_issue"] = D.damaging_issue.astype(int)
D["nda"] = (D.bloc == "NDA").astype(int)
say("INTERVIEW HOT SEAT: first substantive question of Lallantop politician interviews")
say(f"coded {len(D)} interviews ({len(excl)} excluded: {'; '.join(excl.guest + ' ' + excl.notes.str.split(' - ').str[-1])})")
say(f"target in pre-registration was N >= 40; the inventory has only {len(D) + len(excl)} full-length politician interviews")
k, n = D.adversarial.sum(), len(D)
lo, hi = wilson(k, n)
say(f"H4a adversarial openers: {k}/{n} = {k / n:.0%} [{lo:.0%}, {hi:.0%}]  (H4a predicts a majority)")
say(f"    binomial test vs 50%: p={stats.binomtest(k, n, 0.5).pvalue:.3f}")
g = D.groupby("nda").adversarial.agg(["sum", "size"])
a1, n1 = g.loc[1]
a0, n0 = g.loc[0]
p1, p0 = a1 / n1, a0 / n0
say(f"H4b NDA guests: {a1}/{n1} = {p1:.0%};  INDIA/other guests: {a0}/{n0} = {p0:.0%};  difference {p1 - p0:+.0%}")
say(f"    Fisher exact p={stats.fisher_exact([[a1, n1 - a1], [a0, n0 - a0]])[1]:.3f}")
# TOST for equivalence within +-20 points (Wald SE)
se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
d = p1 - p0
pl = stats.norm.sf((d + 0.20) / se)
pu = stats.norm.cdf((d - 0.20) / se)
say(f"    90% CI for difference [{d - 1.645 * se:+.0%}, {d + 1.645 * se:+.0%}]; TOST p = {max(pl, pu):.3f} "
    f"-> {'equivalent within 20 pts' if max(pl, pu) < 0.05 else 'equivalence NOT shown (too few interviews)'}")
k2 = D.damaging_issue.sum()
say(f"H4c opener targets the guest's headline controversy: {k2}/{n} = {k2 / n:.0%} [{wilson(k2, n)[0]:.0%}, {wilson(k2, n)[1]:.0%}]")
say("EXPLORATORY (post hoc, not pre-registered):")
bjp = D.party_at_time.eq("BJP")
for lab, m in [("BJP guests", bjp), ("all other guests", ~bjp)]:
    say(f"    {lab}: adversarial {D[m].adversarial.sum()}/{m.sum()}, headline controversy {D[m].damaging_issue.sum()}/{m.sum()}")
t = [[D[bjp].adversarial.sum(), (1 - D[bjp].adversarial).sum()], [D[~bjp].adversarial.sum(), (1 - D[~bjp].adversarial).sum()]]
say(f"    BJP vs rest adversarial: Fisher p={stats.fisher_exact(t)[1]:.3f}")
t = [[D[D.nda == 1].damaging_issue.sum(), (1 - D[D.nda == 1].damaging_issue).sum()], [D[D.nda == 0].damaging_issue.sum(), (1 - D[D.nda == 0].damaging_issue).sum()]]
say(f"    NDA vs rest headline-controversy opener: Fisher p={stats.fisher_exact(t)[1]:.3f}")
say("")
say("Opener topic by guest:")
for r in D.sort_values(["bloc", "year"]).itertuples():
    say(f"  {r.bloc:11s} {r.year} {r.guest:20s} adv={r.adversarial} dmg={r.damaging_issue}  {r.first_q_summary}")
(OUT / "interview_hotseat_summary.txt").write_text("\n".join(lines) + "\n")
