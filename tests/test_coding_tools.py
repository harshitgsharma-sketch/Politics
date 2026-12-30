"""Second-coder page and analysis, media stance tracker (fixtures; no network)."""
import json
import re

import pandas as pd

from conftest import REPO

import media_tracker as mt


def test_second_coder_page_is_blind_and_complete(sandbox):
    sandbox.copy("research/coding/build_second_coder.py", "research/coding/second_coder_sample.csv",
                 "research/coding/title_sample_key.csv", "research/coding/interview_openers.csv", "research/coding/codebook.md")
    sandbox.run("research/coding/build_second_coder.py")
    page = sandbox.read("research/coding/second_coder/index.html")
    titles = json.loads(re.search(r"const TITLES = (\[.*?\]);\n", page).group(1))
    openers = json.loads(re.search(r"const OPENERS = (\[.*?\]);\n", page).group(1))
    assert len(titles) == 80 and set(titles[0]) == {"code_id", "title"}
    assert len(openers) == 27 and set(openers[0]) == {"video_id", "guest", "year", "url"}
    # only id + title (+ guest and link for openers) are embedded: no channel, period or first-coder codes.
    # (A title may still name its channel in a hashtag; the first coder saw the same text.)
    shell = page.replace(re.search(r"const TITLES = (\[.*?\]);\n", page).group(1), "")
    for leak in ["TheLallantop", "ravishkumar", "RepublicBharat", "ndtvindia", "first_q_summary", '"period"', '"gov":']:
        assert leak not in shell
    assert "http" not in page.replace("https://www.youtube.com/watch", "")  # no other network resource


def test_second_coder_sample_is_frozen_and_stratified():
    s = pd.read_csv(REPO / "research/coding/second_coder_sample.csv", dtype=str)
    k = pd.read_csv(REPO / "research/coding/title_sample_key.csv", dtype=str)
    cells = s.merge(k, on="code_id").groupby(["channel", "period"]).size()
    assert len(s) == 80 and len(cells) == 10 and set(cells) == {8}


def test_second_coder_analysis_waits_then_reproduces_originals(sandbox, tmp_path):
    rel = ["analysis/second_coder.py", "research/coding/second_coder_sample.csv", "research/coding/title_sample_key.csv",
           "research/coding/title_codes.csv", "research/coding/interview_openers.csv"]
    sandbox.copy(*rel)
    r = sandbox.run("analysis/second_coder.py", "--reps", "50")
    assert "awaiting the second coder" in r.stdout
    # a second coder who agrees exactly: kappa 1 and the re-runs equal the published originals
    s = pd.read_csv(REPO / "research/coding/second_coder_sample.csv")[["code_id"]]
    t = s.merge(pd.read_csv(REPO / "research/coding/title_codes.csv"), on="code_id")
    sandbox.write("research/coding/second_coder_titles.csv", t.to_csv(index=False))
    o = pd.read_csv(REPO / "research/coding/interview_openers.csv").dropna(subset=["adversarial"])
    o = o[["video_id", "adversarial", "damaging_issue"]].assign(cant_code=0)
    sandbox.write("research/coding/second_coder_openers.csv", o.to_csv(index=False))
    out = sandbox.run("analysis/second_coder.py", "--reps", "50").stdout
    assert "gov    agreement 100%  kappa 1.00" in out
    assert out.count("H2a chi2= 251.9") == 3 and out.count("H4a 11/27 = 41%") == 3


def _elig(rows):
    E = pd.DataFrame(rows, columns=["video_id", "title", "publish_date"])
    E["month"] = E.publish_date.str[:7]
    return lambda h: E[E.video_id.str.startswith(h)]


def test_tracker_draw_is_fixed_size_seeded_and_flags_thin_cells():
    rows = [(f"A{i:02d}", f"t{i}", f"2026-07-{1 + i % 28:02d}") for i in range(30)] + \
           [(f"B{i:02d}", f"u{i}", "2026-07-03") for i in range(5)]
    elig = _elig(rows)
    a = mt.draw(["2026-07"], 15, channels=["A", "B"], elig=elig)
    b = mt.draw(["2026-07"], 15, channels=["A", "B"], elig=elig)
    assert a.equals(b)
    assert (a.channel == "A").sum() == 15 and (a.channel == "B").sum() == 5
    assert a[a.channel == "B"].flagged.eq(1).all() and a[a.channel == "A"].flagged.eq(0).all()


def test_tracker_series_shares_and_thin_flag():
    key = pd.DataFrame({"code_id": [f"M{i}" for i in range(12)], "channel": ["aajtak"] * 10 + ["NDTV"] * 2,
                        "month": ["2026-07"] * 12})
    codes = pd.DataFrame({"code_id": key.code_id, "gov": [-1, -1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0],
                          "opp": [0] * 12, "topic": ["acc"] * 9 + ["non"] + ["ele"] * 2})
    D, S = mt.series(key, codes)
    a = S.set_index("channel").loc["aajtak"]
    assert a.n == 9 and abs(a.gov_crit - 2 / 9) < 1e-9 and a.thin == 0
    assert S.set_index("channel").loc["NDTV"].thin == 1
