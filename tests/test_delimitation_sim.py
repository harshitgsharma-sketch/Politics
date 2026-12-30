"""Delimitation simulator data and page (no network)."""
import json
import re

import pandas as pd

from conftest import REPO

import parse_ls2024_parties as lp


def test_sim_data_matches_audited_tables():
    D = pd.read_csv(REPO / "dashboard/data/delimitation_sim.csv")
    one = D.drop_duplicates("state")
    assert len(one) == 36 and D.key.is_unique
    assert one.ls_seats_now.sum() == 543 and all(one[m].sum() == 824 for m in ["bill", "hh2011", "hh2027"])
    assert (one.hh2027 >= 1).all() and (one.bill == -(-one.ls_seats_now * 3 // 2)).all()  # x1.5 rounded up
    p = D.groupby("party").seats_2024.sum()
    assert p["BJP"] == 240 and p["INC"] == 99 and D.groupby("bloc").seats_2024.sum().to_dict() == {"india": 234, "nda": 293, "other": 16}


def test_page_embeds_the_csv():
    page = (REPO / "dashboard/delimitation.html").read_text(encoding="utf-8")
    rows = json.loads(re.search(r"const ROWS = (\[.*?\]);\n", page).group(1))
    D = pd.read_csv(REPO / "dashboard/data/delimitation_sim.csv")
    assert len(rows) == len(D) and sum(r["seats_2024"] for r in rows) == 543
    assert "<script src" not in page and "fetch(" not in page


def test_constituency_parser_on_fixture():
    text = """== Results by constituency ==
{| class="wikitable"
|-
! rowspan="2" | GA
! 1
| [[North Goa]]
| [[A]]
| {{party name with color|Bharatiya Janata Party|shortname=BJP}}
| 1
| {{party name with color|Indian National Congress|shortname=INC}}
|-
! 2
| [[South Goa]]
| [[B]]
| {{party name with color|Indian National Congress|shortname=INC}}
| 1
| {{party name with color|Bharatiya Janata Party|shortname=BJP}}
|}
"""
    R = lp.parse(text)
    assert R.to_dict("list") == {"state": ["Goa", "Goa"], "party": ["BJP", "INC"],
                                 "party_full": ["Bharatiya Janata Party", "Indian National Congress"]}
    assert [lp.bloc(p) for p in R.party] == ["nda", "india"]
