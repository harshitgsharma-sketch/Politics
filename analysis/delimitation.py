"""Idea 6: delimitation what-if. Tests H6a-H6c from research/01_hypotheses.md.

Regimes for an 824-seat Lok Sabha (36 states/UTs, every unit gets at least 1 seat):
  bill      : 132nd Amendment, current seats x 1.5 rounded up (shares frozen to 2051)
  pop2011   : Huntington-Hill apportionment on Census 2011
  pop2026   : Huntington-Hill on the Technical Group's 2026 projection (NCP 2020, Table 21)
  pop2031   : same, 2031 projection
Bloc translation: each state's 2024 NDA / INDIA / other seat *shares* are held fixed and applied to the state's new
seat count (a "same votes, new map" counterfactual: it ignores boundary effects inside states).
"""
import heapq, math, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data/delimitation")
OUT = os.path.join(ROOT, "research/results")
os.makedirs(OUT, exist_ok=True)
pop = pd.read_csv(os.path.join(D, "state_population.csv"))
ls = pd.read_csv(os.path.join(D, "ls2024_by_state.csv"))
df = pop.merge(ls, on="state", validate="1:1")
assert df.ls_seats_now.equals(df.total_seats)
H = 824


def huntington_hill(p, house):
    seats = [1] * len(p)
    heap = [(-pi / math.sqrt(2), i) for i, pi in enumerate(p)]  # priority for the 2nd seat: p/sqrt(1*2)
    heapq.heapify(heap)
    for _ in range(house - len(p)):
        _, i = heapq.heappop(heap)
        seats[i] += 1
        n = seats[i]
        heapq.heappush(heap, (-p[i] / math.sqrt(n * (n + 1)), i))
    return seats


df["bill"] = df.ls_seats_bill
for y in (2011, 2026, 2031):
    df[f"pop{y}"] = huntington_hill(df[f"pop_{y}"].tolist(), H)
REG = ["bill", "pop2011", "pop2026", "pop2031"]
for r in REG:
    assert df[r].sum() == H, r

# representation: persons per seat relative to national average, on the 2026 projection
avg = df.pop_2026.sum() / H
for r in REG:
    df[f"rep_{r}"] = (df[r] / df.pop_2026) * avg  # >1 = over-represented
# bloc seats under each regime, same within-state shares as 2024
for r in REG:
    for b in ("nda", "india", "other"):
        df[f"{b}_{r}"] = df[r] * df[f"{b}_seats"] / df.total_seats

lines = []
P = lines.append
P("Seats by region (824-seat House)")
reg = df.groupby("region")[["ls_seats_now"] + REG + ["pop_2026"]].sum()
reg["pop_share_2026"] = (100 * reg.pop_2026 / reg.pop_2026.sum()).round(1)
reg = reg.drop(columns="pop_2026")
P(reg.to_string())
P("")
P("Biggest gaps: bill seats minus 2026-population seats")
df["bill_minus_pop2026"] = df.bill - df.pop2026
gap = df.sort_values("bill_minus_pop2026")[["state", "ls_seats_now", "bill", "pop2011", "pop2026", "pop2031", "bill_minus_pop2026"]]
P(gap.head(6).to_string(index=False)); P("..."); P(gap.tail(6).to_string(index=False))
P("")
# Malapportionment: Loosemore-Hanby index on 2026 population
for r in ["ls_seats_now"] + REG:
    s = df[r] / df[r].sum(); p = df.pop_2026 / df.pop_2026.sum()
    P(f"Loosemore-Hanby malapportionment vs 2026 population, {r}: {50 * (s - p).abs().sum():.2f}% of seats misallocated")
P("")
P("2024 result replayed on each map (same within-state seat shares)")
base = {"nda": 293, "india": 234, "other": 16}
for r in REG:
    n, i, o = (df[f"{b}_{r}"].sum() for b in ("nda", "india", "other"))
    P(f"{r:8s}: NDA {n:6.1f} ({100*n/H:4.1f}%)  INDIA {i:6.1f} ({100*i/H:4.1f}%)  other {o:5.1f}   majority 413   NDA margin {n-413:+.1f}")
P(f"actual  : NDA 293 of 543 ({100*293/543:.1f}%); scaled to 824 = {293*824/543:.1f}")
P("")
# H6c: scenario bands rescaled. Under the bill each state is x1.5 (ceil), so the factor is ~824/543 but not exact.
P("2029 scenario bands on an 824-seat House (bill map; scale factor from the 2024 replay)")
k_bill = df.nda_bill.sum() / 293
k_pop = df.nda_pop2026.sum() / 293
import json
for s in json.load(open(os.path.join(ROOT, "dashboard/data/scenarios.json"))):
    lo, hi = s["nda_low"], s["nda_high"]
    P(f"{s['name']:16s} 543-seat {lo}-{hi} -> bill map {lo*k_bill:.0f}-{hi*k_bill:.0f} | 2026-pop map {lo*k_pop:.0f}-{hi*k_pop:.0f}  (majority 413)")
txt = "\n".join(lines)
print(txt)
open(os.path.join(OUT, "delimitation_summary.txt"), "w").write(txt + "\n")
cols = ["state", "region", "pop_2011", "pop_2026", "pop_2031", "ls_seats_now"] + REG + ["bill_minus_pop2026", "rep_bill", "rep_pop2026", "nda_seats", "india_seats", "other_seats"]
df[cols].round(3).to_csv(os.path.join(OUT, "delimitation_by_state.csv"), index=False)
