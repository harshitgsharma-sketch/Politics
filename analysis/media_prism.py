"""Ideas 1 and 2: did The Lallantop change after Saurabh Dwivedi left, and how do five Hindi channels frame politics?

Inputs
  research/coding/title_sample_key.csv   hidden key (video_id, channel, period, title, code_id)
  research/coding/title_codes.csv        blind hand codes: gov, opp in {-1,0,1}; topic in acc/sec/ele/rel/pol/oth/non
  research/coding/title_recodes.csv      blind re-code of a random 10% (reliability)
  data/youtube/<channel>/videos_inventory.csv   full inventories (lexicon complement, views)

Outputs (research/results/)
  media_prism_summary.txt, media_channel_profile.csv, media_did.csv, media_events.csv, media_lexicon_population.csv

Hypotheses: research/01_hypotheses.md sections 1 and 2.
"""
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from title_lexicon import tag  # noqa: E402

OUT = ROOT / "research/results"
CH = ["TheLallantop", "aajtak", "RepublicBharat", "ndtvindia", "ravishkumar.official"]
SHORT = {"TheLallantop": "Lallantop", "aajtak": "Aaj Tak", "RepublicBharat": "Republic Bharat",
         "ndtvindia": "NDTV India", "ravishkumar.official": "Ravish Kumar"}
EVENTS = {
    "vote_chori_SIR_EC": r"vote chori|वोट चोर|\bsir\b|एसआईआर|voter list|वोटर लिस्ट|election commission|चुनाव आयोग|gyanesh|ज्ञानेश|\bcec\b|\beci?\b|आयोग",
    "neet_paper_leak": r"neet|नीट|paper leak|पेपर लीक",
    "sindoor_pahalgam_pak": r"sindoor|सिंदूर|pahalgam|पहलगाम|pakistan|पाकिस्तान",
    "results_exit_polls": r"result|नतीजे|रिजल्ट|exit poll|एग्जिट पोल|counting|मतगणना|गिनती",
    "waqf": r"waqf|वक्फ|वक़्फ़",
    "delimitation": r"delimitation|परिसीमन|परिसमीन",
}
INTERVIEW = r"interview|इंटरव्यू|exclusive|jamghat|जमघट|gitn|guest in the newsroom|baithki|बैठकी|podcast|पॉडकास्ट|conclave|agenda aaj tak|panchayat aaj tak"
rng = np.random.default_rng(2026)
lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def kappa(x, y):
    cats = sorted(set(x) | set(y))
    po = (x == y).mean()
    pe = sum((x == c).mean() * (y == c).mean() for c in cats)
    return po, (po - pe) / (1 - pe)


def js(dists):
    """Generalised Jensen-Shannon divergence (bits) of equal-weight distributions (rows)."""
    P = np.asarray(dists, float)
    P = P / P.sum(1, keepdims=True)

    def H(p):
        p = p[p > 0]
        return -(p * np.log2(p)).sum()
    return H(P.mean(0)) - np.mean([H(p) for p in P])


# ---------------------------------------------------------------- load and join
key = pd.read_csv(ROOT / "research/coding/title_sample_key.csv", dtype=str)
codes = pd.read_csv(ROOT / "research/coding/title_codes.csv")
assert codes.code_id.is_unique and len(codes) == len(key) == 800, "coding incomplete"
D = key.merge(codes, on="code_id", validate="1:1")
D["post"] = (D.period == "post").astype(int)
D["lt"] = (D.channel == "TheLallantop").astype(int)
D["political"] = D.topic != "non"
D["gov_crit"] = (D.gov == -1).astype(int)
D["gov_fav"] = (D.gov == 1).astype(int)
D["opp_crit"] = (D.opp == -1).astype(int)
D["opp_fav"] = (D.opp == 1).astype(int)
D["stance"] = ((D.gov != 0) | (D.opp != 0)).astype(int)
D["slant"] = D.gov - D.opp           # + = pro-government framing, - = anti-government
D["lean"] = np.sign(D.slant).map({-1: "anti_gov", 0: "neutral", 1: "pro_gov"})
D["acc"] = (D.topic == "acc").astype(int)
D["sec"] = (D.topic == "sec").astype(int)
for k, r in EVENTS.items():
    D["ev_" + k] = D.title.str.contains(r, case=False, regex=True)

say("MEDIA PRISM: blind hand-coded titles (800 = 5 channels x 2 periods x 80)")
say("pre = 2025 uploads; post = Feb-Dec 2026 uploads; Jan 2026 dropped (exit on 2026-01-05)")
say("")

# ---------------------------------------------------------------- reliability
rc = pd.read_csv(ROOT / "research/coding/title_recodes.csv").merge(codes, on="code_id", suffixes=("_2", "_1"))
say(f"RELIABILITY (same coder, blind re-code of a random 10%, n={len(rc)}; test-retest, not inter-coder)")
for c in ["gov", "opp", "topic"]:
    po, kp = kappa(rc[c + "_1"], rc[c + "_2"])
    say(f"  {c:5s} agreement {po:.1%}  Cohen kappa {kp:.2f}")
say("")

# ---------------------------------------------------------------- channel profile
P = D[D.political]
prof = []
for (ch, per), g in P.groupby(["channel", "period"]):
    n = len(g)
    row = {"channel": SHORT[ch], "period": per, "n_political": n}
    for c in ["gov_crit", "gov_fav", "opp_crit", "opp_fav", "stance", "acc", "sec"]:
        row[c] = g[c].mean()
    lo, hi = wilson(g.gov_crit.sum(), n)
    row["gov_crit_lo"], row["gov_crit_hi"] = lo, hi
    row["slant_mean"] = g.slant.mean()
    for t in ["acc", "sec", "ele", "rel", "pol", "oth"]:
        row["topic_" + t] = (g.topic == t).mean()
    prof.append(row)
prof = pd.DataFrame(prof)
order = {SHORT[c]: i for i, c in enumerate(CH)}
prof = prof.sort_values(["period", "channel"], key=lambda s: s.map(order) if s.name == "channel" else s, ascending=[False, True])
prof.round(4).to_csv(OUT / "media_channel_profile.csv", index=False)
say("CHANNEL PROFILE (political titles only; shares)")
say(prof[["channel", "period", "n_political", "gov_crit", "gov_crit_lo", "gov_crit_hi", "gov_fav", "opp_crit",
          "opp_fav", "slant_mean", "acc", "sec"]].round(3).to_string(index=False))
say("")

# ---------------------------------------------------------------- H1: DiD Lallantop vs Aaj Tak
did_rows = []


def did(data, y, treat, ctrl="aajtak", label=None):
    d = data[data.channel.isin([treat, ctrl])].copy()
    d["T"] = (d.channel == treat).astype(int)
    cell = d.groupby(["T", "post"])[y].mean()
    pp = (cell[(1, 1)] - cell[(1, 0)]) - (cell[(0, 1)] - cell[(0, 0)])
    # bootstrap within cells
    boots = []
    groups = {k: g[y].values for k, g in d.groupby(["T", "post"])}
    for _ in range(4000):
        m = {k: rng.choice(v, len(v)).mean() for k, v in groups.items()}
        boots.append((m[(1, 1)] - m[(1, 0)]) - (m[(0, 1)] - m[(0, 0)]))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    OR = orlo = orhi = p = np.nan
    if set(d[y].unique()) <= {0, 1}:
        OR, orlo, orhi, p = ratio_of_odds_ratios(d, y)
    else:
        f = smf.ols(f"{y} ~ T*post", d).fit(cov_type="HC1")
        p = f.pvalues["T:post"]
    r = {"test": label or y, "treated": SHORT[treat], "control": SHORT[ctrl], "n": len(d),
         "treat_pre": cell[(1, 0)], "treat_post": cell[(1, 1)], "ctrl_pre": cell[(0, 0)], "ctrl_post": cell[(0, 1)],
         "did_pp": pp, "did_lo": lo, "did_hi": hi, "OR": OR, "OR_lo": orlo, "OR_hi": orhi, "p": p}
    did_rows.append(r)
    return r


def ratio_of_odds_ratios(d, y, T="T", X="post"):
    """DiD on the log-odds scale with the Haldane-Anscombe +0.5 correction (zero cells are common here:
    a logit with an interaction separates). Woolf SE over the 8 cells; two-sided normal p."""
    cells = {}
    for t in (0, 1):
        for x in (0, 1):
            g = d[(d[T] == t) & (d[X] == x)][y]
            cells[(t, x)] = (g.sum() + 0.5, (1 - g).sum() + 0.5)
    lo = lambda c: np.log(c[0] / c[1])  # noqa: E731
    b = (lo(cells[(1, 1)]) - lo(cells[(1, 0)])) - (lo(cells[(0, 1)]) - lo(cells[(0, 0)]))
    se = np.sqrt(sum(1 / a + 1 / n for a, n in cells.values()))
    return np.exp(b), np.exp(b - 1.96 * se), np.exp(b + 1.96 * se), 2 * stats.norm.sf(abs(b / se))


def show(r, unit="pp"):
    s = (f"  {r['test']:28s} {r['treated']:>15s} {r['treat_pre']:.3f}->{r['treat_post']:.3f} | "
         f"{r['control']} {r['ctrl_pre']:.3f}->{r['ctrl_post']:.3f} | DiD {r['did_pp']:+.3f} "
         f"[{r['did_lo']:+.3f},{r['did_hi']:+.3f}]")
    if not np.isnan(r["OR"]):
        s += f" OR {r['OR']:.2f} [{r['OR_lo']:.2f},{r['OR_hi']:.2f}]"
    s += f" p={r['p']:.3f}"
    say(s)


say("H1 DIFFERENCE-IN-DIFFERENCES: Lallantop vs Aaj Tak (same group, no editor change)")
say("  pre-registered: H1a supported if OR < 1 with CI excluding 1 for government-critical titles")
show(did(P, "gov_crit", "TheLallantop", label="H1a gov-critical (political)"))
S = P[P.stance == 1].copy()
show(did(S, "gov_crit", "TheLallantop", label="H1a gov-crit | stance-bearing"))
C = P[(P.gov_crit == 1) | (P.opp_crit == 1)].copy()
C["crit_target_gov"] = ((C.gov_crit == 1) & (C.opp_crit == 0)).astype(int)
show(did(C, "crit_target_gov", "TheLallantop", label="H1a critical aimed at gov"))
show(did(P, "slant", "TheLallantop", label="slant (gov - opp, -2..2)"))
show(did(P, "opp_crit", "TheLallantop", label="opp-critical"))
show(did(P, "acc", "TheLallantop", label="H1b accountability topic"))
show(did(P, "sec", "TheLallantop", label="H1b security topic"))
R = P[~P.ev_results_exit_polls]
show(did(R, "gov_crit", "TheLallantop", label="robust: drop results titles"))
show(did(P, "gov_crit", "TheLallantop", ctrl="RepublicBharat", label="H1d alt control: Republic"))
show(did(P, "gov_crit", "TheLallantop", ctrl="ndtvindia", label="H1d alt control: NDTV"))
say("")
say("PLACEBO DiDs (every other channel vs Aaj Tak on gov-critical share): is Lallantop's change unusual?")
for ch in ["RepublicBharat", "ndtvindia", "ravishkumar.official"]:
    show(did(P, "gov_crit", ch, label="placebo gov-critical"))
say("")

# ---------------------------------------------------------------- H2a: channel differences
say("H2a: channels differ in government stance (chi-square on gov in {-1,0,+1}, political titles)")
for per in ["pre", "post", None]:
    g = P if per is None else P[P.period == per]
    tab = pd.crosstab(g.channel, g.gov)
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    n = tab.values.sum()
    V = np.sqrt(chi2 / (n * (min(tab.shape) - 1)))
    say(f"  {per or 'pooled':6s} chi2={chi2:.1f} dof={dof} p={p:.2g} Cramer's V={V:.2f}")
rank = P.groupby("channel").gov_crit.mean().sort_values(ascending=False)
say("  gov-critical ranking (pooled): " + " > ".join(f"{SHORT[c]} {v:.0%}" for c, v in rank.items()))
rank2 = P.groupby("channel").slant.mean().sort_values()
say("  mean slant (most anti- to most pro-government): " + " < ".join(f"{SHORT[c]} {v:+.2f}" for c, v in rank2.items()))
say("  expected order (pre-registered): Ravish > NDTV India ~ Lallantop > Aaj Tak > Republic Bharat")
say("")

# ---------------------------------------------------------------- H2b: event JS divergence
say("H2b: framing divergence by event (generalised Jensen-Shannon over the 5 channels' lean distributions)")
ev_rows = []
LEANS = ["anti_gov", "neutral", "pro_gov"]
boot_js = {}
for k in EVENTS:
    E = P[P["ev_" + k]]
    ns = E.groupby("channel").size().reindex(CH, fill_value=0)
    if (ns < 3).any():
        say(f"  {k:22s} skipped: n per channel {ns.tolist()}")
        continue
    dist = [E[E.channel == c].lean.value_counts().reindex(LEANS, fill_value=0).values + 0.5 for c in CH]
    val = js(dist)
    bs = []
    for _ in range(2000):
        dd = []
        for c in CH:
            v = E[E.channel == c].lean.values
            s = pd.Series(rng.choice(v, len(v))).value_counts().reindex(LEANS, fill_value=0).values + 0.5
            dd.append(s)
        bs.append(js(dd))
    boot_js[k] = np.array(bs)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    shares = {SHORT[c]: f"{(E[E.channel == c].lean == 'anti_gov').mean():.0%}/{(E[E.channel == c].lean == 'pro_gov').mean():.0%}" for c in CH}
    ev_rows.append({"event": k, "n": len(E), "n_per_channel": "/".join(map(str, ns.tolist())), "JS_bits": val, "lo": lo, "hi": hi, **shares})
    say(f"  {k:22s} n={len(E):3d} ({'/'.join(map(str, ns.tolist()))})  JS={val:.3f} [{lo:.3f},{hi:.3f}]  anti/pro: {shares}")
pd.DataFrame(ev_rows).round(4).to_csv(OUT / "media_events.csv", index=False)
if {"vote_chori_SIR_EC", "sindoor_pahalgam_pak"} <= boot_js.keys():
    dif = boot_js["vote_chori_SIR_EC"] - boot_js["sindoor_pahalgam_pak"]
    say(f"  JS(vote chori/SIR/EC) - JS(Sindoor/Pahalgam/Pak) = {dif.mean():+.3f}, share of bootstraps > 0: {(dif > 0).mean():.0%}")
if {"vote_chori_SIR_EC", "results_exit_polls"} <= boot_js.keys():
    dif = boot_js["vote_chori_SIR_EC"] - boot_js["results_exit_polls"]
    say(f"  JS(vote chori/SIR/EC) - JS(results/exit polls)     = {dif.mean():+.3f}, share of bootstraps > 0: {(dif > 0).mean():.0%}")
say("")

# ---------------------------------------------------------------- H2d: centroid distance
say("H2d: distance of each channel's stance vector [P(gov-),P(gov+),P(opp-),P(opp+)] to the 5-channel centroid")
VEC = ["gov_crit", "gov_fav", "opp_crit", "opp_fav"]


def dists(df):
    M = df.groupby("channel")[VEC].mean().reindex(CH)
    c = M.mean()
    return np.sqrt(((M - c) ** 2).sum(1))


d0 = dists(P)
closest = []
for _ in range(2000):
    bs = pd.concat([g.sample(len(g), replace=True, random_state=int(rng.integers(1e9))) for _, g in P.groupby("channel")])
    closest.append(dists(bs).idxmin())
cl = pd.Series(closest).value_counts(normalize=True)
for c in CH:
    say(f"  {SHORT[c]:16s} distance {d0[c]:.3f}   P(closest) {cl.get(c, 0):.0%}")
# leave-one-out: distance of each channel to the centroid of the OTHER four (Ravish's outlying position
# pulls the 5-channel centroid towards the critical end)
M = P.groupby("channel")[VEC].mean().reindex(CH)
for c in CH:
    others = M.drop(c).mean()
    say(f"  leave-one-out {SHORT[c]:16s} distance to the other four's centroid {np.sqrt(((M.loc[c] - others) ** 2).sum()):.3f}")
M4 = M.drop("ravishkumar.official")
d4 = np.sqrt(((M4 - M4.mean()) ** 2).sum(1))
say("  without Ravish: closest to the 4-channel centroid = " + SHORT[d4.idxmin()] + " " + ", ".join(f"{SHORT[c]} {v:.3f}" for c, v in d4.items()))
for per in ["pre", "post"]:
    dd = dists(P[P.period == per])
    say(f"  {per}: closest = {SHORT[dd.idxmin()]} ({dd.min():.3f}); Lallantop {dd['TheLallantop']:.3f}")
say("")

# ---------------------------------------------------------------- H1c: interview guests (lexicon, full pool)
say("H1c + H2c + agenda on the FULL political long-form pool (lexicon, no hand codes)")
pop = []
for h in CH:
    d = pd.read_csv(ROOT / f"data/youtube/{h}/videos_inventory.csv", dtype={"approx_date": str})
    d = d[d.is_short == 0].copy()
    d["period"] = np.where(d.approx_date == "2025", "pre",
                           np.where(d.approx_date.fillna("").str.match(r"2026-(0[2-9]|1[0-2])"), "post", None))
    d = d[d.period.notna()]
    d = d.join(pd.DataFrame([tag(t) for t in d.title], index=d.index))
    d = d[d.political & ~d.title.str.contains("#shorts", case=False)]
    d["channel"] = h
    d["interview"] = d.title.str.contains(INTERVIEW, case=False, regex=True)
    pop.append(d)
pop = pd.concat(ignore_index=True, objs=pop)
pop["views"] = pd.to_numeric(pop.views, errors="coerce")
L = []
for (ch, per), g in pop.groupby(["channel", "period"]):
    iv = g[g.interview]
    L.append({"channel": SHORT[ch], "period": per, "n": len(g),
              "acc_share": g.topic_accountability.mean(), "sec_share": g.topic_security_nation.mean(),
              "rel_share": g.topic_religion_identity.mean(), "ele_share": g.topic_elections.mean(),
              "gov_actor": g.gov_actor.mean(), "opp_actor": g.opp_actor.mean(),
              "n_interview": len(iv), "iv_gov_only": (iv.gov_actor & ~iv.opp_actor).mean() if len(iv) else np.nan,
              "iv_opp_only": (iv.opp_actor & ~iv.gov_actor).mean() if len(iv) else np.nan,
              "median_views": g.views.median(),
              "median_views_acc": g[g.topic_accountability].views.median(),
              "median_views_sec": g[g.topic_security_nation].views.median()})
L = pd.DataFrame(L)
L.round(4).to_csv(OUT / "media_lexicon_population.csv", index=False)
say(L.round(3).to_string(index=False))
# H1b on population: logit DiD on accountability lexicon
pp = pop[pop.channel.isin(["TheLallantop", "aajtak"])].copy()
pp["T"] = (pp.channel == "TheLallantop").astype(int)
pp["post"] = (pp.period == "post").astype(int)
for y in ["topic_accountability", "topic_security_nation"]:
    pp[y] = pp[y].astype(int)
    OR, lo_, hi_, p_ = ratio_of_odds_ratios(pp, y)
    say(f"  population DiD {y} (Lallantop vs Aaj Tak): ratio of odds ratios {OR:.2f} [{lo_:.2f},{hi_:.2f}] p={p_:.3f}")
# H2c: accountability share across channels (post period, where volume is comparable)
tab = pd.crosstab(pop.channel, pop.topic_accountability)
chi2, p, _, _ = stats.chi2_contingency(tab)
say(f"  H2c accountability share differs across channels: chi2={chi2:.1f} p={p:.2g}")
# H1c guests
iv = pp[pp.interview & (pp.gov_actor ^ pp.opp_actor)].copy()
iv["gov_guest"] = iv.gov_actor.astype(int)
cell = iv.groupby(["T", "post"]).gov_guest.agg(["mean", "size"])
say("  H1c interview titles naming only one side; share naming the government side:")
say("  " + cell.round(3).to_string().replace("\n", "\n  "))
OR, lo_, hi_, p_ = ratio_of_odds_ratios(iv, "gov_guest")
say(f"  H1c DiD ratio of odds ratios {OR:.2f} [{lo_:.2f},{hi_:.2f}] p={p_:.3f}  (small n; GOV lexicon includes 'sarkar'/'minister')")
for t, nm in [(1, "Lallantop"), (0, "Aaj Tak")]:
    g = iv[iv["T"] == t]
    tb = pd.crosstab(g.post, g.gov_guest).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    say(f"  {nm}: Fisher exact pre vs post p={stats.fisher_exact(tb.values)[1]:.3f}")

pd.DataFrame(did_rows).round(4).to_csv(OUT / "media_did.csv", index=False)
(OUT / "media_prism_summary.txt").write_text("\n".join(lines) + "\n")
