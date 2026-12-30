#!/usr/bin/env python3
"""Wording check for the repo's public text: loaded language, and unequal treatment of parties.

Usage: python3 tools/wording_check.py [files ...] [--report]
Default files: README.md, research/*.md, knowledge/**/*.md, data/**/README.md, tools/*.md and the visible text of
dashboard/*.html. Exit 1 if any check fails, so CI and the Pages workflow can gate on it.

What counts as the repo's own words: quoted spans ("...", “...”, '...' after a colon is not special), inline code,
fenced code and HTML tags/scripts are removed first. Titles and speech quoted from channels and politicians are data,
not the repo's voice, so they are not checked.

Checks
  W1 loaded terms: slurs, nicknames and campaign epithets ("Pappu", "Feku", "godi media", "anti-national", ...),
     and tabloid verbs/adjectives ("slams", "crushing", "debacle", ...). Any hit fails.
  W2 party parity: for each party or bloc, how many of its sentences carry an evaluative word (W1's soft list plus
     W2_EVAL). Fails if a party with >= 4 mentioned sentences has an evaluative rate more than 2.5x the rate of all
     other parties together, and at least 3 evaluative sentences.
  W3 naming parity: leaders are named by name, not by a nickname or honorific that the repo uses for one side only
     (e.g. "Modi ji", "Didi", "Shahzada", "Yuvraj").
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HARD = [r"\bpappu\b(?! yadav)", r"\bfeku\b", r"godi media", r"anti[- ]national", r"\bbhakts?\b", r"\blibtards?\b",
        r"\bsickular", r"\bpresstitutes?\b", r"urban naxals?", r"\bjihadis?\b", r"tukde[- ]tukde", r"\bandhbhakt",
        r"\bchamchas?\b", r"\bappeasement\b", r"\b(?:modi|bjp|congress|gandhi|yogi|mamata|kejriwal|government|ruling)\s+regime\b", r"\bpropaganda\b", r"\bfascis[mt]\b", r"\bdictators?\b",
        r"\btraitors?\b", r"\bmodi[- ]?ji\b", r"\bdidi\b", r"\bshahzada\b", r"\byuvraj\b", r"\bbehenji\b"]
SOFT = [r"\bslams?\b", r"\bslammed\b", r"\bblasts?\b(?! furnace)", r"\bdestroy(s|ed)?\b", r"\bshocking\b", r"\bcrushing\b",
        r"\bdrubbing\b", r"\brout(ed)?\b", r"\bdebacle\b", r"\bhumiliat\w*", r"\bthrashing\b", r"\bmasterstroke\b",
        r"\bdisastrous\b", r"\bjuggernaut\b", r"\btsunami\b", r"\bwave of\b", r"\bdecimat\w*"]
W2_EVAL = [r"\bfail(ed|ure|s)?\b", r"\bsuccess(ful)?\b", r"\bstrong(er|est)?\b", r"\bweak(er|est)?\b", r"\bcollaps\w*",
           r"\bsurg(e|ed|ing)\b", r"\btriumph\w*", r"\bdisaster\w*", r"\bimpressive\b", r"\bpoor(ly)?\b", r"\bbrilliant\b"]
PARTIES = {
    "BJP/NDA": r"\bbjp\b|\bnda\b|bharatiya janata|\bmodi\b|amit shah|\byogi\b|mahayuti",
    "INC/INDIA": r"\bcongress\b|\binc\b|\bindia bloc\b|\bindia alliance\b|\brahul gandhi\b|\bkharge\b|\bupa\b",
    "SP": r"\bsp\b|samajwadi|akhilesh",
    "AAP": r"\baap\b|aam aadmi|kejriwal|bhagwant mann",
    "TMC": r"\btmc\b|\baitc\b|trinamool|mamata",
    "DMK": r"\bdmk\b|stalin",
    "BSP": r"\bbsp\b|mayawati",
    "Left": r"\bcpi\(m\)|\bcpm\b|\bldf\b|\bleft front\b",
    "RJD": r"\brjd\b|tejashwi|lalu",
}


def default_files():
    pats = ["README.md", "research/**/*.md", "knowledge/**/*.md", "data/**/README.md", "tools/*.md", "dashboard/*.html"]
    out = []
    for p in pats:
        out += sorted(ROOT.glob(p))
    return [f for f in out if "cache" not in f.parts]


def own_words(text, html=False):
    if html:
        text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", text, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"&[a-z]+;|&#\d+;", " ", text)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)              # markdown links: keep the label
    text = re.sub(r"“[^”]*”|\"[^\"\n]*\"|‘[^’\n]*’", " ", text)        # quoted spans are data
    text = re.sub(r"(?<![\w])'[^'\n]{2,120}'(?![\w])", " ", text)       # single-quoted titles
    return text


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n\s*\n|\n[-*|] ?", text) if s.strip()]


def check_text(text, html=False):
    """Return (w1_hits, sentences_by_party) for one document."""
    t = own_words(text, html)
    hits = []
    for pat in HARD + SOFT:
        for m in re.finditer(pat, t, flags=re.I):
            a, b = max(0, m.start() - 50), min(len(t), m.end() + 50)
            hits.append((m.group(0), " ".join(t[a:b].split())))
    by_party = {}
    ev = re.compile("|".join(SOFT + W2_EVAL), re.I)
    for s in sentences(t):
        for party, pat in PARTIES.items():
            if re.search(pat, s, flags=re.I):
                d = by_party.setdefault(party, [0, 0])
                d[0] += 1
                d[1] += bool(ev.search(s))
    return hits, by_party


def parity(totals, min_n=4, ratio=2.5, min_eval=3):
    fails = []
    for p, (n, e) in totals.items():
        if n < min_n or e < min_eval:
            continue
        on = sum(v[0] for k, v in totals.items() if k != p)
        oe = sum(v[1] for k, v in totals.items() if k != p)
        rate, other = e / n, (oe / on if on else 0)
        if other == 0 or rate > ratio * other:
            fails.append((p, n, e, rate, other))
    return fails


def main(argv):
    files = [Path(a) for a in argv if not a.startswith("--")] or default_files()
    totals, n_fail = {}, 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        hits, bp = check_text(text, html=f.suffix == ".html")
        for w, ctx in hits:
            print(f"W1 {f.relative_to(ROOT) if f.is_absolute() and ROOT in f.parents else f}: '{w}' in: ...{ctx}...")
            n_fail += 1
        for p, (n, e) in bp.items():
            t = totals.setdefault(p, [0, 0])
            t[0] += n
            t[1] += e
    for p, n, e, rate, other in parity(totals):
        print(f"W2 party parity: {p} has an evaluative word in {e}/{n} sentences ({rate:.0%}) vs {other:.0%} for all other parties")
        n_fail += 1
    if "--report" in argv or n_fail:
        print("sentences mentioning each party (evaluative / total): " +
              ", ".join(f"{p} {e}/{n}" for p, (n, e) in sorted(totals.items(), key=lambda x: -x[1][0])))
    print(f"wording check: {len(files)} files, {n_fail} problem(s)")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
