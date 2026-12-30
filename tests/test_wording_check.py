"""Wording check: loaded language and party parity (no network)."""
import subprocess
import sys

from conftest import REPO

import wording_check as wc


def test_flags_loaded_terms_in_own_words():
    hits, _ = wc.check_text("The godi media ran it again. Rahul was called Pappu by the anchor. The BJP slams back.")
    assert {h[0].lower() for h in hits} == {"godi media", "pappu", "slams"}


def test_quoted_titles_and_code_are_data_not_voice():
    hits, _ = wc.check_text('A title read "पप्पू Pappu EXPOSED, godi media slams" and `regime` in code. Pappu Yadav won Purnia.')
    assert hits == []


def test_regime_only_in_political_sense():
    assert wc.check_text("Run the 2029 scenarios on each seat-allocation regime.")[0] == []
    assert wc.check_text("Under the Modi regime prices rose.")[0]


def test_html_visible_text_only():
    hits, _ = wc.check_text("<style>.slams{}</style><p>Neutral text about the BJP.</p><script>var debacle=1</script>", html=True)
    assert hits == []


def test_party_parity_fails_on_one_sided_evaluation():
    text = ". ".join(["The Congress failed again"] * 4 + ["The BJP won seats"] * 6 + ["The SP contested"] * 4) + "."
    _, bp = wc.check_text(text)
    fails = wc.parity(bp)
    assert [f[0] for f in fails] == ["INC/INDIA"]
    even = ". ".join(["The Congress failed in Haryana", "The BJP failed in Punjab"] * 4) + "."
    assert wc.parity(wc.check_text(even)[1]) == []


def test_repo_public_text_passes():
    r = subprocess.run([sys.executable, str(REPO / "tools/wording_check.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_site_builds_without_the_blind_coding_page(tmp_path):
    import build_site
    build_site.build(tmp_path / "site")
    names = {p.name for p in (tmp_path / "site").rglob("*")}
    assert {"index.html", "findings.html", "hypotheses.html", "delimitation.html", "ledger.csv"} <= names
    assert not any("second_coder" in n for n in names)
    idx = (tmp_path / "site/index.html").read_text(encoding="utf-8")
    assert idx.index("How results are produced") < idx.index("Where things are")   # methods first


def test_pages_workflow_is_manual_only():
    wf = (REPO / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    on = wf.split("\non:")[1].split("\npermissions:")[0]
    assert "workflow_dispatch" in on and "push" not in on and "schedule" not in on and "pull_request" not in on
