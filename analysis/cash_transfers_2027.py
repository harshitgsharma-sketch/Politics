"""H7 for the 2027 round and the expanded 2016-2026 sample (research/01_hypotheses.md section 13, pre-registered 67eed28).

Inputs: data/welfare/women_cash_transfers.csv (2016-2026, all state elections), data/welfare/women_cash_transfers_2027.csv
(coded before polling), data/elections/state_assembly_2004_2026.csv (incumbent_govt_returned; add 2027 rows after results).
Output: research/results/cash_transfers_2027_summary.txt
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
L = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    L.append(s)


def rate(d, mask, label):
    s = d[mask]
    k, n = int(s.ret.sum()), len(s)
    ci = stats.binomtest(k, n).proportion_ci(method="wilson") if n else (np.nan, np.nan)
    say(f"  {label:44s} returned {k:2d}/{n:2d}" + (f" = {k / n:.0%}  (95% CI {ci[0]:.0%}-{ci[1]:.0%})" if n else ""))
    return k, n


def load():
    W = pd.read_csv(ROOT / "data/welfare/women_cash_transfers.csv")
    W27 = pd.read_csv(ROOT / "data/welfare/women_cash_transfers_2027.csv")
    E = pd.read_csv(ROOT / "data/elections/state_assembly_2004_2026.csv")
    W = pd.concat([W, W27], ignore_index=True)
    d = W.merge(E[["year", "state", "incumbent_govt_returned"]], on=["year", "state"], how="left")
    d["in_force"] = d.in_force_before_poll.fillna(0).astype(int)
    d["unpaid"] = d.announced_unpaid.fillna(0).astype(int)
    d["fresh"] = ((d.in_force == 1) & (d.months_before_poll <= 12)).astype(int)
    d["old"] = ((d.in_force == 1) & (d.months_before_poll > 24)).astype(int)
    return d


def main():
    d = load()
    say("H7, 2027 ROUND AND EXPANDED SAMPLE (pre-registered in research/01_hypotheses.md section 13)")
    h = d[(d.year <= 2026) & d.incumbent_govt_returned.isin(["yes", "no"])].copy()
    h["ret"] = (h.incumbent_govt_returned == "yes").astype(int)
    say(f"\nH7a robustness re-run on every 2016-2026 state election with an incumbent government: n = {len(h)}")
    k1, n1 = rate(h, h.in_force == 1, "scheme in force")
    k0, n0 = rate(h, (h.in_force == 0), "no scheme in force")
    odds, p = stats.fisher_exact([[k1, n1 - k1], [k0, n0 - k0]])
    say(f"  Fisher exact: odds ratio {odds:.2f}, p = {p:.3f}  (original 54-election result, which stands: OR 1.5, p = 0.75)")
    say("\nH7-27c(i) falsification: announced but unpaid schemes vs no scheme")
    rate(h, h.unpaid == 1, "announced, unpaid at polling")
    say("  (one case; a pattern needs more)")
    say("\nH7-27a fresh scheme (first paid <= 12 months before polling) vs no scheme, 2016-2026 part of the pooled sample:")
    kf, nf = rate(h, h.fresh == 1, "fresh scheme")
    k0, n0 = rate(h, (h.in_force == 0) & (h.unpaid == 0), "no scheme, none announced")
    say(f"  Fisher one-sided p = {stats.fisher_exact([[kf, nf - kf], [k0, n0 - k0]], alternative='greater')[1]:.3f} "
        "(not the confirmatory test: these cases were seen when H7d was proposed)")
    f = d[d.year == 2027].copy()
    say("\n2027 cases, coded on 2026-12-30 before any polling day:")
    for r in f.itertuples():
        status = "excluded (no incumbent govt)" if r.incumbent == "PR" else ("to code" if pd.isna(r.in_force_before_poll) else
                 ("fresh" if str(r.first_paid) >= "2026-03" else "old") if r.in_force else "no scheme")
        say(f"  {r.state:16s} {str(r.incumbent):12s} {str(r.scheme if isinstance(r.scheme, str) else '-')[:52]:52s} {status}  (confidence {r.confidence})")
    res = f[f.incumbent_govt_returned.isin(["yes", "no"])]
    if res.empty:
        say("\nH7-27a/b confirmatory test: awaiting 2027 results (add the 2027 rows to data/elections/state_assembly_2004_2026.csv).")
    else:
        res = res.assign(ret=(res.incumbent_govt_returned == "yes").astype(int))
        say(f"\nH7-27a 2027 alone: {len(res)} resolved")
        rate(res, res.fresh == 1, "fresh scheme (2027)")
        rate(res, res.in_force == 0, "no scheme (2027)")
    (ROOT / "research/results/cash_transfers_2027_summary.txt").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
