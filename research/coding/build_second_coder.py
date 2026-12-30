"""Build the second-coder page (research/01_hypotheses.md section 14).

Usage: .venv/bin/python research/coding/build_second_coder.py
Draws (once) 80 titles, 8 per channel x period cell, seed 2028, into second_coder_sample.csv; later runs reuse the
frozen file. Writes research/coding/second_coder/index.html: a static page (no server, no network) with the codebook,
the 80 blind titles and the 27 codable interviews. The page saves codes in the browser and downloads them as
second_coder_titles.csv and second_coder_openers.csv, which the owner copies into research/coding/.
The first coder's codes, channels and periods are not in the page.
"""
import html
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "second_coder_sample.csv"
OUT = HERE / "second_coder" / "index.html"


def draw():
    key = pd.read_csv(HERE / "title_sample_key.csv", dtype=str)
    parts = [g.sort_values("code_id").sample(8, random_state=2028) for _, g in key.groupby(["channel", "period"])]
    S = pd.concat(parts).sample(frac=1, random_state=2028)
    return S[["code_id", "title"]].reset_index(drop=True)


def md(text):
    """Small markdown subset: headings, bullets, numbered lists, bold, code, rules, paragraphs."""
    out, lst = [], None

    def inline(s):
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return s

    for line in text.splitlines():
        m = re.match(r"^(#{1,3}) (.*)", line)
        b = re.match(r"^\s*- (.*)", line)
        n = re.match(r"^\d+\. (.*)", line)
        if lst and not ((b and lst == "ul") or (n and lst == "ol")):
            out.append(f"</{lst}>")
            lst = None
        if m:
            k = len(m.group(1)) + 1
            out.append(f"<h{k}>{inline(m.group(2))}</h{k}>")
        elif b or n:
            want = "ul" if b else "ol"
            if not lst:
                out.append(f"<{want}>")
                lst = want
            out.append(f"<li>{inline((b or n).group(1))}</li>")
        elif line.strip() == "---":
            out.append("<hr>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if lst:
        out.append(f"</{lst}>")
    return "\n".join(out)


def interviews():
    D = pd.read_csv(HERE / "interview_openers.csv", dtype=str)
    D = D[D.adversarial.notna()]
    rows = []
    for r in D.itertuples():
        t = int(float(r.welcome_t)) if isinstance(r.welcome_t, str) and r.welcome_t.strip() else 0
        rows.append({"video_id": r.video_id, "guest": r.guest, "year": r.year,
                     "url": f"https://www.youtube.com/watch?v={r.video_id}&t={max(t - 5, 0)}s"})
    return rows


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Second coder: titles and interview openers</title>
<style>
:root { --ink:#1d1d1f; --muted:#5b5b66; --line:#d9d9e0; --bg:#fafafa; --accent:#2a5bd7; }
* { box-sizing:border-box; }
body { margin:0; font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; color:var(--ink); background:var(--bg); }
header { position:sticky; top:0; background:#fff; border-bottom:1px solid var(--line); padding:12px 20px; z-index:2; }
header h1 { font-size:18px; margin:0 0 6px; }
nav button, .bar button { font:inherit; padding:6px 12px; border:1px solid var(--line); background:#fff; border-radius:6px; cursor:pointer; }
nav button[aria-selected=true] { border-color:var(--accent); color:var(--accent); font-weight:600; }
.bar { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-top:8px; color:var(--muted); }
main { max-width:900px; margin:0 auto; padding:16px 20px 80px; }
.item { background:#fff; border:1px solid var(--line); border-radius:8px; padding:12px 14px; margin:10px 0; }
.item.done { border-left:4px solid #3a9d5d; }
.title { font-size:16px; margin:0 0 8px; }
.id { color:var(--muted); font-size:12px; }
fieldset { border:0; padding:0; margin:4px 16px 4px 0; display:inline-flex; gap:6px; align-items:center; }
legend { float:left; font-weight:600; margin-right:6px; font-size:13px; }
label { font-size:13px; }
select, input[type=text] { font:inherit; font-size:13px; padding:3px 6px; }
.codebook { background:#fff; border:1px solid var(--line); border-radius:8px; padding:4px 18px; }
.note { color:var(--muted); font-size:13px; }
:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
</style>
</head>
<body>
<header>
  <h1>Second coder</h1>
  <nav role="tablist">
    <button role="tab" aria-selected="true" data-tab="titles">Titles (<span id="nt">0</span>/__NT__)</button>
    <button role="tab" aria-selected="false" data-tab="openers">Interview openers (<span id="no">0</span>/__NO__)</button>
    <button role="tab" aria-selected="false" data-tab="codebook">Codebook</button>
  </nav>
  <div class="bar">
    <button id="dl_t">Download titles CSV</button>
    <button id="dl_o">Download openers CSV</button>
    <span class="note">Codes save in this browser as you go. When done, put both files in <code>research/coding/</code>.</span>
  </div>
</header>
<main>
<section id="titles" role="tabpanel">
  <p class="note">Code what the <strong>title</strong> says, using the codebook (third tab). You see only an id and the title; the channel, date and the first coder's codes are hidden on purpose. Please don't look them up in the repo until you've finished.</p>
  <div id="tlist"></div>
</section>
<section id="openers" role="tabpanel" hidden>
  <p class="note">For each interview, open the link (it starts just before the welcome line). Skip the teaser montage, find the <strong>first substantive question after the intro</strong>, and code it by the interview-opener codebook. If the video is unavailable or you can't tell, tick "can't code".</p>
  <div id="olist"></div>
</section>
<section id="codebook" role="tabpanel" hidden><div class="codebook">__CODEBOOK__</div></section>
</main>
<script>
const TITLES = __TITLES__;
const OPENERS = __OPENERS__;
const KEY = "politics-second-coder-v1";
const S = JSON.parse(localStorage.getItem(KEY) || '{"t":{},"o":{}}');
const save = () => { localStorage.setItem(KEY, JSON.stringify(S)); count(); };
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const TOPICS = [["acc","accountability"],["sec","security"],["ele","elections"],["rel","religion/caste"],["pol","policy"],["oth","other political"],["non","not political"]];
function radios(name, cur, opts) {
  return opts.map(([v, l]) => `<label><input type="radio" name="${name}" value="${v}" ${String(cur) === String(v) ? "checked" : ""}> ${l}</label>`).join(" ");
}
function renderTitles() {
  document.getElementById("tlist").innerHTML = TITLES.map((t, i) => {
    const c = S.t[t.code_id] || {};
    return `<div class="item" id="t_${t.code_id}"><div class="id">${i + 1} · ${t.code_id}</div><p class="title">${esc(t.title)}</p>
      <fieldset><legend>gov</legend>${radios("gov_" + t.code_id, c.gov, [[-1, "−1"], [0, "0"], [1, "+1"]])}</fieldset>
      <fieldset><legend>opp</legend>${radios("opp_" + t.code_id, c.opp, [[-1, "−1"], [0, "0"], [1, "+1"]])}</fieldset>
      <fieldset><legend>topic</legend><select aria-label="topic for ${t.code_id}" name="topic_${t.code_id}"><option value="">choose</option>
        ${TOPICS.map(([v, l]) => `<option value="${v}" ${c.topic === v ? "selected" : ""}>${v}: ${l}</option>`).join("")}</select></fieldset></div>`;
  }).join("");
}
function renderOpeners() {
  document.getElementById("olist").innerHTML = OPENERS.map((o, i) => {
    const c = S.o[o.video_id] || {};
    return `<div class="item" id="o_${o.video_id}"><div class="id">${i + 1} · ${o.video_id} · ${esc(o.year)}</div>
      <p class="title">${esc(o.guest)} · <a href="${o.url}" target="_blank" rel="noopener noreferrer">open at the welcome</a></p>
      <fieldset><legend>adversarial</legend>${radios("adv_" + o.video_id, c.adversarial, [[1, "1"], [0, "0"]])}</fieldset>
      <fieldset><legend>damaging issue</legend>${radios("dmg_" + o.video_id, c.damaging_issue, [[1, "1"], [0, "0"]])}</fieldset>
      <label><input type="checkbox" name="cant_${o.video_id}" ${c.cant_code ? "checked" : ""}> can't code</label>
      <label>note <input type="text" name="note_${o.video_id}" value="${esc(c.note || "")}" size="30"></label></div>`;
  }).join("");
}
function count() {
  let nt = 0, no = 0;
  TITLES.forEach(t => { const c = S.t[t.code_id] || {}; const d = c.gov !== undefined && c.opp !== undefined && c.topic;
    if (d) nt++; const el = document.getElementById("t_" + t.code_id); if (el) el.classList.toggle("done", !!d); });
  OPENERS.forEach(o => { const c = S.o[o.video_id] || {}; const d = c.cant_code || (c.adversarial !== undefined && c.damaging_issue !== undefined);
    if (d) no++; const el = document.getElementById("o_" + o.video_id); if (el) el.classList.toggle("done", !!d); });
  document.getElementById("nt").textContent = nt; document.getElementById("no").textContent = no;
}
document.addEventListener("change", e => {
  const [f, id] = [e.target.name.split("_")[0], e.target.name.slice(e.target.name.indexOf("_") + 1)];
  if (["gov", "opp", "topic"].includes(f)) { S.t[id] = S.t[id] || {}; S.t[id][f] = e.target.value; }
  else { const k = {adv: "adversarial", dmg: "damaging_issue", cant: "cant_code", note: "note"}[f];
    S.o[id] = S.o[id] || {}; S.o[id][k] = e.target.type === "checkbox" ? e.target.checked : e.target.value; }
  save();
});
const today = () => new Date().toISOString().slice(0, 10);
const csvq = v => /[",\\n]/.test(String(v)) ? '"' + String(v).replace(/"/g, '""') + '"' : String(v);
function download(name, rows) {
  const blob = new Blob([rows.map(r => r.map(csvq).join(",")).join("\\n") + "\\n"], {type: "text/csv"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; a.click();
}
document.getElementById("dl_t").onclick = () => download("second_coder_titles.csv", [["code_id", "gov", "opp", "topic", "coder", "coded_on"],
  ...TITLES.filter(t => S.t[t.code_id]).map(t => { const c = S.t[t.code_id]; return [t.code_id, c.gov ?? "", c.opp ?? "", c.topic ?? "", "owner", today()]; })]);
document.getElementById("dl_o").onclick = () => download("second_coder_openers.csv", [["video_id", "adversarial", "damaging_issue", "cant_code", "note", "coder", "coded_on"],
  ...OPENERS.filter(o => S.o[o.video_id]).map(o => { const c = S.o[o.video_id];
    return [o.video_id, c.cant_code ? "" : (c.adversarial ?? ""), c.cant_code ? "" : (c.damaging_issue ?? ""), c.cant_code ? 1 : 0, c.note || "", "owner", today()]; })]);
document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  document.querySelectorAll("nav button").forEach(x => x.setAttribute("aria-selected", x === b));
  document.querySelectorAll("main section").forEach(s => s.hidden = s.id !== b.dataset.tab);
});
renderTitles(); renderOpeners(); count();
</script>
</body>
</html>
"""


def build():
    if not SAMPLE.exists():
        draw().to_csv(SAMPLE, index=False)
    T = pd.read_csv(SAMPLE, dtype=str)
    O = interviews()
    book = md((HERE / "codebook.md").read_text(encoding="utf-8"))
    page = (PAGE.replace("__TITLES__", json.dumps(T.to_dict("records"), ensure_ascii=False))
            .replace("__OPENERS__", json.dumps(O, ensure_ascii=False))
            .replace("__CODEBOOK__", book).replace("__NT__", str(len(T))).replace("__NO__", str(len(O))))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(f"{len(T)} titles, {len(O)} interviews -> {OUT.relative_to(HERE.parents[1])}")


if __name__ == "__main__":
    build()
