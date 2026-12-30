#!/usr/bin/env python3
"""Monthly media stance tracker (research/01_hypotheses.md section 15).

  python3 -I tools/media_tracker.py inventory [handle ...]   search inventory + exact publish dates (YouTube, slow)
  python3 tools/media_tracker.py sample [--months 2026-07:2026-12] [--n 15]   draw the fixed-size blind sample
  python3 tools/media_tracker.py series                       stance by channel-month from the blind codes

inventory  runs the channel-search inventory (.claude/skills/.../inventory.py) with data/youtube/<h>/queries.txt,
           keeps the dated snapshot in data/youtube/<h>/monthly/inventory_<date>.csv, merges every snapshot and the
           older videos_inventory.csv into tracker_inventory.csv, and fetches exact publish dates with
           tools/enrich_watch.py (one request every ~2.5 s, backs off on HTTP 429) for long-form rows that may fall in
           the tracked window. Descriptions go to data/cache/descriptions/<h>/ (gitignored). Titles and derived
           fields only are committed.
sample     appends one cell per channel-month not yet sampled: n long-form political titles with an exact
           publish_date in that month, seeded draw (seed 2027 + month), shuffled code ids M0000... Existing cells are
           never redrawn, so a new month adds rows without changing old ones.
series     joins research/coding/tracker/codes.csv and writes research/results/media_tracker_monthly.csv,
           media_tracker_summary.txt and dashboard/data/media_tracker.csv.
"""
import argparse
import datetime as dt
import subprocess
import sys
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
YT = ROOT / "data/youtube"
COD = ROOT / "research/coding/tracker"
INV = ROOT / ".claude/skills/youtube-channel-insights/scripts/inventory.py"

# handle: (label, language, group, sibling)
CHANNELS = {
    "TheLallantop": ("The Lallantop", "hi", "India Today", None),
    "aajtak": ("Aaj Tak", "hi", "India Today", None),
    "RepublicBharat": ("Republic Bharat", "hi", "Republic", None),
    "ndtvindia": ("NDTV India", "hi", "NDTV", None),
    "ravishkumar.official": ("Ravish Kumar", "hi", "independent", None),
    "IndiaToday": ("India Today", "en", "India Today", "aajtak"),
    "NDTV": ("NDTV", "en", "NDTV", "ndtvindia"),
    "RepublicWorld": ("Republic World", "en", "Republic", "RepublicBharat"),
    "ABPSanjha": ("ABP Sanjha", "pa", "ABP", None),
    "PuthiyathalaimuraiTV": ("Puthiya Thalaimurai", "ta", "Puthiya Thalaimurai", None),
}
REGIONAL = {h for h, c in CHANNELS.items() if c[1] not in ("hi", "en")}
STATE_QUERIES = {
    "ABPSanjha": ["Bhagwant Mann", "Punjab AAP", "Sukhbir Badal", "Akali Dal", "Partap Bajwa", "Amarinder Singh Raja Warring",
                  "Sunil Jakhar", "Punjab BJP", "Punjab Congress", "Punjab election 2027", "Punjab government", "Kejriwal Punjab"],
    "PuthiyathalaimuraiTV": ["Stalin", "DMK", "Vijay TVK", "TVK", "Edappadi Palaniswami", "AIADMK", "Annamalai",
                             "Tamil Nadu BJP", "Udhayanidhi", "Seeman", "Tamil Nadu government", "Tamil Nadu election"],
}
WINDOW_START = "2026-06"   # enrich rows whose approximate month is this or later (approx dates are +-1 month)
ENRICH_CAP = 30            # per approximate month and channel; YouTube allows ~1 watch page per 2.5 s (change log 15)


def queries_file(h):
    q = YT / h / "queries.txt"
    if not q.exists():
        lines = (YT / "_shared/queries.txt").read_text(encoding="utf-8").splitlines()
        extra = STATE_QUERIES.get(h, [])
        if extra:
            lines += ["# state queries for a regional channel (section 15)"] + extra
        q.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return q


def merged_inventory(h):
    """Union of every snapshot of a channel, newest snapshot's row first."""
    files = sorted((YT / h / "monthly").glob("inventory_*.csv"), reverse=True)
    if (YT / h / "videos_inventory.csv").exists():
        files.append(YT / h / "videos_inventory.csv")
    parts = []
    for f in files:
        d = pd.read_csv(f, dtype=str).fillna("")
        d["snapshot"] = f.stem.replace("inventory_", "") if f.parent.name == "monthly" else "2026-12-14"
        parts.append(d)
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts).drop_duplicates("video_id", keep="first")


def enrich_candidates(h, M, cap=ENRICH_CAP):
    """Long-form, political (lexicon; query match for regional channels) rows whose approximate month may fall in
    the window: a seeded random subset of at most `cap` per approximate month, counting rows already dated."""
    from title_lexicon import tag
    c = M[(M.is_short == "0") & (M.approx_date.str.len() == 7) & (M.approx_date >= WINDOW_START)].copy()
    if h not in REGIONAL:
        c = c[[tag(t)["political"] for t in c.title]]
    meta = YT / h / "videos_meta.csv"
    dated = set(pd.read_csv(meta, dtype=str).video_id) if meta.exists() else set()
    keep = []
    for mo, g in c.groupby("approx_date"):
        have = g[g.video_id.isin(dated)]
        rest = g[~g.video_id.isin(dated)].sort_values("video_id")
        k = max(cap - len(have), 0)
        keep.append(rest.sample(min(k, len(rest)), random_state=2027 + int(mo.replace("-", ""))))
    return pd.concat(keep) if keep else c.iloc[:0]


def cmd_inventory(handles):
    today = dt.date.today().isoformat()
    for h in handles:
        (YT / h / "monthly").mkdir(parents=True, exist_ok=True)
        snap = YT / h / "monthly" / f"inventory_{today}.csv"
        if not snap.exists():
            print("== inventory", h, flush=True)
            subprocess.run([sys.executable, "-I", str(INV), h, str(queries_file(h)), str(snap)], check=True)
        M = merged_inventory(h)
        M.drop(columns=["snapshot"]).to_csv(YT / h / "tracker_inventory.csv", index=False)
        cand = enrich_candidates(h, M)
        tmp = YT / h / "monthly" / "_enrich_todo.csv"
        cand.drop(columns=["snapshot"]).to_csv(tmp, index=False)
        print(f"== enrich {h}: {len(cand)} candidate long-form rows", flush=True)
        subprocess.run([sys.executable, "-I", str(ROOT / "tools/enrich_watch.py"), str(tmp), str(YT / h / "videos_meta.csv"),
                        str(ROOT / "data/cache/descriptions" / h)], check=True)
        tmp.unlink()


def eligible(h):
    from title_lexicon import tag
    inv = YT / h / "tracker_inventory.csv"
    meta = YT / h / "videos_meta.csv"
    if not inv.exists() or not meta.exists():
        return pd.DataFrame(columns=["video_id", "title", "publish_date", "month"])
    d = pd.read_csv(inv, dtype=str).fillna("")
    m = pd.read_csv(meta, dtype=str).fillna("").drop_duplicates("video_id")
    d = d[d.is_short == "0"].merge(m[["video_id", "publish_date", "length_s"]], on="video_id", suffixes=("_inv", ""))
    d = d[d.publish_date.str.match(r"\d{4}-\d{2}-\d{2}")]
    d = d[d.length_s.fillna("0").replace("", "0").astype(int) >= 120]
    d = d[~d.title.str.contains("#shorts", case=False)]
    if h not in REGIONAL:
        d = d[[tag(t)["political"] for t in d.title]]
    d["month"] = d.publish_date.str[:7]
    return d[["video_id", "title", "publish_date", "month"]]


def month_range(spec):
    a, b = spec.split(":")
    return [str(p) for p in pd.period_range(a, b, freq="M")]


def draw(months, n, channels=CHANNELS, elig=eligible):
    """Rows (video_id, channel, month, publish_date, title, pool, flagged) for every channel-month asked for."""
    rows = []
    for h in channels:
        E = elig(h)
        for mo in months:
            g = E[E.month == mo].sort_values("video_id")
            seed = 2027 + int(mo.replace("-", "")) + zlib.crc32(h.encode()) % 1000
            s = g.sample(min(n, len(g)), random_state=seed) if len(g) else g
            for r in s.itertuples():
                rows.append({"video_id": r.video_id, "channel": h, "month": mo, "publish_date": r.publish_date,
                             "title": r.title, "pool": len(g), "flagged": int(len(g) < n)})
    return pd.DataFrame(rows, columns=["video_id", "channel", "month", "publish_date", "title", "pool", "flagged"])


def cmd_sample(months, n):
    COD.mkdir(parents=True, exist_ok=True)
    keyf = COD / "sample_key.csv"
    old = pd.read_csv(keyf, dtype=str) if keyf.exists() else pd.DataFrame(columns=["code_id", "channel", "month"])
    have = set(zip(old.channel, old.month))
    todo = [m for m in months]
    S = draw(todo, n)
    S = S[[(c, m) not in have for c, m in zip(S.channel, S.month)]]
    S = S[~S.video_id.isin(old.get("video_id", pd.Series(dtype=str)))]
    if S.empty:
        print("nothing new to sample")
        return
    S = S.sample(frac=1, random_state=int(months[-1].replace("-", ""))).reset_index(drop=True)
    start = len(old)
    S.insert(0, "code_id", [f"M{start + i:04d}" for i in range(len(S))])
    key = pd.concat([old, S.astype(str)], ignore_index=True)
    key.to_csv(keyf, index=False)
    blind = key[["code_id", "title"]]
    blind.to_csv(COD / "sample_blind.csv", index=False)
    print(f"added {len(S)} titles ({S.groupby(['channel', 'month']).size().shape[0]} cells); "
          f"{int(S.drop_duplicates(['channel', 'month']).flagged.astype(int).sum())} cells below n={n}")


def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def series(key, codes):
    D = key.merge(codes, on="code_id", validate="1:1")
    D = D[D.topic != "non"].copy()
    D["gov"] = D.gov.astype(int)
    D["opp"] = D.opp.astype(int)
    rows = []
    for (h, mo), g in D.groupby(["channel", "month"]):
        n = len(g)
        kg, ko = int((g.gov == -1).sum()), int((g.opp == -1).sum())
        lo, hi = wilson(kg, n)
        olo, ohi = wilson(ko, n)
        rows.append({"channel": h, "label": CHANNELS[h][0], "language": CHANNELS[h][1], "month": mo, "n": n,
                     "gov_crit": kg / n, "gov_crit_lo": lo, "gov_crit_hi": hi, "opp_crit": ko / n, "opp_crit_lo": olo,
                     "opp_crit_hi": ohi, "slant_mean": (g.gov - g.opp).mean(), "thin": int(n < 8)})
    return D, pd.DataFrame(rows)


def perm_homogeneity(month, crit, chi2_obs, reps=10000, seed=2027):
    """P(chi2 >= observed) when the critical labels are shuffled across titles (row and column margins fixed)."""
    rng = np.random.default_rng(seed)
    _, m = np.unique(month, return_inverse=True)
    crit = np.asarray(crit, dtype=int)
    n_m = np.bincount(m).astype(float)
    p = crit.mean()
    e1, e0 = n_m * p, n_m * (1 - p)

    def chi2(o1):
        return ((o1 - e1) ** 2 / e1).sum() + (((n_m - o1) - e0) ** 2 / e0).sum()

    hits = sum(chi2(np.bincount(m, weights=rng.permutation(crit), minlength=len(n_m))) >= chi2_obs - 1e-9 for _ in range(reps))
    return (hits + 1) / (reps + 1)


def cmd_series():
    from scipy import stats
    key = pd.read_csv(COD / "sample_key.csv", dtype=str)
    cf = COD / "codes.csv"
    codes = pd.read_csv(cf, dtype={"code_id": str}) if cf.exists() else pd.DataFrame(columns=["code_id", "gov", "opp", "topic"])
    missing = sorted(set(key.code_id) - set(codes.code_id))
    if missing:
        print(f"{len(missing)} titles not yet coded (first {missing[0]}); series uses coded titles only")
    key = key[key.code_id.isin(codes.code_id)]
    D, S = series(key, codes)
    out = ROOT / "research/results"
    S.round(4).to_csv(out / "media_tracker_monthly.csv", index=False)
    L = ["MEDIA STANCE TRACKER (pre-registered in research/01_hypotheses.md section 15)",
         f"{len(key)} coded titles; {len(D)} political after dropping topic=non; months {S.month.min()}..{S.month.max()}", ""]
    piv = S.pivot(index="label", columns="month", values="gov_crit")
    L += ["government-critical share by channel-month (political titles):", piv.map(lambda v: f"{v:.0%}" if v == v else "").to_string(), ""]
    L.append("H15a English channel vs its Hindi sibling, pooled government-critical share (Fisher exact, two-sided):")
    for h, c in CHANNELS.items():
        if c[3]:
            a, b = D[D.channel == h], D[D.channel == c[3]]
            if len(a) and len(b):
                t = [[(a.gov == -1).sum(), (a.gov != -1).sum()], [(b.gov == -1).sum(), (b.gov != -1).sum()]]
                L.append(f"  {c[0]:15s} {t[0][0]}/{len(a)} = {t[0][0] / len(a):.0%}  vs {CHANNELS[c[3]][0]:15s} "
                         f"{t[1][0]}/{len(b)} = {t[1][0] / len(b):.0%}   p = {stats.fisher_exact(t)[1]:.3f}")
    L += ["", "H15b stability across months (chi-square homogeneity; where expected counts < 5, the p-value is a",
          "  seeded permutation test with margins fixed, the Monte Carlo form of Fisher-Freeman-Halton, 10,000 reps):"]
    for h, g in D.groupby("channel"):
        tab = pd.crosstab(g.month, g.gov == -1)
        if tab.shape[0] > 1 and tab.shape[1] == 2:
            chi2, p, dof, exp = stats.chi2_contingency(tab)
            how = "chi2"
            if (exp < 5).any():
                p, how = perm_homogeneity(g.month.to_numpy(), (g.gov == -1).to_numpy(), chi2), "permutation"
            L.append(f"  {CHANNELS[h][0]:20s} chi2 = {chi2:5.1f} dof {dof}  p = {p:.3f} ({how})")
        else:
            L.append(f"  {CHANNELS[h][0]:20s} no government-critical titles in any month, or one month only")
    L += ["", "H15c continuity: Jul-Dec 2026 tracker vs Feb-Dec 2026 in the 800-title sample (government-critical share):"]
    k800 = pd.read_csv(ROOT / "research/coding/title_sample_key.csv", dtype=str).merge(
        pd.read_csv(ROOT / "research/coding/title_codes.csv", dtype={"code_id": str}), on="code_id")
    k800 = k800[(k800.period == "post") & (k800.topic != "non")]
    for h in [h for h, c in CHANNELS.items() if c[1] == "hi"]:
        a, b = D[D.channel == h], k800[k800.channel == h]
        if len(a) and len(b):
            lo, hi = wilson(int((b.gov.astype(int) == -1).sum()), len(b))
            v = (a.gov == -1).mean()
            L.append(f"  {CHANNELS[h][0]:15s} tracker {v:.0%} (n={len(a)}); 800-sample {(b.gov.astype(int) == -1).mean():.0%} "
                     f"[{lo:.0%}, {hi:.0%}] -> {'inside' if lo <= v <= hi else 'OUTSIDE'}")
    # Diagnostics added after H15c flagged a miss (not pre-registered; change log 16).
    L += ["", "Diagnostic (not pre-registered): 800-sample restricted to the same months (Jul-Dec 2026):"]
    same = k800[k800.approx_date.str[:7] >= "2026-07"]
    for h in [h for h, c in CHANNELS.items() if c[1] == "hi"]:
        a, b = D[D.channel == h], same[same.channel == h]
        if len(a) and len(b):
            lo, hi = wilson(int((b.gov.astype(int) == -1).sum()), len(b))
            L.append(f"  {CHANNELS[h][0]:15s} tracker {(a.gov == -1).mean():.0%} (n={len(a)}); 800-sample Jul-Dec "
                     f"{(b.gov.astype(int) == -1).mean():.0%} (n={len(b)}) [{lo:.0%}, {hi:.0%}]")
    both = k800.merge(key.merge(codes, on="code_id"), on="video_id", suffixes=("_o", "_t"))
    if len(both):
        o, t = both.gov_o.astype(int), both.gov_t.astype(int)
        po = (o == t).mean()
        pe = sum((o == v).mean() * (t == v).mean() for v in (-1, 0, 1))
        L += ["", f"Diagnostic: test-retest on {len(both)} videos coded in both samples (same coder, blind both times):",
              f"  gov agreement {po:.0%}, kappa {(po - pe) / (1 - pe):.2f}; -1 then 0: {int(((o == -1) & (t == 0)).sum())}, "
              f"0 then -1: {int(((o == 0) & (t == -1)).sum())}"]
    (out / "media_tracker_summary.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    dash = S[["label", "language", "month", "n", "gov_crit", "gov_crit_lo", "gov_crit_hi", "opp_crit", "slant_mean", "thin"]]
    dash = dash.rename(columns={"label": "channel"})
    dash.insert(0, "key", dash.channel + "|" + dash.month)
    dash.round(4).to_csv(ROOT / "dashboard/data/media_tracker.csv", index=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["inventory", "sample", "series"])
    ap.add_argument("handles", nargs="*")
    ap.add_argument("--months", default="2026-07:2026-12")
    ap.add_argument("--n", type=int, default=15)
    a = ap.parse_args()
    if a.cmd == "inventory":
        cmd_inventory(a.handles or list(CHANNELS))
    elif a.cmd == "sample":
        cmd_sample(month_range(a.months), a.n)
    else:
        cmd_series()
