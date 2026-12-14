"""Idea 8: attention vs votes (hype index) for the six state elections of 2025-2026.

Attention of party p in election e = (number of long-form titles in the 5 channels that mention
the state and p) x (median views of those titles), normalised over the parties listed for e.
Votes = party vote share (data/elections/vote_shares_2025_2026.csv) normalised over the same parties.
Hype ratio = attention share / vote share. Hypotheses H8a-c: research/01_hypotheses.md section 8.

Two actor specifications:
  wide   party names + state leaders + national leaders (Modi/Shah count for BJP, Rahul/Kharge for INC)
  narrow party names + state leaders only
Outputs: research/results/attention_votes.csv, attention_votes_summary.txt
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/results"
CH = ["TheLallantop", "aajtak", "RepublicBharat", "ndtvindia", "ravishkumar.official"]

NATIONAL = {"BJP": r"modi|मोदी|amit shah|अमित शाह|nadda|नड्डा",
            "INC": r"rahul|राहुल|kharge|खरगे|खड़गे|priyanka|प्रियंका"}
# party -> regex for name + in-state leaders (Hindi + English)
PARTIES = {
    "Delhi 2025": {
        "BJP": r"\bbjp\b|भाजपा|बीजेपी|parvesh|प्रवेश वर्मा|rekha gupta|रेखा गुप्ता|virendra sachdeva|सचदेवा",
        "AAP": r"\baap\b|aam aadmi|आम आदमी|kejriwal|केजरीवाल|atishi|आतिशी|sisodia|सिसोदिया|saurabh bharadwaj|सौरभ भारद्वाज",
        "INC": r"congress|कांग्रेस|sandeep dikshit|संदीप दीक्षित|devender yadav|देवेंद्र यादव",
    },
    "Bihar 2025": {
        "BJP": r"\bbjp\b|भाजपा|बीजेपी|samrat|सम्राट|vijay sinha|विजय सिन्हा|giriraj|गिरिराज",
        "JD(U)": r"jdu|jd\(u\)|जदयू|जेडीयू|nitish|नीतीश|sanjay jha|संजय झा",
        "RJD": r"\brjd\b|राजद|आरजेडी|tejashwi|तेजस्वी|lalu|लालू|tej ?pratap|तेज ?प्रताप|rabri|राबड़ी|misa|मीसा",
        "INC": r"congress|कांग्रेस|kanhaiya|कन्हैया|pappu yadav|पप्पू यादव",
        "LJP(RV)": r"chirag|चिराग|\bljp\b|लोजपा",
        "Jan Suraaj": r"jan suraa?j|जन सुराज|prashant kishor|प्रशांत किशोर|\bpk\b",
        "AIMIM": r"aimim|owaisi|ओवैसी",
        "BSP": r"\bbsp\b|बसपा|mayawati|मायावती",
    },
    "West Bengal 2026": {
        "BJP": r"\bbjp\b|भाजपा|बीजेपी|suvendu|शुभेंदु|sukanta|सुकांत|samik|शमीक",
        "TMC": r"\btmc\b|टीएमसी|trinamool|तृणमूल|mamata|ममता|abhishek banerjee|अभिषेक बनर्जी|didi|दीदी",
        "CPI(M)": r"cpi ?\(?m\)?|सीपीएम|left front|वाम",
        "INC": r"congress|कांग्रेस|adhir|अधीर",
        "AJUP": r"humayun|हुमायूं|हुमायूँ|ajup|unnayan",
    },
    "Tamil Nadu 2026": {
        "TVK": r"\btvk\b|टीवीके|thalapathy|थलापति|थलपति|actor vijay|vijay|विजय",
        "DMK": r"\bdmk\b|डीएमके|stalin|स्टालिन|udhayanidhi|उदयनिधि",
        "AIADMK": r"aiadmk|admk|एआईएडीएमके|अन्नाद्रमुक|palaniswami|eps\b|पलानीस्वामी",
        "NTK": r"\bntk\b|seeman|सीमान|naam tamilar",
        "INC": r"congress|कांग्रेस",
        "BJP": r"\bbjp\b|भाजपा|बीजेपी|annamalai|अन्नामलाई|nainar|नैनार",
        "PMK": r"\bpmk\b|ramadoss|रामदॉस|anbumani|अंबुमणि",
    },
    "Kerala 2026": {
        "INC": r"congress|कांग्रेस|\budf\b|satheesan|सतीशन|venugopal|वेणुगोपाल|tharoor|थरूर|chennithala",
        "CPI(M)": r"cpi ?\(?m\)?|सीपीएम|\bldf\b|vijayan|विजयन|left|वाम",
        "IUML": r"iuml|muslim league|मुस्लिम लीग",
        "BJP": r"\bbjp\b|भाजपा|बीजेपी|rajeev chandrasekhar|राजीव चंद्रशेखर|suresh gopi|सुरेश गोपी",
    },
    "Assam 2026": {
        "BJP": r"\bbjp\b|भाजपा|बीजेपी|himanta|हिमंत|sonowal|सोनोवाल",
        "INC": r"congress|कांग्रेस|gaurav gogoi|गौरव गोगोई|gogoi|गोगोई",
        "AGP": r"\bagp\b|asom gana|असम गण परिषद|atul bora",
        "AIUDF": r"aiudf|ajmal|अजमल",
        "BPF": r"\bbpf\b|bodoland|बोडोलैंड",
        "Raijor Dal": r"raijor|akhil gogoi|अखिल गोगोई",
    },
}
STATE = {
    "Delhi 2025": r"delhi|दिल्ली",
    "Bihar 2025": r"bihar|बिहार|patna|पटना",
    "West Bengal 2026": r"bengal|बंगाल|kolkata|कोलकाता|mamata|ममता|suvendu|शुभेंदु|bhowanipore|bhawanipur|भवानीपुर",
    "Tamil Nadu 2026": r"tamil|तमिल|chennai|चेन्नई|stalin|स्टालिन|thalapathy|थलापति|\btvk\b",
    "Kerala 2026": r"kerala|केरल|keralam",
    "Assam 2026": r"assam|असम|himanta|हिमंत",
}
ELEC = r"election|चुनाव|chunav|vote|वोट|voting|exit poll|एग्जिट|result|नतीजे|रिजल्ट|seat|सीट|rally|रैली|campaign|प्रचार|cm |मुख्यमंत्री|सरकार|govt|सर्वे|survey|poll|मतगणना|counting|candidate|उम्मीदवार|टिकट|ticket|gathbandhan|गठबंधन|alliance"
# windows: campaign year(s) up to results; results dates (ECI): Delhi 2025-02-08, Bihar 2025-11-14, the 2026 four on 2026-05-04
WINDOW = {"Delhi 2025": ("2024-07", "2025-02"), "Bihar 2025": ("2025-01", "2025-11"),
          **{k: ("2025-07", "2026-05") for k in ["West Bengal 2026", "Tamil Nadu 2026", "Kerala 2026", "Assam 2026"]}}
VOTE_DAY = {"Delhi 2025": "2025-02-05", "Bihar 2025": "2025-11-11", "West Bengal 2026": "2026-04-29",
            "Tamil Nadu 2026": "2026-04-23", "Kerala 2026": "2026-04-09", "Assam 2026": "2026-04-09"}

lines = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


# ------------------------------------------------------------ titles with best-available dates
rows = []
for h in CH:
    d = pd.read_csv(ROOT / f"data/youtube/{h}/videos_inventory.csv", dtype={"approx_date": str})
    meta = ROOT / f"data/youtube/{h}/videos_meta.csv"
    if meta.exists():
        m = pd.read_csv(meta, dtype=str)[["video_id", "publish_date"]].drop_duplicates("video_id")
        d = d.merge(m, on="video_id", how="left")
    else:
        d["publish_date"] = np.nan
    d["channel"] = h
    rows.append(d)
T = pd.concat(rows, ignore_index=True)
T = T[(T.is_short == 0) & ~T.title.str.contains("#shorts", case=False)].copy()
T["views"] = pd.to_numeric(T.views, errors="coerce")
T["month"] = T.publish_date.str[:7].where(T.publish_date.notna(), T.approx_date)  # "2025" if only year known
T["exact"] = T.publish_date.notna() | T.approx_date.str.len().ge(7)
say("ATTENTION VS VOTES: 6 state elections, 5 Hindi channels, long-form titles")
say(f"titles: {len(T)}; month-precise: {T.exact.mean():.0%}")
say("")


def in_window(m, lo, hi):
    m = str(m)
    if len(m) == 4:   # year-only rows: keep if that year overlaps the window
        return lo[:4] <= m <= hi[:4]
    return lo <= m <= hi


res = []
for e, parties in PARTIES.items():
    lo, hi = WINDOW[e]
    S = T[T.month.apply(lambda m: in_window(m, lo, hi))]
    S = S[S.title.str.contains(STATE[e], case=False, regex=True)]
    for spec in ["wide", "narrow"]:
        regs = {p: (r + ("|" + NATIONAL[p] if spec == "wide" and p in NATIONAL else "")) for p, r in parties.items()}
        hits = pd.DataFrame({p: S.title.str.contains(r, case=False, regex=True) for p, r in regs.items()}, index=S.index)
        E = S[hits.any(axis=1) & S.title.str.contains(ELEC, case=False, regex=True)]
        H = hits.loc[E.index]
        for p in parties:
            g = E[H[p]]
            res.append({"election": e, "spec": spec, "party": p, "n_titles": len(g),
                        "median_views": g.views.median() if len(g) else 0.0, "sum_views": g.views.sum(),
                        "n_titles_exact_prevote": int(((g.publish_date.notna()) & (g.publish_date <= VOTE_DAY[e])).sum()),
                        "n_election_titles": len(E)})
R = pd.DataFrame(res)
R["attn"] = R.n_titles * R.median_views
V = pd.read_csv(ROOT / "data/elections/vote_shares_2025_2026.csv")
R = R.merge(V[["election", "party", "pct", "new_entrant"]], on=["election", "party"], validate="m:1")
g = R.groupby(["election", "spec"])
R["attn_share"] = R.attn / g.attn.transform("sum")
R["count_share"] = R.n_titles / g.n_titles.transform("sum")
R["views_share"] = R.sum_views / g.sum_views.transform("sum")
R["vote_share"] = R.pct / g.pct.transform("sum")
R["log_hype"] = np.log((R.attn_share + 0.005) / R.vote_share)
NATIONAL_PARTIES = {"BJP", "INC", "BSP", "AIMIM", "CPI(M)"}
R["kind"] = np.where(R.new_entrant == 1, "new entrant", np.where(R.party.isin(NATIONAL_PARTIES), "national", "established regional"))
R.round(4).to_csv(OUT / "attention_votes.csv", index=False)

for spec in ["wide", "narrow"]:
    X = R[R.spec == spec]
    say(f"=== specification: {spec} ===")
    for e, gg in X.groupby("election", sort=False):
        say(f"  {e} ({gg.n_election_titles.iloc[0]} election titles)")
        for r in gg.sort_values("vote_share", ascending=False).itertuples():
            say(f"    {r.party:11s} vote {r.vote_share:6.1%}  attention {r.attn_share:6.1%}  (titles {r.n_titles:3d}, median views {r.median_views:>9,.0f})  hype x{(r.attn_share / r.vote_share):5.2f}")
    pr, pp = stats.pearsonr(X.vote_share, X.attn_share)
    sr, sp = stats.spearmanr(X.vote_share, X.attn_share)
    resid = X.attn_share - X.vote_share
    say(f"  H8a: Pearson r={pr:.2f} (p={pp:.3f}), Spearman rho={sr:.2f} (p={sp:.3f}), n={len(X)}; "
        f"RMSE {np.sqrt((resid ** 2).mean()):.1%}; median |attention - vote| {resid.abs().median():.1%}")
    for alt in ["count_share", "views_share"]:
        say(f"       robustness {alt}: Spearman rho={stats.spearmanr(X.vote_share, X[alt])[0]:.2f}")
    k = X.groupby("kind").log_hype.agg(["median", "size"])
    say("  H8b: median log hype ratio by kind: " + "; ".join(f"{i} {r['median']:+.2f} (n={int(r['size'])})" for i, r in k.iterrows()))
    ne, rest = X[X.kind == "new entrant"].log_hype, X[X.kind != "new entrant"].log_hype
    say(f"       new entrants vs rest: Mann-Whitney U p={stats.mannwhitneyu(ne, rest, alternative='greater').pvalue:.3f} (one-sided)")
    reg = X[X.kind == "established regional"].log_hype
    say(f"       established regional under-attended: {int((reg < 0).sum())}/{len(reg)} below parity, sign test p="
        f"{stats.binomtest(int((reg < 0).sum()), len(reg), 0.5, alternative='greater').pvalue:.3f}")
    bjp = X[X.party == "BJP"].log_hype
    say(f"       BJP hype ratio by election: " + ", ".join(f"{e.split()[0]} x{np.exp(v):.1f}" for e, v in zip(X[X.party == 'BJP'].election, bjp)))
    say("")

# ------------------------------------------------------------ H8c: attention strictly before polling
say("=== H8c: attention measured only from titles dated before polling (month-precise or exact dates) ===")
say("2026 elections: titles dated 2025-07..2026-03 (polling began 2026-04-09). Bihar: exact publish_date <= 2025-11-05.")
pre = []
for e, parties in PARTIES.items():
    if e == "Delhi 2025":
        continue
    if e == "Bihar 2025":
        S = T[T.publish_date.notna() & (T.publish_date >= "2025-01-01") & (T.publish_date <= "2025-11-05")]
    else:
        S = T[T.month.str.len().eq(7) & T.month.between("2025-07", "2026-03")]
    S = S[S.title.str.contains(STATE[e], case=False, regex=True)]
    regs = {p: (r + ("|" + NATIONAL[p] if p in NATIONAL else "")) for p, r in parties.items()}
    hits = pd.DataFrame({p: S.title.str.contains(r, case=False, regex=True) for p, r in regs.items()}, index=S.index)
    E = S[hits.any(axis=1) & S.title.str.contains(ELEC, case=False, regex=True)]
    H = hits.loc[E.index]
    for p in parties:
        g = E[H[p]]
        pre.append({"election": e, "party": p, "n": len(g), "attn": len(g) * (g.views.median() if len(g) else 0), "N": len(E)})
Q = pd.DataFrame(pre).merge(V[["election", "party", "pct"]], on=["election", "party"])
gq = Q.groupby("election")
Q["attn_share"] = Q.attn / gq.attn.transform("sum")
Q["vote_share"] = Q.pct / gq.pct.transform("sum")
for e, gg in Q.groupby("election", sort=False):
    top_a, top_v = gg.loc[gg.attn_share.idxmax(), "party"], gg.loc[gg.vote_share.idxmax(), "party"]
    say(f"  {e} ({gg.N.iloc[0]} pre-vote titles): most-attended {top_a}, top vote-getter {top_v}  " +
        ", ".join(f"{r.party} {r.attn_share:.0%}/{r.vote_share:.0%}" for r in gg.sort_values('vote_share', ascending=False).itertuples()))
ok = Q[Q.N >= 10]
say(f"  pre-vote Spearman rho (elections with >=10 titles, n={len(ok)}): {stats.spearmanr(ok.vote_share, ok.attn_share)[0]:.2f}")
Q.round(4).to_csv(OUT / "attention_votes_prevote.csv", index=False)

(OUT / "attention_votes_summary.txt").write_text("\n".join(lines) + "\n")
