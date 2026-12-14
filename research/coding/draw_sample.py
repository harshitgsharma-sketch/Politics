"""Draw the stratified blind title sample (80 political long-form titles per channel x period).

Usage: .venv/bin/python research/coding/draw_sample.py [--write]
Without --write it only checks that the committed key reproduces exactly.
Periods: pre = approx_date '2025' (year-precise rows); post = 2026-02..2026-12. January 2026 is dropped
as a buffer around Saurabh Dwivedi's exit on 2026-01-05.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
from title_lexicon import tag  # noqa: E402

CHANNELS = ["TheLallantop", "aajtak", "RepublicBharat", "ndtvindia", "ravishkumar.official"]


def draw():
    rows = []
    for h in CHANNELS:
        d = pd.read_csv(ROOT / f"data/youtube/{h}/videos_inventory.csv", dtype=str)
        d = d[d.is_short == "0"].copy()
        d["period"] = np.where(d.approx_date == "2025", "pre",
                               np.where(d.approx_date.str.match(r"2026-(0[2-9]|1[0-2])"), "post", None))
        d = d[d.period.notna()]
        d = d.join(pd.DataFrame([tag(t) for t in d.title], index=d.index))
        d = d[d.political & ~d.title.str.contains("#shorts", case=False)]
        d["channel"] = h
        for per, g in d.groupby("period"):
            s = g.sample(min(80, len(g)), random_state=2026)
            rows.append(s[["video_id", "channel", "period", "approx_date", "title"]])
            print(h, per, "pool", len(g), "->", len(s))
    S = pd.concat(rows).sample(frac=1, random_state=7).reset_index(drop=True)
    S["code_id"] = [f"T{i:04d}" for i in range(len(S))]
    return S


if __name__ == "__main__":
    S = draw()
    key = ROOT / "research/coding/title_sample_key.csv"
    if "--write" in sys.argv:
        S.to_csv(key, index=False)
        S[["code_id", "title"]].to_csv(ROOT / "research/coding/title_sample_blind.csv", index=False)
    else:
        old = pd.read_csv(key, dtype=str)
        same = old[["video_id", "code_id"]].equals(S[["video_id", "code_id"]].astype(str))
        print("key reproduces exactly:", same)
