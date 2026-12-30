"""Parsers, the assembly dataset and the provenance audit, on fixtures (no network)."""
import json

import pandas as pd
import pytest

from conftest import REPO
from wikiparse import infobox, lead_party, num, poll_dates, short

ARTICLE = """{{Short description|x}}
{{Infobox election
| election_name = 2099 Testland Legislative Assembly election
| election_date = {{start and end dates|2099|02|10|2099|03|07|df=yes}}
| seats_for_election = All [[List|60 seats]] in the [[Testland Legislative Assembly]]
| majority_seats = 31
| turnout = 61.03% ({{decrease}} 0.21 pp)<ref>{{cite web|url=https://example.org|title=t}}</ref>
<!-- A -->| party1 = Bharatiya Janata Party
| alliance1 = [[National Democratic Alliance (India)|NDA]]
| seats1 = '''33'''
| percentage1 = '''41.29%'''
| party2 = [[Samajwadi Party|SP]]
| alliance2 = [[-]]
| seats2 = 20
| percentage2 = 32.06%
| map_image = {{Switcher|[[File:x.svg|300px]]|caption
| nested = 1}}
| before_election = [[Some One]]
| before_party = Samajwadi Party (''In coalition with [[Rashtriya Janata Dal|RJD]]'')
| after_election = [[Other One]]
| after_party = [[Bharatiya Janata Party|BJP]]
}}
Body text {{cite web|url=https://eci.gov.in}}
"""


def test_infobox_fields_ignore_nested_template_pipes():
    ib = infobox(ARTICLE)
    assert ib["party1"] == "Bharatiya Janata Party"
    assert num(ib["seats1"]) == 33 and num(ib["percentage1"]) == 41.29
    assert num(ib["turnout"]) == 61.03
    assert "nested" not in ib  # a parameter of {{Switcher}}, not of the infobox
    assert num(ib["seats_for_election"]) == 60


def test_party_labels_and_cm_party():
    assert short("Bharatiya Janata Party") == "BJP"
    assert short("[[Samajwadi Party|SP]]") == "SP"
    assert short("Nationalist Congress Party (pre–2023)") == "NCP"
    assert short("[[Telangana Rashtra Samithi|TRS]]") == "BRS"
    # the CM's own party, not the first coalition partner linked in the same cell
    assert lead_party("Samajwadi Party (''In coalition with [[Rashtriya Janata Dal|RJD]]'')") == "SP"
    assert lead_party("") is None


def test_poll_dates():
    assert poll_dates("{{start and end dates|2099|02|10|2099|03|07|df=yes}}") == ("2099-02-10", "2099-03-07")
    assert poll_dates("4 February 2017") == ("2017-02-04", "2017-02-04")
    assert poll_dates("") == (None, None)


def test_build_assembly_dataset_on_a_fixture_article(sandbox):
    sandbox.copy("tools/build_assembly_dataset.py", "tools/wikiparse.py")
    sandbox.write("data/elections/election_list.csv", "key,year,state,article\n2099 Goa,2099,Goa,2099 Goa Legislative Assembly election\n")
    sandbox.write("data/cache/wiki/2099_Goa_Legislative_Assembly_election.txt", ARTICLE)
    sandbox.write("data/elections/assembly_overrides.csv", "key,field,value,reason,source\n2099 Goa,cm_after,Fixed Name,test,test\n")
    sandbox.run("tools/build_assembly_dataset.py")
    d = pd.read_csv(sandbox.root / "data/elections/state_assembly_2004_2026.csv").iloc[0]
    assert (d.winner_party, d.winner_party_seats, d.runner_party) == ("BJP", 33, "SP")
    assert (d.largest_bloc, d.largest_bloc_seats) == ("NDA", 33)
    assert (d.incumbent_party, d.govt_party_after, d.incumbent_party_returned) == ("SP", "BJP", "no")
    assert d.poll_start == "2099-02-10" and d.house_size == 40
    assert d.cm_after == "Fixed Name" and "cm_after: Other One -> Fixed Name" in d.override_note
    ex = json.loads(sandbox.read("data/provenance/wiki_infoboxes.json"))
    assert ex["2099_Goa_Legislative_Assembly_election"]["seats1"] == "'''33'''"


SEAT_TABLE = """==Results by constituency==
Source: {{cite web|url=https://results.eci.gov.in}}
{|class="wikitable sortable"
! # !! Name !! Turnout !! Candidate !! colspan=2 | Party !! Votes !! % !! Candidate !! colspan=2 | Party !! Votes !! % !! Margin
|-
!1
|[[Alpha Assembly constituency|Alpha (SC)]]
|70.10
|A. Person
|{{Party color cell|Bharatiya Janata Party}}
|scope="row" |[[Bharatiya Janata Party|BJP]]
|10,387
|45.04
|B. Person
|{{Party color cell|Indian National Congress}}
|[[Indian National Congress|INC]]
|9,672
|42.63
|style="background:{{party color|Bharatiya Janata Party}};color:white;"|715
|-
| 2 || [[Beta Assembly constituency|Beta]] || 81.00% || C. Person || {{party name with color|Indian National Congress}} || 7,066 || 41.44% || D. Person || {{party name with color|Independent politician}} || 6,000 || 35.00% || 1,066
|}
"""


def test_seat_table_parser_reads_both_layouts():
    import parse_wiki_seats as P
    rows = P.parse_rows(P.tables(SEAT_TABLE)[0])
    assert [r["ac_no"] for r in rows] == [1, 2]
    a, b = rows
    assert (a["ac_name"], a["reserved"], a["winner_party"], a["winner_votes"], a["winner_pct"]) == ("Alpha", "SC", "BJP", 10387, 45.04)
    assert (a["runner_party"], a["runner_votes"]) == ("INC", 9672)  # the margin cell's colour is not a party
    assert (b["winner_party"], b["runner_party"], b["winner_pct"]) == ("INC", "IND", 41.44)


UP_TABLE = """=== Results by constituency ===
{| class="wikitable sortable"
! # !! Name !! % !! Candidate !! colspan="2" | Party !! Votes !! % !! Candidate !! colspan="2" | Party !! Votes !! % !! Margin
|-
| rowspan="7" | [[Saharanpur district|Saharanpur]]
! 1
| [[Behat Assembly constituency|Behat]]
|75.58
|[[Some Winner]]
|bgcolor="{{party color|Samajwadi Party}}" |
|[[Samajwadi Party|SP]]
|1,34,513
|47.81
|[[Some Runner]]
|bgcolor="{{party color|Bharatiya Janata Party}}" |
|[[Bharatiya Janata Party|BJP]]
|96,633
|34.34
|style="background:{{party color|Samajwadi Party}} ; color:white;"|37,880
|}
"""


def test_parse_wiki_results_cli(sandbox):
    sandbox.copy("tools/parse_wiki_results.py")
    art = sandbox.write("a.txt", UP_TABLE)
    r = sandbox.run("tools/parse_wiki_results.py", str(art), "=== Results by constituency ===", str(sandbox.root / "o.csv"))
    out = pd.read_csv(sandbox.root / "o.csv").iloc[0]
    assert (out.ac_no, out.winner_party, out.winner_votes, out.winner_pct) == (1, "Samajwadi Party", 134513, 47.81)
    assert (out.runner_party, out.runner_votes, out.margin) == ("Bharatiya Janata Party", 96633, 37880)
    assert "rows" in r.stdout


AUDIT_TREE = ["tools/audit_provenance.py", "tools/wikiparse.py", "dashboard/data", "data/provenance", "data/delimitation",
              "data/elections", "knowledge"]


def test_audit_passes_from_committed_extract_without_raw_cache(sandbox):
    sandbox.copy(*AUDIT_TREE)  # no data/cache: the CI situation
    r = sandbox.run("tools/audit_provenance.py", "--no-write", check=False)
    assert r.returncode == 0, r.stdout[-3000:]
    assert "FAIL 0" in r.stdout
    assert "no cached article or extract" not in r.stdout
    assert not (sandbox.root / "research/results/provenance_audit.txt").exists()  # --no-write wrote nothing


def test_audit_fails_on_an_unsourced_value(sandbox):
    sandbox.copy(*AUDIT_TREE)
    p = sandbox.root / "dashboard/data/gdp.csv"
    d = pd.read_csv(p)
    d["mystery_column"] = 1
    d.to_csv(p, index=False)
    r = sandbox.run("tools/audit_provenance.py", "--no-write", check=False)
    assert r.returncode == 1 and "FAIL coverage: gdp.csv" in r.stdout


def test_audit_fails_on_a_wrong_seat_count(sandbox):
    sandbox.copy(*AUDIT_TREE)
    p = sandbox.root / "dashboard/data/assembly.csv"
    d = pd.read_csv(p)
    d.loc[d.key == "2017 Punjab", "winner_seats"] = 76  # infobox says INC 77
    d.to_csv(p, index=False)
    r = sandbox.run("tools/audit_provenance.py", "--no-write", check=False)
    assert r.returncode == 1 and "2017 Punjab: winner_seats 76" in r.stdout


@pytest.mark.parametrize("col", ["source_article", "source_url", "source_sha256"])
def test_every_assembly_row_is_traced(col):
    d = pd.read_csv(REPO / "data/elections/state_assembly_2004_2026.csv")
    assert len(d) == 138 and d.key.is_unique
    assert d[col].notna().all()


def test_assembly_dataset_agrees_with_curated_file_on_incumbency():
    d = pd.read_csv(REPO / "data/elections/state_assembly_2004_2026.csv").set_index("key")
    a = pd.read_csv(REPO / "dashboard/data/assembly.csv").set_index("key")
    j = a.join(d, rsuffix="_new")
    known = j[j.incumbent_returned.isin(["yes", "no"])]
    assert (known.incumbent_returned == known.incumbent_govt_returned).all()
    assert (j.total_seats == j.house_size).all()


def test_weekly_pulse_print_only_writes_nothing(sandbox):
    sandbox.copy(*AUDIT_TREE, "tools/weekly_pulse.py")
    sandbox.copy("data/youtube/TheLallantop/videos_inventory.csv")
    def files():  # bytecode caches are Python's, not the script's
        return {p for p in sandbox.root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    before = files()
    r = sandbox.run("tools/weekly_pulse.py", "--today", "2027-04-15", "--print-only")
    after = files()
    assert after == before
    assert "**Overdue:**" not in r.stdout or "uttar-pradesh-2027" not in r.stdout  # resolves by 2027-04-30
    assert "Due within 60 days: `uttar-pradesh-2027`" in r.stdout
    assert "exit code 0" in r.stdout
