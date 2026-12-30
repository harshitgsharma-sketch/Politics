#!/usr/bin/env python3
"""Parse Wikipedia 'results by constituency' wikitext tables (UP assembly 2017/2022, LS-2024 assembly-segment leads).

Usage: python3 -I tools/parse_wiki_results.py <article.txt> <section heading substring> <out.csv>
Writes ac_no, ac_name, reserved, winner_party, winner_votes, winner_pct, runner_party, runner_votes, runner_pct, margin.
Party names are the full names inside {{party color|...}} / {{Party name with color|...}} templates, so they are
comparable across years. Rows are table rows that link an "... Assembly constituency" article.
"""
import csv, re, sys

src, heading, out = sys.argv[1:4]
text = open(src, encoding="utf-8").read()
start = text.index(heading)
end = text.find("\n==", start + len(heading))
end = len(text) if end < 0 else end  # tables can be split by stray "|}"; read to the next heading
table = text[start:end]

PARTY = re.compile(r"\{\{\s*(?:party color|Party name with color|party name with colour|party colour)\s*\|\s*([^}|]+?)\s*(?:\|[^}]*)?\}\}", re.I)
PLINK = re.compile(r"^[|!]\s*\[\[([^|\]]*(?:Party|Congress|(?:Lok|Janata|Apna|Jansatta) Dal|Morcha|Sena|League)[^|\]]*)(?:\|[^\]]*)?\]\]\s*$", re.I)
CANON = {"indian national congress": "Indian National Congress", "bharatiya janta party": "Bharatiya Janata Party",
         "bharatiya janata party": "Bharatiya Janata Party", "apna dal (soneylal)": "Apna Dal (Sonelal)",
         "independent politician": "Independent", "independent": "Independent"}


def canon(p):
    return CANON.get(p.strip().lower(), p.strip())
NUM = re.compile(r"^[|!]\s*(?:[^|]*\|\s*)?([\d,]+)\s*$")
PCT = re.compile(r"^[|!]\s*'*(\d{1,3}\.\d+)'*\s*$")
AC = re.compile(r"\[\[([^|\]]+?)(?: \([^)|\]]*?)? Assembly constituency\)?(?:\|([^\]]+))?\]\]\s*(\((SC|ST)\))?")
ACNO = re.compile(r"^[|!]\s*(\d{1,3})\s*$")

rows = []
for chunk in re.split(r"\n\|-", table):
    lines = [l.strip() for l in chunk.split("\n") if l.strip().startswith(("|", "!")) and l.strip() != "|}"]
    name_i = next((i for i, l in enumerate(lines) if AC.search(l)), None)
    if name_i is None:
        continue
    m = AC.search(lines[name_i])
    name = (m.group(2) or m.group(1)).strip()
    reserved = m.group(4) or ""
    acno = None
    for l in lines[:name_i][::-1]:
        mm = ACNO.match(l)
        if mm:
            acno = int(mm.group(1)); break
    after = lines[name_i + 1:]
    parties = []
    for l in after:
        for p in PARTY.findall(l):
            parties.append(p)
    # winner, runner-up are the first two party mentions that are not the margin cell's style
    margin_line = after[-1] if after else ""
    pm = [p for l in after[:-1] for p in PARTY.findall(l)]
    # collapse duplicates caused by colour cell + name cell pairs (2017/2022 format repeats nothing; safe-guard)
    seq = []
    for l in after[:-1]:
        ps = PARTY.findall(l)
        if ps and "background" not in l:
            seq.append(canon(ps[0]))
        elif PLINK.match(l):
            seq.append(canon(PLINK.match(l).group(1)))
        elif re.match(r"^[|!]\s*\[\[Independent( politician)?(\|[^\]]*)?\]\]\s*$", l, re.I):
            seq.append("Independent")
    seq = [x for i, x in enumerate(seq) if i == 0 or x != seq[i - 1]]  # 2022 format names each party twice (colour cell + link)
    if len(seq) < 2:
        # 2017/2022: party given as [[Full name|ABBR]] after a colour cell; the colour cell carries the full name
        seq = [canon(p) for p in pm]
    nums = [int(NUM.match(l).group(1).replace(",", "")) for l in after[:-1] if NUM.match(l) and int(NUM.match(l).group(1).replace(",", "")) >= 100]
    pcts = [float(PCT.match(l).group(1)) for l in after if PCT.match(l)]
    if len(pcts) == 3:
        pcts = pcts[1:]  # first is turnout
    mg = re.search(r"([\d,]+)\s*$", margin_line)
    margin = int(mg.group(1).replace(",", "")) if mg else None
    if len(seq) < 2 or len(nums) < 2:
        print("SKIP", acno, name, seq[:2], nums[:2], file=sys.stderr)
        continue
    rows.append({"ac_no": acno, "ac_name": name, "reserved": reserved, "winner_party": seq[0],
                 "winner_votes": nums[0], "winner_pct": pcts[0] if pcts else "", "runner_party": seq[1],
                 "runner_votes": nums[1], "runner_pct": pcts[1] if len(pcts) > 1 else "", "margin": margin})

with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows ->", out)
