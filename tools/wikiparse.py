"""Small, dependency-free helpers for reading Wikipedia election wikitext (infoboxes and party names).

Shared by tools/audit_provenance.py, tools/build_assembly_dataset.py and the tests.
"""
import re

ALIAS = {"ALL INDIA TRINAMOOL CONGRESS": "TMC", "TRINAMOOL CONGRESS": "TMC", "ALL INDIA ANNA DRAVIDA MUNNETRA KAZHAGAM": "AIADMK",
         "DRAVIDA MUNNETRA KAZHAGAM": "DMK", "COMMUNIST PARTY OF INDIA (MARXIST)": "CPI(M)", "JHARKHAND MUKTI MORCHA": "JMM",
         "ZORAM PEOPLE'S MOVEMENT": "ZPM", "NATIONAL PEOPLE'S PARTY": "NPP", "BIJU JANATA DAL": "BJD", "SIKKIM KRANTIKARI MORCHA": "SKM",
         "TELUGU DESAM PARTY": "TDP", "JAMMU & KASHMIR NATIONAL CONFERENCE": "NC", "JAMMU AND KASHMIR NATIONAL CONFERENCE": "NC",
         "NATIONALIST DEMOCRATIC PROGRESSIVE PARTY": "NDPP", "TAMILAGA VETTRI KAZHAGAM": "TVK"}

# canonical short labels for the dataset (full name, as Wikipedia writes it, upper-cased -> label)
SHORT = {
    "BHARATIYA JANATA PARTY": "BJP", "INDIAN NATIONAL CONGRESS": "INC", "SAMAJWADI PARTY": "SP", "BAHUJAN SAMAJ PARTY": "BSP",
    "AAM AADMI PARTY": "AAP", "SHIROMANI AKALI DAL": "SAD", "RASHTRIYA JANATA DAL": "RJD", "JANATA DAL (UNITED)": "JD(U)",
    "JANATA DAL (SECULAR)": "JD(S)", "ALL INDIA TRINAMOOL CONGRESS": "TMC", "TRINAMOOL CONGRESS": "TMC",
    "COMMUNIST PARTY OF INDIA (MARXIST)": "CPI(M)", "COMMUNIST PARTY OF INDIA": "CPI", "DRAVIDA MUNNETRA KAZHAGAM": "DMK",
    "ALL INDIA ANNA DRAVIDA MUNNETRA KAZHAGAM": "AIADMK", "TELUGU DESAM PARTY": "TDP", "YSR CONGRESS PARTY": "YSRCP",
    "BHARAT RASHTRA SAMITHI": "BRS", "TELANGANA RASHTRA SAMITHI": "BRS", "BIJU JANATA DAL": "BJD", "SHIV SENA": "SHS",
    "SHIV SENA (UDDHAV BALASAHEB THACKERAY)": "SS(UBT)", "NATIONALIST CONGRESS PARTY": "NCP",
    "NATIONALIST CONGRESS PARTY (SHARADCHANDRA PAWAR)": "NCP(SP)", "JHARKHAND MUKTI MORCHA": "JMM",
    "INDIAN NATIONAL LOK DAL": "INLD", "JANNAYAK JANTA PARTY": "JJP", "JAMMU & KASHMIR NATIONAL CONFERENCE": "JKNC",
    "JAMMU AND KASHMIR NATIONAL CONFERENCE": "JKNC", "JAMMU AND KASHMIR PEOPLES DEMOCRATIC PARTY": "JKPDP",
    "JAMMU & KASHMIR PEOPLES DEMOCRATIC PARTY": "JKPDP", "ASOM GANA PARISHAD": "AGP", "ALL INDIA UNITED DEMOCRATIC FRONT": "AIUDF",
    "BODOLAND PEOPLES FRONT": "BPF", "MIZO NATIONAL FRONT": "MNF", "ZORAM PEOPLE'S MOVEMENT": "ZPM", "NATIONAL PEOPLE'S PARTY": "NPP",
    "NAGA PEOPLE'S FRONT": "NPF", "NATIONALIST DEMOCRATIC PROGRESSIVE PARTY": "NDPP", "SIKKIM DEMOCRATIC FRONT": "SDF",
    "SIKKIM KRANTIKARI MORCHA": "SKM", "UNITED DEMOCRATIC PARTY": "UDP", "MAHARASHTRAWADI GOMANTAK PARTY": "MGP",
    "GOA FORWARD PARTY": "GFP", "ALL INDIA N.R. CONGRESS": "AINRC", "ALL INDIA N. R. CONGRESS": "AINRC", "PATTALI MAKKAL KATCHI": "PMK",
    "DESIYA MURPOKKU DRAVIDA KAZHAGAM": "DMDK", "TAMILAGA VETTRI KAZHAGAM": "TVK", "LOK JANSHAKTI PARTY": "LJP",
    "LOK JANSHAKTI PARTY (RAM VILAS)": "LJP(RV)", "RASHTRIYA LOK DAL": "RLD", "UTTARAKHAND KRANTI DAL": "UKD",
    "INDIAN NATIONAL LOK DAL ": "INLD", "INDIGENOUS PEOPLE'S FRONT OF TRIPURA": "IPFT", "TIPRA MOTHA PARTY": "TMP",
    "MANIPUR PEOPLE'S PARTY": "MPP", "KUKI PEOPLE'S ALLIANCE": "KPA", "PEOPLE'S DEMOCRATIC ALLIANCE": "PDA",
    "RASHTRIYA LOK SAMTA PARTY": "RLSP", "HINDUSTANI AWAM MORCHA": "HAM", "VIKASSHEEL INSAAN PARTY": "VIP",
    "ALL JHARKHAND STUDENTS UNION": "AJSU", "JHARKHAND VIKAS MORCHA (PRAJATANTRIK)": "JVM(P)", "PRAJA RAJYAM PARTY": "PRP",
    "INDEPENDENT": "IND", "INDEPENDENT POLITICIAN": "IND", "MIZORAM PEOPLE'S CONFERENCE": "MPC", "HILL STATE PEOPLE'S DEMOCRATIC PARTY": "HSPDP",
    "ARUNACHAL CONGRESS": "AC", "PEOPLE'S PARTY OF ARUNACHAL": "PPA", "JANASENA PARTY": "JSP", "UNITED GOANS DEMOCRATIC PARTY": "UGDP",
    "SAVE GOA FRONT": "SGF", "HARYANA JANHIT CONGRESS (BL)": "HJC(BL)", "VOICE OF THE PEOPLE PARTY": "VPP",
    "KERALA CONGRESS (M)": "KC(M)", "INDIAN UNION MUSLIM LEAGUE": "IUML", "REVOLUTIONARY SOCIALIST PARTY": "RSP",
    "ALL INDIA FORWARD BLOC": "AIFB", "MARUMALARCHI DRAVIDA MUNNETRA KAZHAGAM": "MDMK", "JAMMU AND KASHMIR NATIONAL PANTHERS PARTY": "JKNPP",
    "LOK SATTA PARTY": "LSP", "TELANGANA JANA SAMITHI": "TJS", "ALL INDIA MAJLIS-E-ITTEHADUL MUSLIMEEN": "AIMIM",
    "DEMOCRATIC PROGRESSIVE AZAD PARTY": "DPAP", "NAGALAND PEOPLES FRONT": "NPF", "NAGALAND PEOPLE'S FRONT": "NPF",
    "NAGA PEOPLES FRONT": "NPF", "MANIPUR PEOPLES PARTY": "MPP", "JAMMU AND KASHMIR PEOPLES DEMOCRATIC PARTY ": "JKPDP",
    "JAMMU AND KASHMIR PEOPLE'S DEMOCRATIC PARTY": "JKPDP", "UNITED DEMOCRATIC PARTY (MEGHALAYA)": "UDP",
    "GOVERNMENT OF INDIA": "PR", "NONPARTISAN POLITICIAN": "PR", "PRESIDENT'S RULE": "PR", "NATIONALIST CONGRESS PARTY – SHARADCHANDRA PAWAR": "NCP(SP)",
    "SHIV SENA (UBT)": "SS(UBT)", "GOA VIKAS PARTY": "GVP", "APNA DAL (SONELAL)": "AD(S)", "APNA DAL (SONEYLAL)": "AD(S)",
    "SUHELDEV BHARATIYA SAMAJ PARTY": "SBSP", "NISHAD PARTY": "NISHAD", "JANSATTA DAL (LOKTANTRIK)": "JD(L)", "NAGALAND PEOPLE’S FRONT": "NPF", "JAMMU AND KASHMIR APNI PARTY": "JKAP",
}


def clean(s):
    s = re.sub(r"<ref.*?(</ref>|/>)", "", str(s), flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]|'''|''|\{\{[^}]*\}\}", r"\1", s)
    s = re.sub(r"<br\s*/?>|<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def link_target(s):
    """First [[target|...]] in s (the full party name when the cell shows an abbreviation), else clean(s)."""
    m = re.search(r"\[\[([^|\]]+)", str(s))
    return m.group(1).strip() if m else clean(s)


def num(s):
    s = re.sub(r"<ref.*?(</ref>|/>)", "", str(s), flags=re.S)
    s = re.sub(r"\{\{(?:increase|decrease|steady|nowrap)[^}]*\}\}", "", s, flags=re.I)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    m = re.search(r"(\d[\d,]*\.?\d*)", s.replace("'''", ""))
    return float(m.group(1).replace(",", "")) if m else None


def _infobox_span(text):
    """Body of the first {{Infobox election ...}} / {{Infobox legislative election ...}}, matched by brace depth."""
    m = re.search(r"\{\{\s*Infobox (?:election|legislative election)", text, re.I)
    if not m:
        return None
    i, depth = m.start(), 0
    while i < len(text):
        if text.startswith("{{", i):
            depth += 1
            i += 2
        elif text.startswith("}}", i):
            depth -= 1
            i += 2
            if depth == 0:
                return text[m.end():i - 2]
        else:
            i += 1
    return text[m.end():]


def infobox(text):
    """Top-level `| key = value` fields of the first election infobox (first occurrence of each key wins).

    Pipes inside nested templates ({{...}}), links ([[...]]) and refs are not field separators, so a nested
    template that spans lines cannot end the infobox early or leak its own parameters.
    """
    body = _infobox_span(text)
    if body is None:
        return {}
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body = re.sub(r"<ref[^>/]*/>", "", body)
    body = re.sub(r"<ref.*?</ref>", "", body, flags=re.S)
    parts, cur, dt, dl, i = [], [], 0, 0, 0
    while i < len(body):
        two = body[i:i + 2]
        if two == "{{":
            dt += 1; cur.append(two); i += 2; continue
        if two == "}}":
            dt -= 1; cur.append(two); i += 2; continue
        if two == "[[":
            dl += 1; cur.append(two); i += 2; continue
        if two == "]]":
            dl -= 1; cur.append(two); i += 2; continue
        if body[i] == "|" and dt == 0 and dl == 0:
            parts.append("".join(cur)); cur = []; i += 1; continue
        cur.append(body[i]); i += 1
    parts.append("".join(cur))
    fields = {}
    for part in parts[1:]:
        k, eq, v = part.partition("=")
        k = k.strip()
        if eq and re.fullmatch(r"[a-z_]*\d*[a-z_]*\d*", k) and k:
            fields.setdefault(k, re.sub(r"\s+", " ", v).strip())
    return fields


def lead_party(s):
    """The CM's own party from a before_party/after_party cell such as "SP (''In coalition with [[RJD]]...'')"."""
    s = str(s or "")
    s = re.split(r"\(\s*'*\s*in coalition|<br\s*/?>|\bwith\b", s, maxsplit=1, flags=re.I)[0]
    return short(s) if clean(s) else None


def abbrev(name):
    n = clean(name).upper()
    return ALIAS.get(n, "".join(w[0] for w in re.findall(r"[A-Z]+", n) if w not in ("OF", "AND")))


def short(name):
    """Canonical short party label, e.g. 'Bharatiya Janata Party' or '[[Bharatiya Janata Party|BJP]]' -> 'BJP'."""
    if name is None:
        return None
    full = link_target(name)
    full = re.sub(r"\s*\((?:India|political party|Indian political party|pre[–-]\d{4}|\d{4}[–-]\d{0,4}|\d{4}[–-]present)\)$", "", full, flags=re.I).strip()
    up = full.upper()
    if up in SHORT:
        return SHORT[up]
    disp = clean(name)
    if disp.upper() in SHORT:
        return SHORT[disp.upper()]
    if re.fullmatch(r"[A-Z][A-Za-z().\-]{1,10}", disp):  # already an abbreviation like BJP, INC, CPI(M)
        return {"SS": "SHS", "TRS": "BRS", "AITC": "TMC", "JKNC": "JKNC", "NC": "JKNC", "PDP": "JKPDP"}.get(disp, disp)
    if re.search(r"president'?s rule|governor'?s rule", full, re.I):
        return "PR"
    return full


DATE = re.compile(r"\{\{\s*(?:start and end dates|start date|end date|date range|dts)\s*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})"
                  r"(?:\s*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2}))?", re.I)
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                       "october", "november", "december"], 1)}
MONTHS.update({m[:3]: i for m, i in list(MONTHS.items())})
MONTHS["sept"] = 9


def poll_dates(s):
    """(first, last) polling day as ISO strings from an infobox election_date value, or (None, None)."""
    # named parameters such as df=yes may come before the date ({{Start date|df=yes|2010|10|21}})
    s2 = re.sub(r"\|\s*(?:df|mf)\s*=\s*\w*\s*(?=\|)", "", str(s), flags=re.I)
    dates = []
    for m in DATE.finditer(s2):
        dates.append(f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}")
        if m.group(4):
            dates.append(f"{int(m.group(4)):04d}-{int(m.group(5)):02d}-{int(m.group(6)):02d}")
    if dates:
        return min(dates), max(dates)
    txt = clean(s).lower()
    found = []
    for d, mon, y in re.findall(r"(\d{1,2})(?:st|nd|rd|th)?\s+(" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?\s*,?\s*(\d{4})", txt):
        found.append(f"{int(y):04d}-{MONTHS[mon]:02d}-{int(d):02d}")
    for mon, d, y in re.findall(r"(" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?\s+(\d{1,2}),?\s*(\d{4})", txt):
        found.append(f"{int(y):04d}-{MONTHS[mon]:02d}-{int(d):02d}")
    if found:
        return min(found), max(found)
    return None, None
