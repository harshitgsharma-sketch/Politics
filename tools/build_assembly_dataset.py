#!/usr/bin/env python3
"""Build the state-level assembly election dataset, 2004-2026, from cached Wikipedia infoboxes (which cite ECI).

Usage: python3 -I tools/build_assembly_dataset.py
Inputs:  data/elections/election_list.csv, data/cache/wiki/*.txt (fetch with tools/fetch_wiki.py first),
         data/elections/assembly_overrides.csv (hand corrections, each with a reason and a source)
Outputs: data/elections/state_assembly_2004_2026.csv   one row per election
         data/elections/state_assembly_parties.csv     one row per party listed in the infobox
         data/provenance/wiki_infoboxes.json            the parsed infobox fields (facts only) that the provenance
                                                        audit cross-checks in CI, where the raw cache is absent
See data/elections/README.md for the data dictionary.
"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikiparse import clean, infobox, lead_party, link_target, num, poll_dates, short  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/cache/wiki"
OUT = ROOT / "data/elections"
# elected seats in each assembly (Delimitation Order 2008 and the reorganisation acts); constant over 2004-2026 except
# Andhra Pradesh (294 until the 2014 split, then 175), Arunachal 60, J&K (87 until 2019, 90 from the 2022 delimitation)
HOUSE = {"Andhra Pradesh": 294, "Arunachal Pradesh": 60, "Assam": 126, "Bihar": 243, "Chhattisgarh": 90, "Delhi": 70, "Goa": 40,
         "Gujarat": 182, "Haryana": 90, "Himachal Pradesh": 68, "Jammu and Kashmir": 87, "Jharkhand": 81, "Karnataka": 224,
         "Kerala": 140, "Madhya Pradesh": 230, "Maharashtra": 288, "Manipur": 60, "Meghalaya": 60, "Mizoram": 40, "Nagaland": 60,
         "Odisha": 147, "Puducherry": 30, "Punjab": 117, "Rajasthan": 200, "Sikkim": 32, "Tamil Nadu": 234, "Telangana": 119,
         "Tripura": 60, "Uttar Pradesh": 403, "Uttarakhand": 70, "West Bengal": 294}


def house_size(state, year):
    if state == "Andhra Pradesh" and year >= 2014:
        return 175
    if state == "Jammu and Kashmir" and year >= 2022:
        return 90
    return HOUSE[state]


ALLIANCE = {"NATIONAL DEMOCRATIC ALLIANCE": "NDA", "UNITED PROGRESSIVE ALLIANCE": "UPA", "LEFT DEMOCRATIC FRONT": "LDF",
            "UNITED DEMOCRATIC FRONT": "UDF", "LEFT FRONT": "LF", "SECULAR PROGRESSIVE ALLIANCE": "SPA",
            "DEMOCRATIC PROGRESSIVE ALLIANCE": "DPA", "MAHAGATHBANDHAN": "MGB", "MAHAGATHBANDHAN (JHARKHAND)": "MGB",
            "MAHAYUTI": "Mahayuti", "MY": "Mahayuti", "MAHA VIKAS AGHADI": "MVA", "NORTH-EAST DEMOCRATIC ALLIANCE": "NEDA",
            "INDIAN NATIONAL DEVELOPMENTAL INCLUSIVE ALLIANCE": "INDIA", "INDIA": "INDIA", "AITC+": "TMC+"}


def norm_alliance(a):
    a = re.sub(r"\s*\((?:India|Kerala|Tamil Nadu|Jharkhand|Bihar|West Bengal)\)$", "", clean(a)).strip()
    if a in ("", "-", "–", "None", "none", "nan") or a.lower().startswith("post-poll"):  # pre-poll alliances only
        return ""
    return ALLIANCE.get(a.upper(), a)


KEEP = re.compile(r"^(party|alliance|leader|seats|seats_after|percentage|popular_vote|seats_before|seat_change)\d+$|"
                  r"^(seats_for_election|majority_seats|turnout|election_date|before_election|before_party|after_election|"
                  r"after_party|\d+blank|\d+data\d+)$")


def fname(title):
    return CACHE / (title.replace(" ", "_").replace("/", "_") + ".txt")


def fetch_log():
    p = CACHE / "_fetch_log.csv"
    log = {}
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8")):
            log[r["title"]] = r
    return log


def parse(text):
    ib = infobox(text)
    idx = sorted({int(m.group(1)) for k in ib if (m := re.fullmatch(r"party(\d+)", k))})
    alliance_row = next((k[:-5] for k, v in ib.items() if k.endswith("blank") and re.search(r"alliance\s+seats|seats\s+won\s+by\s+alliance", clean(v), re.I)), None)
    parties = []
    for i in idx:
        seats = num(ib.get(f"seats{i}", ""))
        if seats is None:
            seats = num(ib.get(f"seats_after{i}", ""))
        alliance = norm_alliance(ib.get(f"alliance{i}", ""))
        parties.append({
            "slot": i,
            "party_full": link_target(ib[f"party{i}"]),
            "party": short(ib[f"party{i}"]),
            "alliance": alliance,
            "leader": clean(ib.get(f"leader{i}", "")),
            "seats": seats,
            "vote_pct": num(ib.get(f"percentage{i}", "")),
            "votes": num(ib.get(f"popular_vote{i}", "")),
            "alliance_seats_infobox": num(ib.get(f"{alliance_row}data{i}", "")) if alliance_row else None,
        })
    return ib, parties


def main():
    elections = list(csv.DictReader((OUT / "election_list.csv").open(encoding="utf-8")))
    overrides = {}
    ov = OUT / "assembly_overrides.csv"
    if ov.exists():
        for r in csv.DictReader(ov.open(encoding="utf-8")):
            overrides.setdefault(r["key"], []).append(r)
    log = fetch_log()
    rows, prow, extract = [], [], {}
    for e in elections:
        p = fname(e["article"])
        if not p.exists():
            print("missing cache:", e["article"], file=sys.stderr)
            continue
        text = p.read_text(encoding="utf-8")
        ib, parties = parse(text)
        extract[p.stem] = {k: v for k, v in ib.items() if KEEP.match(k)}
        listed = [x for x in parties if x["seats"] is not None]
        by_seats = sorted(listed, key=lambda x: -x["seats"])
        w = by_seats[0] if by_seats else {}
        ru = by_seats[1] if len(by_seats) > 1 else {}
        # blocs: a party's alliance label if it has one, else the party itself; bloc seats from the infobox's own
        # "Alliance seats" row when it has one, else the sum over the parties the infobox lists (may undercount)
        blocs = {}
        for x in listed:
            blocs.setdefault(x["alliance"] or x["party"], []).append(x)
        def bloc_seats(name):
            g = blocs.get(name, [])
            inf = [x["alliance_seats_infobox"] for x in g if x["alliance_seats_infobox"] is not None]
            if inf:
                return max(inf), "infobox alliance row"
            return sum(x["seats"] for x in g), ("party" if len(g) == 1 and not g[0]["alliance"] else "sum of listed parties")
        win_bloc = max(blocs, key=lambda a: bloc_seats(a)[0]) if blocs else ""
        first, last = poll_dates(ib.get("election_date", ""))
        before, after = lead_party(ib.get("before_party")), lead_party(ib.get("after_party"))
        if before is None and re.search(r"president'?s rule|governor'?s rule", ib.get("before_election", ""), re.I):
            before = "PR"
        inc_ret = "" if not before or before == "PR" or not after else ("yes" if before == after else "no")
        lg = log.get(e["article"], {})
        row = {
            "key": e["key"], "year": int(e["year"]), "state": e["state"],
            "poll_start": first or "", "poll_end": last or "",
            "house_size": house_size(e["state"], int(e["year"])),
            "seats_polled_infobox": num(ib.get("seats_for_election", "")), "majority": num(ib.get("majority_seats", "")),
            "turnout_pct": num(ib.get("turnout", "")),
            "winner_party": w.get("party", ""), "winner_party_seats": w.get("seats"), "winner_party_vote_pct": w.get("vote_pct"),
            "winner_party_alliance": w.get("alliance", ""),
            "runner_party": ru.get("party", ""), "runner_party_seats": ru.get("seats"), "runner_party_vote_pct": ru.get("vote_pct"),
            "largest_bloc": win_bloc, "largest_bloc_seats": bloc_seats(win_bloc)[0] if win_bloc else None,
            "largest_bloc_seats_basis": bloc_seats(win_bloc)[1] if win_bloc else "",
            "cm_before": clean(ib.get("before_election", "")), "incumbent_party": before or "",
            "cm_after": clean(ib.get("after_election", "")), "govt_party_after": after or "",
            "incumbent_party_returned": inc_ret,
            "incumbent_govt_returned": inc_ret,
            "parties_listed": len(parties),
            "source": "Wikipedia infobox (results cited to ECI)", "source_article": e["article"],
            "source_url": "https://en.wikipedia.org/wiki/" + e["article"].replace(" ", "_"),
            "source_sha256": lg.get("sha256") or hashlib.sha256(text.encode()).hexdigest(),
            "accessed_on": lg.get("fetched_on", "2026-12-14"), "override_note": "",  # no log row = the 14 Dec 2026 cache
        }
        for o in overrides.get(e["key"], []):
            old = row.get(o["field"])
            row[o["field"]] = o["value"]
            row["override_note"] = (row["override_note"] + "; " if row["override_note"] else "") + \
                f"{o['field']}: {old!s} -> {o['value']} ({o['reason']}; {o['source']})"
        if not row["override_note"] or "incumbent_party_returned" not in row["override_note"]:
            ip, ga = row["incumbent_party"], row["govt_party_after"]
            row["incumbent_party_returned"] = "" if not ip or ip == "PR" or not ga else ("yes" if ip == ga else "no")
        if "incumbent_govt_returned:" not in row["override_note"]:
            row["incumbent_govt_returned"] = row["incumbent_party_returned"]
        rows.append(row)
        for x in parties:
            prow.append({"key": e["key"], "year": int(e["year"]), "state": e["state"], **{k: x[k] for k in
                         ["slot", "party", "party_full", "alliance", "leader", "seats", "vote_pct", "votes", "alliance_seats_infobox"]},
                         "source_article": e["article"]})

    for extra in ["2014 Indian general election", "2019 Indian general election", "2024 Indian general election"]:
        p = fname(extra)  # the audit's Lok Sabha cross-check (C2) reads these too
        if p.exists():
            extract[p.stem] = {k: v for k, v in infobox(p.read_text(encoding="utf-8")).items() if KEEP.match(k)}

    def fmt(v):
        if isinstance(v, float) and v.is_integer():
            return int(v)
        return "" if v is None else v

    for name, data in [("state_assembly_2004_2026.csv", rows), ("state_assembly_parties.csv", prow)]:
        with (OUT / name).open("w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=list(data[0]))
            wr.writeheader()
            wr.writerows({k: fmt(v) for k, v in r.items()} for r in data)
    (ROOT / "data/provenance").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/provenance/wiki_infoboxes.json").write_text(json.dumps(extract, indent=0, ensure_ascii=False, sort_keys=True) + "\n",
                                                              encoding="utf-8")
    print(f"{len(rows)} elections, {len(prow)} party rows")


if __name__ == "__main__":
    main()
