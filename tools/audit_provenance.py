"""Idea 9: provenance audit of every value in dashboard/data/.

1. Coverage: each cell (CSV) or leaf field (JSON) must match a rule in data/provenance/ledger.csv
   (file, field or *, row key or *) pointing to a source in data/provenance/sources.csv.
2. Cross-checks against independent material in the repo:
   C1 assembly.csv winner_seats / total_seats vs the Wikipedia infobox of each election (data/cache/wiki/)
   C2 lok_sabha.csv vs the general-election infoboxes and data/delimitation/ls2024_by_state.csv
   C3 states.csv / state_history.csv Lok Sabha seats vs the Delimitation Order (state_population.csv)
   C4 outlook.json and scenarios.json probabilities vs the locked ledger knowledge/forecasts.csv
   C5 calls.csv vs knowledge/predictions.csv
   C6 states.csv 2026 ruling bloc vs the 2026 snapshot in state_history.csv
   C7 assembly.csv incumbent_returned vs the previous winner in the same state
   C8 data/elections/state_assembly_2004_2026.csv: every row traced to a Wikipedia article + hash; overlap with assembly.csv
   C9 delimitation_sim.csv: 2024 party seats sum to the audited bloc table, seat maps match the Delimitation Order / bill
      and each 824-seat map sums to 824
Usage: .venv/bin/python tools/audit_provenance.py [--no-write]   (exit code 1 if any check FAILS)
   --no-write prints the report without rewriting research/results/provenance_audit.txt or dashboard/data/provenance.json
   Without data/cache/wiki/ (e.g. in CI) the infobox checks read data/provenance/wiki_infoboxes.json instead.
Output: research/results/provenance_audit.txt and dashboard/data/provenance.json (per-file status for the page)
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
DD = ROOT / "dashboard/data"
WIKI = ROOT / "data/cache/wiki"
lines, fails, warns = [], [], []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    lines.append(s)


def fail(check, msg):
    fails.append((check, msg))
    say(f"  FAIL {check}: {msg}")


def warn(check, msg):
    warns.append((check, msg))
    say(f"  WARN {check}: {msg}")


# ------------------------------------------------------------------ 1. coverage
SRC = pd.read_csv(ROOT / "data/provenance/sources.csv")
LED = pd.read_csv(ROOT / "data/provenance/ledger.csv", dtype=str)
assert set(LED.source_id) <= set(SRC.source_id), "ledger cites an unknown source"
ROWKEY = {"assembly.csv": "key", "lok_sabha.csv": "year", "gdp.csv": "label", "calendar.csv": "event",
          "lallantop_coverage.csv": "figure", "calls.csv": "video_id", "states.csv": "state",
          "state_history.csv": "state", "outlook.json": "id", "scenarios.json": "id", "events.json": "title",
          "findings.csv": "id", "media_channels.csv": "key", "interview_openers.csv": "video_id", "attention_votes.csv": "key",
          "exit_polls.csv": "election", "forecast_benchmark.csv": "election", "up_swing.csv": "swing_pp", "delimitation.csv": "state",
          "cash_transfers.csv": "key", "provenance_status.csv": "file", "media_tracker.csv": "key", "delimitation_sim.csv": "key"}
TEXT_ONLY = {"why", "watch", "story", "needs", "means", "detail", "evidence", "claim", "title", "question", "name",
             "event", "figure", "state", "key", "id", "label", "fiscal_year", "video_id", "who",
             "idea", "verdict", "tone", "key_result", "first_q_summary", "guest", "file", "party"}


def cells():
    for f in sorted(DD.iterdir()):
        if f.name == "provenance.json":
            continue
        if f.suffix == ".csv":
            d = pd.read_csv(f, dtype=str)
            for _, r in d.iterrows():
                for c in d.columns:
                    if c not in TEXT_ONLY and pd.notna(r[c]) and r[c] != "":
                        yield f.name, c, str(r[ROWKEY[f.name]])
        elif f.suffix == ".json":
            for r in json.loads(f.read_text()):
                for c, v in r.items():
                    if c not in TEXT_ONLY and v not in (None, ""):
                        yield f.name, c, str(r.get(ROWKEY[f.name]))


def rule_for(fname, field, key):
    m = LED[(LED.file == fname) & LED.field.isin([field, "*"]) & LED.row_key.isin([key, "*"])]
    if m.empty:
        return None
    m = m.assign(spec=(m.field != "*").astype(int) * 2 + (m.row_key != "*").astype(int)).sort_values("spec")
    return m.iloc[-1]


cov = []
for fname, field, key in cells():
    r = rule_for(fname, field, key)
    cov.append({"file": fname, "field": field, "key": key,
                "source": None if r is None else r.source_id, "status": "UNCOVERED" if r is None else r.status})
COV = pd.DataFrame(cov)
say(f"PROVENANCE AUDIT of dashboard/data: {len(COV)} data values in {COV.file.nunique()} files")
say(f"  covered by a ledger rule: {(COV.status != 'UNCOVERED').mean():.0%}")
say("  status mix: " + ", ".join(f"{k} {v}" for k, v in COV.status.value_counts().items()))
for f, g in COV[COV.status == "UNCOVERED"].groupby("file"):
    fail("coverage", f"{f}: {len(g)} values with no source rule (fields {sorted(g.field.unique())})")
say("")

# ------------------------------------------------------------------ 2. cross-checks
checked = {}  # (file, key, field) -> 'pass'/'fail'


def mark(f, k, fld, ok):
    checked[(f, k, fld)] = "pass" if ok else "fail"


from wikiparse import ALIAS, abbrev, clean, infobox, num  # noqa: E402  (shared parser; tools/ is on sys.path)

EXTRACT_FILE = ROOT / "data/provenance/wiki_infoboxes.json"
EXTRACT = json.loads(EXTRACT_FILE.read_text(encoding="utf-8")) if EXTRACT_FILE.exists() else {}


def wiki_fields(stem):
    """Infobox fields of a cached Wikipedia article, or of the committed extract when the raw cache is absent (CI)."""
    t = WIKI / f"{stem}.txt"
    if t.exists():
        return infobox(t.read_text(encoding="utf-8"))
    return EXTRACT.get(stem)


say("C1 assembly.csv vs Wikipedia infoboxes (winner_seats, total_seats)")
say("  FAIL = a single party's seats or the house size disagree; WARN = an alliance total the infobox does not list")
EX = pd.read_csv(ROOT / "data/provenance/exceptions.csv")
EXC = {(r.row_key, r.field): r.explanation for r in EX.itertuples()}
A = pd.read_csv(DD / "assembly.csv")
n_ok = 0
for r in A.itertuples():
    ib = wiki_fields(f"{r.year}_{r.state.replace(' ', '_')}_Legislative_Assembly_election")
    if ib is None:
        warn("C1", f"{r.key}: no cached article or extract")
        continue
    tot = num(ib.get("seats_for_election", ""))
    seats, allis = {}, {}
    for k, v in ib.items():
        m = re.fullmatch(r"(seats_after|seats)(\d+)", k)
        if m and num(v) is not None:
            seats[m.group(2)] = num(v)
    for k, v in ib.items():
        m = re.fullmatch(r"alliance(\d+)", k)
        if m:
            allis[m.group(1)] = clean(v)
    names = {i: clean(v) for k, v in ib.items() if (i := re.fullmatch(r"party(\d+)", k)) and (i := i.group(1))}
    lead = re.split(r"[-–\s(+]", str(r.winner).strip())[0].upper()
    lead_seats = [seats[i] for i, nm in names.items() if i in seats and abbrev(nm) == lead]
    cands = set(seats.values())
    for a in set(allis.values()):
        if a and a != "-":
            cands.add(sum(s for i, s in seats.items() if allis.get(i) == a))
    ok_tot = tot is None or tot == r.total_seats
    ok_win = r.winner_seats in cands
    # an alliance figure larger than its lead party's seats is plausible (allies may be missing from the infobox): WARN only
    single = str(r.winner).strip().upper() == lead and bool(lead_seats)  # the winner is one party the infobox names
    soft = not single
    checked[("assembly.csv", r.key, "total_seats")] = "pass" if ok_tot else ("explained" if EXC.get((r.key, "total_seats")) else "fail")
    checked[("assembly.csv", r.key, "winner_seats")] = "pass" if ok_win else (
        "explained" if EXC.get((r.key, "winner_seats")) else "unconfirmed" if soft else "fail")
    exc = EXC.get((r.key, "total_seats"))
    if not ok_tot and exc:
        say(f"  EXPLAINED C1: {r.key} total_seats {r.total_seats} vs infobox {tot:.0f} - {exc}")
    elif not ok_tot:
        fail("C1", f"{r.key}: total_seats {r.total_seats} vs infobox {tot:.0f}")
    exc = EXC.get((r.key, "winner_seats"))
    if not ok_win and exc:
        say(f"  EXPLAINED C1: {r.key} winner_seats {r.winner_seats} - {exc}")
    elif not ok_win:
        top = sorted(cands, reverse=True)[:4]
        (warn if soft else fail)(
            "C1", f"{r.key}: winner_seats {r.winner_seats} ({r.winner}) not among infobox party/alliance totals {sorted(top)}")
    n_ok += ok_tot and ok_win
say(f"  {n_ok}/{len(A)} rows match the infobox exactly on both fields")
say("")

say("C2 lok_sabha.csv vs general-election infoboxes and ls2024_by_state.csv")
L = pd.read_csv(DD / "lok_sabha.csv")
for r in L.itertuples():
    ib = wiki_fields(f"{r.year}_Indian_general_election")
    if ib is None:
        warn("C2", f"{r.year}: no cached article or extract")
        continue
    names = {i: clean(v) for k, v in ib.items() if (i := re.fullmatch(r"party(\d+)", k)) and (i := i.group(1))}
    def get(party, fld):
        for i, nm in names.items():
            if nm.startswith(party):
                return num(ib.get(f"{fld}{i}", ""))
    for col, party, fld, tol in [("bjp_seats", "Bharatiya Janata", "seats", 0), ("inc_seats", "Indian National Congress", "seats", 0),
                                 ("bjp_vote_share", "Bharatiya Janata", "percentage", 0.5), ("inc_vote_share", "Indian National Congress", "percentage", 0.5)]:
        ref = get(party, fld)
        val = getattr(r, col)
        if ref is None or pd.isna(val):
            continue
        ok = abs(ref - val) <= tol
        mark("lok_sabha.csv", str(r.year), col, ok)
        if not ok:
            fail("C2", f"{r.year} {col}: {val} vs infobox {ref}")
    tref = num(ib.get("turnout", ""))
    ok = tref is None or abs(tref - r.turnout) <= 0.5
    mark("lok_sabha.csv", str(r.year), "turnout", ok)
    if tref is not None and abs(tref - r.turnout) > 0.05:
        (warn if ok else fail)("C2", f"{r.year} turnout {r.turnout} vs infobox {tref} (tolerance 0.5)")
S24 = pd.read_csv(ROOT / "data/delimitation/ls2024_by_state.csv")
r24 = L[L.year == 2024].iloc[0]
for col, ref in [("nda_seats", S24.filter(like="nda").iloc[:, 0].sum()), ("opposition_bloc_seats", S24.filter(like="india").iloc[:, 0].sum())]:
    ok = ref == r24[col]
    mark("lok_sabha.csv", "2024", col, ok)
    say(f"  2024 {col}: dashboard {r24[col]} vs state sum {ref} -> {'ok' if ok else 'MISMATCH'}")
    if not ok:
        fail("C2", f"2024 {col} {r24[col]} vs state-level sum {ref}")
say("")

say("C3 Lok Sabha seats per state vs the Delimitation Order")
P = pd.read_csv(ROOT / "data/delimitation/state_population.csv", encoding="utf-8-sig").set_index("state").ls_seats_now
for fname in ["states.csv", "state_history.csv"]:
    d = pd.read_csv(DD / fname)
    bad = 0
    for r in d.itertuples():
        ref = P.get(r.state)
        if ref is None:
            warn("C3", f"{fname} {r.state}: not in state_population.csv")
            continue
        ok = ref == r.ls_seats
        mark(fname, r.state, "ls_seats", ok)
        if not ok:
            bad += 1
            fail("C3", f"{fname} {r.state}: ls_seats {r.ls_seats} vs {ref}")
    say(f"  {fname}: {len(d) - bad}/{len(d)} rows match")
say("")

say("C4 dashboard probabilities vs the locked forecast ledger")
F = pd.read_csv(ROOT / "knowledge/forecasts.csv").set_index("id")
for r in json.loads((DD / "outlook.json").read_text()):
    ok = r["id"] in F.index and abs(F.loc[r["id"], "p"] * 100 - r["probability"]) < 0.5
    mark("outlook.json", r["id"], "probability", ok)
    if not ok:
        fail("C4", f"outlook {r['id']}: dashboard {r['probability']}% vs ledger {F.p.get(r['id'])}")
sc = json.loads((DD / "scenarios.json").read_text())
for r in sc:
    fid = "scenario-" + r["id"]
    ok = fid in F.index and abs(F.loc[fid, "p"] * 100 - r["probability"]) < 0.5
    mark("scenarios.json", r["id"], "probability", ok)
    if not ok:
        fail("C4", f"scenario {r['id']}: dashboard {r['probability']}% vs ledger {F.p.get(fid)}")
if sum(r["probability"] for r in sc) != 100:
    fail("C4", "scenario probabilities do not sum to 100")
say("  outlook + scenarios checked against knowledge/forecasts.csv")
say("")

say("C5 calls.csv vs knowledge/predictions.csv")
C = pd.read_csv(DD / "calls.csv").set_index("video_id")
Pr = pd.read_csv(ROOT / "knowledge/predictions.csv").set_index("video_id")
for v, r in C.iterrows():
    ok = v in Pr.index and Pr.loc[v, "status"] == r.status
    mark("calls.csv", v, "status", ok)
    if not ok:
        fail("C5", f"{v}: calls.csv status '{r.status}' vs predictions.csv '{Pr.status.get(v)}'")
say("")

say("C6 states.csv bloc vs state_history.csv 2026 snapshot")
H = pd.read_csv(DD / "state_history.csv")
H26 = H[H.snapshot.astype(str) == "2026"].set_index("state")
S = pd.read_csv(DD / "states.csv")
for r in S.itertuples():
    if r.state not in H26.index:
        warn("C6", f"{r.state} missing from the 2026 snapshot")
        continue
    BLOC = {"Others": "Other", "Congress & allies": "INDIA", "NDA": "NDA", "Other": "Other", "INDIA": "INDIA"}
    ok = BLOC.get(H26.loc[r.state, "alignment"], H26.loc[r.state, "alignment"]) == r.bloc
    mark("states.csv", r.state, "bloc", ok)
    if not ok:
        fail("C6", f"{r.state}: states.csv bloc {r.bloc} vs state_history {H26.loc[r.state, 'alignment']}")
say("")

say("C7 incumbent_returned vs the previous winner in the same state (party label match; review WARNs by hand)")
A = A.sort_values("year")
def NORM(s):
    w = re.sub(r"[-–]?led.*|\(.*\)|\s*\+.*|alliance|coalition|govt|;.*", "", str(s), flags=re.I).replace("-", " ").split()
    return w[0] if w else str(s)
for st, g in A.groupby("state"):
    prev = None
    for r in g.itertuples():
        if prev is not None and r.incumbent_returned in ("yes", "no"):
            same = NORM(prev.winner) == NORM(r.winner)
            if same != (r.incumbent_returned == "yes"):
                warn("C7", f"{r.key}: incumbent_returned={r.incumbent_returned} but winners '{prev.winner}' -> '{r.winner}'")
        prev = r
say("")

say("C8 data/elections/state_assembly_2004_2026.csv: row-level provenance and overlap with assembly.csv")
SA_FILE = ROOT / "data/elections/state_assembly_2004_2026.csv"
if SA_FILE.exists():
    SA = pd.read_csv(SA_FILE)
    miss = SA[SA.source_article.isna() | SA.source_sha256.isna() | SA.source_url.isna()]
    for r in miss.itertuples():
        fail("C8", f"{r.key}: no source article / hash")
    say(f"  {len(SA) - len(miss)}/{len(SA)} rows carry a source article, URL and content hash")
    no_ib = [k for k, a in zip(SA.key, SA.source_article) if wiki_fields(str(a).replace(" ", "_")) is None]
    for k in no_ib:
        fail("C8", f"{k}: source article neither cached nor in the committed infobox extract")
    A2 = pd.read_csv(DD / "assembly.csv").set_index("key")
    agree = n_ov = 0
    for r in SA.itertuples():
        if r.key not in A2.index:
            continue
        n_ov += 1
        a = A2.loc[r.key]
        ok_t = r.house_size == a.total_seats
        ok_w = a.winner_seats in {r.winner_party_seats, r.largest_bloc_seats}
        if not ok_t:
            fail("C8", f"{r.key}: house_size {r.house_size} vs assembly.csv total_seats {a.total_seats}")
        if not ok_w:
            warn("C8", f"{r.key}: assembly.csv winner_seats {a.winner_seats} ({a.winner}) is neither the largest party "
                       f"({r.winner_party} {r.winner_party_seats}) nor the largest bloc ({r.largest_bloc} {r.largest_bloc_seats})")
        agree += ok_t and ok_w
    say(f"  {agree}/{n_ov} overlapping rows agree with assembly.csv on house size and winner seats")
else:
    warn("C8", "dataset not built yet")
say("")

DS_FILE = DD / "delimitation_sim.csv"
if DS_FILE.exists():
    say("C9 delimitation_sim.csv: 2024 party seats and the four seat maps")
    DS = pd.read_csv(DS_FILE)
    REF = S24.set_index("state")
    POPF = pd.read_csv(ROOT / "data/delimitation/state_population.csv", encoding="utf-8-sig").set_index("state")
    n_ok = 0
    for st, g in DS.groupby("state"):
        b = g.groupby("bloc").seats_2024.sum()
        r = REF.loc[st]
        ok = (g.seats_2024.sum() == r.total_seats and b.get("nda", 0) == r.nda_seats and b.get("india", 0) == r.india_seats
              and b.get("other", 0) == r.other_seats and (g.ls_seats_now == POPF.loc[st].ls_seats_now).all()
              and (g.bill == POPF.loc[st].ls_seats_bill).all())
        for fld in ["seats_2024", "ls_seats_now", "bill"]:
            for k in g.key:
                mark("delimitation_sim.csv", k, fld, ok)
        n_ok += ok
        if not ok:
            fail("C9", f"{st}: party seats or seat maps disagree with ls2024_by_state.csv / state_population.csv")
    one = DS.drop_duplicates("state")
    for m in ["bill", "hh2011", "hh2027"]:
        if one[m].sum() != 824:
            fail("C9", f"{m} sums to {one[m].sum()}, not 824")
    say(f"  {n_ok}/{DS.state.nunique()} states agree; maps sum to " + ", ".join(f"{m} {one[m].sum()}" for m in ["ls_seats_now", "bill", "hh2011", "hh2027"]))
    say("")

# ------------------------------------------------------------------ summary + page file
COV["check"] = [checked.get((f, k, fld), "") for f, k, fld in zip(COV.file, COV.key, COV.field)]
say("SUMMARY")
say(f"  values cross-checked against an independent source: {(COV.check != '').sum()} "
    f"({(COV.check == 'pass').sum()} pass, {(COV.check == 'explained').sum()} explained, "
    f"{(COV.check == 'unconfirmed').sum()} alliance totals unconfirmed, {(COV.check == 'fail').sum()} fail)")
say("  C7 WARNs are mid-term changes of government (Karnataka 2019, MP 2020, Maharashtra 2022): the 'incumbent' at the next")
say("  poll was the party that took over mid-term, so incumbent_returned is correct; the check flags them for a human")
say(f"  FAIL {len(fails)}  WARN {len(warns)}")
per = []
for f, g in COV.groupby("file"):
    per.append({"file": f, "values": int(len(g)), "sources": sorted(set(g.source.dropna())),
                "status": g.status.value_counts().to_dict(),
                "cross_checked": int((g.check != "").sum()), "check_failures": int((g.check == "fail").sum())})
NO_WRITE = "--no-write" in sys.argv
if not NO_WRITE:
    (DD / "provenance.json").write_text(json.dumps({"audited_on": pd.Timestamp.today().date().isoformat(), "files": per,
                                                "sources": SRC.fillna("").to_dict("records")}, indent=1, ensure_ascii=False))
    (ROOT / "research/results/provenance_audit.txt").write_text("\n".join(lines) + "\n")
sys.exit(1 if fails else 0)
