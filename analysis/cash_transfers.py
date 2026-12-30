"""Idea 7: do women-targeted cash transfers beat anti-incumbency? (H7a-H7c; 54 state elections, 2016-2026)

Pre-registered: H7a (incumbents with a scheme in force are returned more often).
Exploratory, added after seeing the 2026 results and flagged as such: H7d "freshness" (new schemes help, old ones
become baseline entitlements) and H7e "outbidding" (the challenger's bigger promise neutralises the scheme).
"""
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
w = pd.read_csv(os.path.join(ROOT, "data/welfare/women_cash_transfers.csv"))
a = pd.read_csv(os.path.join(ROOT, "dashboard/data/assembly.csv"))
# the original 2026-12-14 sample: the elections in dashboard/data/assembly.csv (the expanded 2016-2026 sample is
# analysed in analysis/cash_transfers_2027.py, pre-registered in research/01_hypotheses.md section 13)
d = w.merge(a[["year", "state", "incumbent_returned"]], on=["year", "state"], how="inner", validate="1:1")
assert len(d) == len(a)
d = d[d.incumbent_returned.isin(["yes", "no"])].copy()
d["ret"] = (d.incumbent_returned == "yes").astype(int)
d["scheme"] = d.in_force_before_poll.astype(int)
d["fresh"] = ((d.scheme == 1) & (d.months_before_poll <= 12)).astype(int)
d["old"] = ((d.scheme == 1) & (d.months_before_poll > 12)).astype(int)
d["outbid"] = (d.challenger_outbid == "yes").astype(int)
d["bjp_incumbent"] = d.incumbent.str.contains("BJP|NDA|Mahayuti").astype(int)

L = []
P = L.append


def rate(mask, label):
    s = d[mask]
    k, n = int(s.ret.sum()), len(s)
    ci = stats.binomtest(k, n).proportion_ci(method="wilson") if n else (np.nan, np.nan)
    P(f"{label:42s} returned {k:2d}/{n:2d} = {k/n if n else float('nan'):.0%}  (95% CI {ci[0]:.0%}-{ci[1]:.0%})")
    return k, n


P(f"Elections: {len(d)} (2016-2026; J&K 2024 excluded, no incumbent government)")
k1, n1 = rate(d.scheme == 1, "H7a  scheme in force")
k0, n0 = rate(d.scheme == 0, "     no scheme")
odds, p = stats.fisher_exact([[k1, n1 - k1], [k0, n0 - k0]])
P(f"     Fisher exact: odds ratio {odds:.2f}, p = {p:.3f}  -> {'support' if p < .05 and odds > 1 else 'not supported'} at alpha .05")
P("")
P("Exploratory (post hoc, after the 2026 results; treat as hypotheses for the next cycle, not findings):")
rate(d.fresh == 1, "H7d  fresh scheme (first paid <=12 months)")
rate(d.old == 1, "     old scheme (>12 months)")
kf, nf = int(d[d.fresh == 1].ret.sum()), int((d.fresh == 1).sum())
ko, no = int(d[d.old == 1].ret.sum()), int((d.old == 1).sum())
P(f"     fresh vs no-scheme Fisher p = {stats.fisher_exact([[kf, nf-kf], [k0, n0-k0]])[1]:.3f}; fresh vs old p = {stats.fisher_exact([[kf, nf-kf], [ko, no-ko]])[1]:.3f}")
rate((d.scheme == 1) & (d.outbid == 1), "H7e  scheme, challenger outbid")
rate((d.scheme == 1) & (d.outbid == 0), "     scheme, no outbid coded")
P("")
# Penalised logit (Firth-like via small ridge) is overkill for 54 rows; report plain logit with one control
X = sm.add_constant(d[["scheme", "bjp_incumbent"]])
m = sm.Logit(d.ret, X).fit(disp=0)
ci = m.conf_int()
P("Logit: returned ~ scheme + BJP/NDA incumbent")
for v in ["scheme", "bjp_incumbent"]:
    P(f"     {v:14s} OR {np.exp(m.params[v]):.2f} (95% CI {np.exp(ci.loc[v,0]):.2f}-{np.exp(ci.loc[v,1]):.2f}), p = {m.pvalues[v]:.3f}")
P("")
P("Scheme cases:")
P(d[d.scheme == 1][["year", "state", "incumbent", "scheme", "months_before_poll", "challenger_outbid", "incumbent_returned"]].to_string(index=False))
txt = "\n".join(L)
print(txt)
os.makedirs(os.path.join(ROOT, "research/results"), exist_ok=True)
open(os.path.join(ROOT, "research/results/cash_transfers_summary.txt"), "w").write(txt + "\n")
