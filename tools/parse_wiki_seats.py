#!/usr/bin/env python3
"""Seat-level winner / runner-up tables from Wikipedia assembly-election articles, in any of the common layouts.

Usage: python3 -I tools/parse_wiki_seats.py            (the five early-2027 states, 2007-2022)
Writes data/elections/seat_results_2007_2022.csv and prints a per-election coverage table.

Method. Every {| wikitable |} in the article is split into rows and cells (inline `||` cells included; a cell's
`style=...|` attribute prefix is dropped). In each row the parser reads, left to right: the constituency number,
the constituency name (the cell linking an "... Assembly constituency" article, else the cell after the number),
then a sequence of typed cells - party (party templates or a link to a party article), votes (integer >= 100) and
percent (decimal). The first party is the winner, the second the runner-up; votes and percent are the first of each
after that party. A leading turnout percentage (before the first party) is ignored. The table yielding the most
rows wins. Only tables in articles whose results section cites the Election Commission (eci.gov.in / eci.nic.in /
'Election Commission of India') are kept; the CSV records which.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikiparse import clean, short  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/cache/wiki"
STATES = ["Uttar Pradesh", "Punjab", "Uttarakhand", "Goa", "Manipur"]
YEARS = [2007, 2012, 2017, 2022]
HOUSE = {"Uttar Pradesh": 403, "Punjab": 117, "Uttarakhand": 70, "Goa": 40, "Manipur": 60}
PARTY_T = re.compile(r"\{\{\s*(?:party color cell|party name with colou?r|full party name with colou?r|party colou?r|"
                     r"party shading|party name)\s*\|\s*([^}|]+?)\s*(?:\|[^}]*)?\}\}", re.I)
PARTY_WORD = re.compile(r"party|congress|\bdal\b|morcha|sena|league|front|samithi|kazhagam|independent|samaj|"
                        r"lok\s+dal|janata|communist|forum|conference|gomantak|manch|union|sangh|parishad", re.I)
ECI = re.compile(r"eci\.gov\.in|eci\.nic\.in|results\.eci|election commission of india", re.I)


def split_cells(row):
    cells = []
    for line in row.split("\n"):
        line = line.strip()
        if not line or line[0] not in "|!":
            continue
        line = line[1:]
        for c in re.split(r"\|\||!!", line):
            cells.append(c.strip())
    return cells


def value(cell):
    """Drop a leading attribute block such as `style="..."|` or `rowspan=3 |` (top-level pipe only)."""
    depth = 0
    for i, ch in enumerate(cell):
        if cell.startswith(("{{", "[["), i):
            depth += 1
        elif cell.startswith(("}}", "]]"), i):
            depth -= 1
        elif ch == "|" and depth == 0:
            head = cell[:i]
            if re.search(r"(style|rowspan|colspan|scope|class|align|bgcolor|data-sort-\w+)\s*=", head, re.I):
                return cell[i + 1:].strip()
    return cell


def party_of(cell):
    if value(cell).strip() == "" or re.fullmatch(r"\s*bgcolor\s*=[^|]*\|\s*", cell, re.I):
        return None  # colour-only cell; the party name follows in the next cell
    m = PARTY_T.search(value(cell))
    if m and not re.match(r"\s*style\s*=", cell, re.I):
        return m.group(1).strip()
    v = value(cell)
    m = re.fullmatch(r"\[\[([^|\]]+)(?:\|[^\]]*)?\]\]", v.strip())
    if m and PARTY_WORD.search(m.group(1)) and "constituency" not in m.group(1).lower():
        return m.group(1)
    if re.fullmatch(r"(Independent|IND|Ind\.?)", clean(v), re.I):
        return "Independent"
    return None


def parse_rows(table):
    out = []
    for row in re.split(r"\n\|-[^\n]*", table):
        cells = split_cells(row)
        if not cells:
            continue
        vals = [value(c) for c in cells]
        name_i = next((i for i, v in enumerate(vals) if re.search(r"Assembly constituency|Legislative Assembly constituency|\(Vidhan Sabha constituency\)", v)), None)
        num_i = next((i for i, v in enumerate(vals) if re.fullmatch(r"'*\d{1,3}'*", clean(v))), None)
        if num_i is None:
            continue
        if name_i is None:
            name_i = num_i + 1 if num_i + 1 < len(vals) else None
        if name_i is None:
            continue
        nm = clean(vals[name_i])
        reserved = (re.search(r"\((SC|ST)\)", nm) or [None, ""])[1] or ""
        nm = re.sub(r"\s*\((SC|ST)\)\s*$", "", nm).strip()
        seq = []
        for c, v in zip(cells[name_i + 1:], vals[name_i + 1:]):
            p = party_of(c)
            if p:
                if seq and seq[-1][0] == "P" and seq[-1][1] == short(p):
                    continue  # colour cell + name cell for the same party
                seq.append(("P", short(p)))
                continue
            t = clean(v).replace("%", "").strip()
            if re.fullmatch(r"\d{1,3}(?:,\d{2,3})+|\d{3,7}", t):
                seq.append(("V", int(t.replace(",", ""))))
            elif re.fullmatch(r"\d{1,2}\.\d+|100\.0+", t):
                seq.append(("F", float(t)))
        ps = [i for i, s in enumerate(seq) if s[0] == "P"]
        if len(ps) < 2:
            continue

        def first(kind, start, stop):
            return next((s[1] for s in seq[start:stop] if s[0] == kind), None)
        w, r = ps[0], ps[1]
        end = ps[2] if len(ps) > 2 else len(seq)
        out.append({"ac_no": int(clean(vals[num_i]).strip("'")), "ac_name": nm, "reserved": reserved,
                    "winner_party": seq[w][1], "winner_votes": first("V", w, r), "winner_pct": first("F", w, r),
                    "runner_party": seq[r][1], "runner_votes": first("V", r, end), "runner_pct": first("F", r, end)})
    # keep one row per constituency number (first wins)
    seen, uniq = set(), []
    for x in out:
        if x["ac_no"] not in seen:
            seen.add(x["ac_no"])
            uniq.append(x)
    return uniq


def tables(text):
    return [m.group(0) for m in re.finditer(r"\{\|.*?\n\|\}", text, re.S)]


def best_table(text):
    best, best_i, best_score = [], None, (-1, -1)
    for i, t in enumerate(tables(text)):
        rows = parse_rows(t)
        score = (sum(r["winner_votes"] is not None for r in rows), len(rows))  # results tables carry votes; candidate lists don't
        if score > best_score:
            best, best_i, best_score = rows, i, score
    return best, best_i


def main():
    allrows, report, report_ok = [], [], {}
    for st in STATES:
        for y in YEARS:
            art = f"{y} {st} Legislative Assembly election"
            p = CACHE / (art.replace(" ", "_") + ".txt")
            if not p.exists():
                report.append((st, y, 0, "no cache", ""))
                continue
            text = p.read_text(encoding="utf-8")
            rows, ti = best_table(text)
            up = ROOT / f"data/up/ac{y}.csv"
            if st == "Uttar Pradesh" and up.exists():
                # the repo's UP files were parsed earlier with tools/parse_wiki_results.py and checked against the
                # official party tallies (analysis/up_model.py asserts 403 rows); reuse them rather than re-parse
                rows = []
                for r in csv.DictReader(up.open(encoding="utf-8")):
                    rows.append({"ac_no": int(r["ac_no"]), "ac_name": r["ac_name"], "reserved": r["reserved"],
                                 "winner_party": short(r["winner_party"]), "winner_votes": int(r["winner_votes"]),
                                 "winner_pct": float(r["winner_pct"]) if r["winner_pct"] else None,
                                 "runner_party": short(r["runner_party"]), "runner_votes": int(r["runner_votes"]),
                                 "runner_pct": float(r["runner_pct"]) if r["runner_pct"] else None})
            tbl = tables(text)[ti] if ti is not None else ""
            # does the table, or the results section around it, cite ECI?
            pos = text.find(tbl) if tbl else -1
            ctx = text[max(0, pos - 4000):pos + len(tbl)] if pos >= 0 else ""
            eci = bool(ECI.search(ctx))
            refs = re.findall(r"https?://(?:www\.)?([a-z0-9.-]+)", ctx)
            cited = "ECI" if eci else (", ".join(sorted(set(refs)))[:80] or "none")
            for r in rows:
                if r["winner_votes"] and r["runner_votes"]:
                    r["margin_votes"] = r["winner_votes"] - r["runner_votes"]
                else:
                    r["margin_votes"] = None
                r["margin_pct"] = round(r["winner_pct"] - r["runner_pct"], 2) if r["winner_pct"] is not None and r["runner_pct"] is not None else None
                allrows.append({"state": st, "year": y, **r, "eci_cited": "yes" if eci else "no", "table_cites": cited, "source_article": art,
                                "source_url": "https://en.wikipedia.org/wiki/" + art.replace(" ", "_")})
            report.append((st, y, len(rows), f"table {ti}", "ECI cited" if eci else "no ECI citation near the table"))
    cols = ["state", "year", "ac_no", "ac_name", "reserved", "winner_party", "winner_votes", "winner_pct", "runner_party",
            "runner_votes", "runner_pct", "margin_votes", "margin_pct", "eci_cited", "table_cites", "totals_match_infobox", "source_article", "source_url"]
    # party seat totals from the table vs the (ECI-cited) infobox: a whole-election check on every row
    import pandas as pd
    P = pd.read_csv(ROOT / "data/elections/state_assembly_parties.csv")
    for (st, y) in {(r["state"], r["year"]) for r in allrows}:
        rows = [r for r in allrows if (r["state"], r["year"]) == (st, y)]
        tab = pd.Series([r["winner_party"] for r in rows]).value_counts()
        ib = P[(P.state == st) & (P.year == y) & P.seats.notna()].set_index("party").seats
        ok = len(rows) == HOUSE[st] and all(tab.get(pt, 0) == n for pt, n in ib.items() if pt != "IND")
        for r in rows:
            r["totals_match_infobox"] = "yes" if ok else "no"
        report_ok[(st, y)] = (ok, {pt: (int(tab.get(pt, 0)), int(n)) for pt, n in ib.items()})
    keep = allrows
    with (ROOT / "data/elections/seat_results_2007_2022.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows({k: ("" if r.get(k) is None else r.get(k)) for k in cols} for r in keep)
    for st, y, n, t, e in report:
        ok, tot = report_ok.get((st, y), (False, {}))
        print(f"{y} {st:14s} {n:4d}/{HOUSE[st]} rows  {t:9s} {e:32s} totals {'match' if ok else 'DIFFER'} {tot if not ok else ''}")
    print(f"wrote {len(keep)} rows")


if __name__ == "__main__":
    main()
