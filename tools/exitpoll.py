"""Exit-poll correction rule R1 (research/01_hypotheses.md section 12, pre-registered in 67eed28).

Shared by analysis/exit_poll_correction.py (leave-one-election-out backtest), tools/exit_poll_night.py (exit-poll
night) and tools/score_results.py (results time). Works in % of the House throughout.
"""
import numpy as np
import pandas as pd

AGG = {"Poll of Polls", "Average", "Aggregate poll", "Overall Average"}
MIN_POLLSTER_ELECTIONS = 4
COVER = 80  # nominal coverage of the corrected range, %


def prepare(df):
    d = df.dropna(subset=["proj_low", "proj_high"]).copy()
    d = d[~d.pollster.isin(AGG)]
    d["mid"] = (d.proj_low + d.proj_high) / 2
    return d


def leader_rows(d):
    """One row per (election, pollster) with at least two alliances: the poll leader and its projection."""
    out = []
    for (e, p), g in d.groupby(["election", "pollster"]):
        if len(g) < 2:
            continue
        lead = g.loc[g["mid"].idxmax()]
        row = {"election": e, "pollster": p, "alliance": lead.alliance, "total": lead.total_seats, "mid": lead["mid"],
               "low": lead.proj_low, "high": lead.proj_high, "mid_pct": 100 * lead["mid"] / lead.total_seats}
        if "actual" in g and pd.notna(lead.get("actual")):
            row["actual"] = lead.actual
            row["err_pct"] = 100 * (lead.actual - lead["mid"]) / lead.total_seats
        out.append(row)
    return pd.DataFrame(out)


def fit(history):
    """b per pollster (>= 4 past elections) or pooled, and the pooled 80th percentile of |residual| after correction."""
    L = leader_rows(prepare(history))
    pooled = float(L.err_pct.median())
    per = {p: float(g.err_pct.median()) for p, g in L.groupby("pollster") if g.election.nunique() >= MIN_POLLSTER_ELECTIONS}
    resid = L.err_pct - L.pollster.map(per).fillna(pooled)
    half = float(np.percentile(np.abs(resid), COVER))
    return {"pooled_b": pooled, "pollster_b": per, "half_width_pct": half, "n_leader_rows": len(L),
            "n_elections": int(L.election.nunique())}


def correct(polls, model):
    """Apply R1 to one election's raw polls. Returns per-pollster per-alliance corrected rows and a poll of polls."""
    d = prepare(polls)
    rows = []
    for p, g in d.groupby("pollster"):
        if len(g) < 2:
            continue
        total = g.total_seats.iloc[0]
        b = model["pollster_b"].get(p, model["pooled_b"])
        lead_i = g["mid"].idxmax()
        lead_new = g.loc[lead_i, "mid"] + b * total / 100
        S, others = g["mid"].sum(), g.drop(lead_i)
        scale = (S - lead_new) / (S - g.loc[lead_i, "mid"]) if S > g.loc[lead_i, "mid"] else 1.0
        hw = model["half_width_pct"] * total / 100
        for i, r in g.iterrows():
            mid = lead_new if i == lead_i else r["mid"] * scale
            rows.append({"pollster": p, "alliance": r.alliance, "total": total, "raw_low": r.proj_low, "raw_high": r.proj_high,
                         "raw_mid": r["mid"], "is_leader": i == lead_i, "b_pct": b if i == lead_i else np.nan,
                         "b_source": ("pollster" if p in model["pollster_b"] else "pooled") if i == lead_i else "",
                         "corr_mid": mid, "corr_low": max(0, mid - hw), "corr_high": min(total, mid + hw)})
    C = pd.DataFrame(rows)
    if C.empty:
        return C, C
    total = C.total.iloc[0]
    hw = model["half_width_pct"] * total / 100
    pop = C.groupby("alliance").agg(pollsters=("pollster", "nunique"), raw_mid=("raw_mid", "median"), corr_mid=("corr_mid", "median")).reset_index()
    pop["corr_low"] = (pop.corr_mid - hw).clip(lower=0)
    pop["corr_high"] = (pop.corr_mid + hw).clip(upper=total)
    pop["total"] = total
    return C, pop.sort_values("corr_mid", ascending=False)
