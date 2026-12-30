"""2024 Lok Sabha seats by state and party, from the constituency table of the cached Wikipedia article (ECI results).

Usage: .venv/bin/python tools/parse_ls2024_parties.py
Reads data/cache/wiki/2024_Indian_general_election.txt (fetch with tools/fetch_wiki.py), counts the winner's party in
every row of "Results by constituency", maps parties to blocs, and checks every state's seat total and bloc totals
against data/delimitation/ls2024_by_state.csv (the audited bloc table). Writes data/delimitation/ls2024_party_by_state.csv.
"""
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/cache/wiki/2024_Indian_general_election.txt"
OUT = ROOT / "data/delimitation/ls2024_party_by_state.csv"

ABBR = {"AP": "Andhra Pradesh", "AR": "Arunachal Pradesh", "AS": "Assam", "BR": "Bihar", "CG": "Chhattisgarh",
        "GA": "Goa", "GJ": "Gujarat", "HR": "Haryana", "HP": "Himachal Pradesh", "JH": "Jharkhand", "KA": "Karnataka",
        "KL": "Kerala", "MP": "Madhya Pradesh", "MH": "Maharashtra", "MN": "Manipur", "ML": "Meghalaya", "MZ": "Mizoram",
        "NL": "Nagaland", "OD": "Odisha", "OR": "Odisha", "PB": "Punjab", "RJ": "Rajasthan", "SK": "Sikkim", "TN": "Tamil Nadu",
        "TG": "Telangana", "TS": "Telangana", "TR": "Tripura", "UP": "Uttar Pradesh", "UK": "Uttarakhand", "UT": "Uttarakhand",
        "WB": "West Bengal", "AN": "Andaman and Nicobar Islands", "CH": "Chandigarh",
        "DD": "Dadra and Nagar Haveli and Daman and Diu", "DN": "Dadra and Nagar Haveli and Daman and Diu", "DNHDD": "Dadra and Nagar Haveli and Daman and Diu",
        "DL": "Delhi", "JK": "Jammu and Kashmir", "LA": "Ladakh", "LD": "Lakshadweep", "PY": "Puducherry"}
NDA = {"BJP", "TDP", "JD(U)", "SHS", "LJP(RV)", "JD(S)", "RLD", "JSP", "AD(S)", "AGP", "UPPL", "NCP", "AJSU", "HAM(S)", "HAMS", "LJPRV", "SKM", "UPP(L)", "AJSUP"}
INDIA = {"INC", "SP", "AITC", "TMC", "DMK", "SS(UBT)", "SHS(UBT)", "NCP(SP)", "NCP–SP", "RJD", "CPI(M)", "IUML", "AAP", "JMM",
         "CPI(ML)L", "CPI(ML)", "CPI", "KC", "KC(M)", "VCK", "NC", "JKNC", "RSP", "MDMK", "KMDK", "RLP", "RLTP", "BAP", "JKN", "KEC(M)"}


def parse(text):
    i = text.index("== Results by constituency ==")
    j = text.index("\n|}", i)
    table = text[i:j]
    rows, state = [], None
    for chunk in table.split("\n|-"):
        m = re.search(r"!\s*rowspan=\"?\d+\"?\s*\|\s*([A-Z&]+)\s*\n", chunk + "\n")
        if m:
            state = ABBR[m.group(1)]
        parties = re.findall(r"\{\{party name with color\|([^}|]+)(?:\|shortname=([^}|]+))?", chunk)
        if parties and state:
            full, short = parties[0]
            rows.append({"state": state, "party": (short or full).strip(), "party_full": full.strip()})
    return pd.DataFrame(rows)


def bloc(p):
    return "nda" if p in NDA else "india" if p in INDIA else "other"


def main():
    text = SRC.read_text(encoding="utf-8")
    R = parse(text)
    R["bloc"] = R.party.map(bloc)
    T = R.groupby(["state", "party", "party_full", "bloc"]).size().rename("seats").reset_index()
    ref = pd.read_csv(ROOT / "data/delimitation/ls2024_by_state.csv").set_index("state")
    got = T.pivot_table(index="state", columns="bloc", values="seats", aggfunc="sum", fill_value=0)
    bad = []
    for s, r in ref.iterrows():
        g = got.loc[s] if s in got.index else pd.Series(dtype=int)
        tot = int(g.sum())
        trip = (int(g.get("nda", 0)), int(g.get("india", 0)), int(g.get("other", 0)))
        if tot != r.total_seats or trip != (r.nda_seats, r.india_seats, r.other_seats):
            bad.append(f"{s}: parsed {tot} {trip} vs table {r.total_seats} {(r.nda_seats, r.india_seats, r.other_seats)}")
    print(f"{len(R)} constituencies, {T.party.nunique()} parties, {len(got)} states/UTs")
    if bad:
        print("MISMATCH\n  " + "\n  ".join(bad))
        sys.exit(1)
    T["source"] = "S02"
    T["source_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    T.sort_values(["state", "seats"], ascending=[True, False]).to_csv(OUT, index=False)
    print("all state and bloc totals match data/delimitation/ls2024_by_state.csv ->", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
