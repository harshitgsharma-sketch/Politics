"""Build the interactive delimitation simulator: dashboard/delimitation.html (static, data embedded, no network).

Usage: .venv/bin/python tools/build_delimitation_sim.py   (after tools/build_dashboard_data.py)
Data: dashboard/data/delimitation_sim.csv (ledger: data/provenance/ledger.csv). Method notes are on the page.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "dashboard/data/delimitation_sim.csv"
OUT = ROOT / "dashboard/delimitation.html"

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Delimitation simulator: four seat maps, 2024 and 2029</title>
<style>
:root { --ink:#1f1f22; --muted:#5d5d66; --line:#dcdce3; --bg:#fbfbfa; --panel:#fff; --nda:#d9772b; --india:#2f6db5; --other:#8b8b93; --res:#7a3fa0; }
* { box-sizing:border-box; }
body { margin:0; font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; color:var(--ink); background:var(--bg); }
main { max-width:1120px; margin:0 auto; padding:24px 20px 80px; display:flex; flex-direction:column; gap:22px; }
h1 { font:400 28px/1.2 Georgia,"Times New Roman",serif; margin:0; }
h2 { font:400 21px/1.25 Georgia,"Times New Roman",serif; margin:0 0 8px; }
p { margin:0; max-width:75ch; }
.muted, .note { color:var(--muted); font-size:13px; }
.card { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:16px; }
.controls { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px 22px; }
fieldset { border:0; margin:0; padding:0; display:flex; flex-direction:column; gap:4px; }
legend, .lab { font-weight:600; font-size:13px; margin-bottom:4px; }
label { font-size:14px; }
input[type=range] { width:100%; }
select { font:inherit; padding:4px 6px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; }
.tile .k { font-size:12px; color:var(--muted); }
.tile .v { font:400 30px/1.1 Georgia,serif; font-variant-numeric:tabular-nums; }
.bar { display:flex; height:22px; border-radius:4px; overflow:hidden; position:relative; background:#eee; }
.bar > span { display:block; height:100%; }
.maj { position:absolute; top:-4px; bottom:-4px; width:2px; background:var(--ink); }
table { width:100%; border-collapse:collapse; font-size:13px; }
th, td { padding:6px 8px; border-bottom:1px solid var(--line); text-align:left; }
th { color:var(--muted); font-weight:600; position:sticky; top:0; background:var(--panel); cursor:pointer; white-space:nowrap; }
td.n, th.n { text-align:right; font-variant-numeric:tabular-nums; }
.scroll { max-height:460px; overflow:auto; border:1px solid var(--line); border-radius:6px; }
.two { display:grid; grid-template-columns:repeat(auto-fit,minmax(320px,1fr)); gap:16px; }
.grid { display:flex; flex-wrap:wrap; gap:3px; margin:4px 0 10px; }
.grid i { width:14px; height:14px; border-radius:2px; background:#e3e3e8; display:block; }
.grid i.r { background:var(--res); }
.dot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:5px; vertical-align:-1px; }
:focus-visible { outline:2px solid var(--india); outline-offset:2px; }
details summary { cursor:pointer; font-weight:600; }
li { margin:3px 0; }
</style>
</head>
<body>
<main>
<header>
  <p class="muted">What if · research tool, not a forecast</p>
  <h1>Delimitation simulator</h1>
  <p>Four ways to share out Lok Sabha seats between states, and what the 2024 result, or a 2029 swing, looks like on each. Every map keeps each state's 2024 within-state seat shares, so the only thing that changes is how many seats a state has. Methods and limits are listed at the end.</p>
</header>

<section class="card controls" aria-label="Controls">
  <fieldset><legend>Seat map</legend>
    <label><input type="radio" name="map" value="ls_seats_now"> Current 543 (Delimitation Order 2008)</label>
    <label><input type="radio" name="map" value="bill" checked> Bill: every state ×1.5, rounded up (824)</label>
    <label><input type="radio" name="map" value="hh2011"> Census 2011 population (824, Huntington–Hill)</label>
    <label><input type="radio" name="map" value="hh2027"> 2027 projected population (824, Huntington–Hill)</label>
  </fieldset>
  <fieldset><legend>Result to replay</legend>
    <label><input type="radio" name="year" value="2024" checked> 2024 as it happened</label>
    <label><input type="radio" name="year" value="2029"> 2029: 2024 plus a seat swing</label>
    <div id="swingbox" hidden>
      <label class="lab" for="swing">Swing from NDA to INDIA: <output id="swingv">0</output> points of each state's seats</label>
      <input id="swing" type="range" min="-20" max="20" step="1" value="0" aria-describedby="swinghelp">
      <p id="swinghelp" class="note">Negative values move seats towards the NDA. "Other" parties keep their 2024 share.</p>
      <details><summary>Adjust by region</summary><div id="regions"></div></details>
    </div>
  </fieldset>
</section>

<section aria-live="polite">
  <div class="tiles" id="tiles"></div>
  <div style="margin-top:12px">
    <div class="bar" id="bar" role="img"></div>
    <p class="note" id="barnote"></p>
  </div>
</section>

<section class="two">
  <div class="card"><h2>By party</h2><div class="scroll" style="max-height:340px"><table id="parties"></table></div>
    <p class="note">Parties that win no seat in a state on a new map can lose out to rounding (largest remainder within each state).</p></div>
  <div class="card"><h2>Biggest movers vs today's 543</h2><table id="movers"></table></div>
</section>

<section class="card"><h2>By state</h2><div class="scroll"><table id="states"></table></div></section>

<section class="card">
  <h2>Women's reservation</h2>
  <p>The Constitution (106th Amendment) Act, 2023 reserves "as nearly as may be" one-third of directly elected Lok Sabha seats for women, SC and ST seats included. It starts only after the first delimitation that follows the Act (so after the census now under way) and lasts 15 years. Reserved seats rotate "after each subsequent exercise of delimitation", as Parliament decides by law. The panel applies one-third to each state, rounded to the nearest seat. That is an assumption: the Act doesn't say how the third is split between states.</p>
  <div class="tiles" id="wtiles" style="margin:12px 0"></div>
  <div class="controls">
    <fieldset><legend>Rotation in one state</legend>
      <select id="wstate" aria-label="State for the rotation view"></select></fieldset>
    <fieldset><legend>Rotation rule</legend>
      <label><input type="radio" name="rot" value="act" checked> The Act as written: rotate at the next delimitation</label>
      <label><input type="radio" name="rot" value="each"> Hypothetical: rotate every election</label></fieldset>
  </div>
  <div id="rotation"></div>
</section>

<section class="card">
  <h2>Methods and limits</h2>
  <ul class="note" style="max-width:none">
    <li><b>Seats per state.</b> Current: Delimitation Order 2008. Bill: Constitution (132nd Amendment) Bill 2026, every state and UT ×1.5 rounded up, shares frozen until 2051. Population maps: Huntington–Hill apportionment of 824 seats, at least one per state/UT. Census 2011 counts; 2027 is a geometric interpolation between the 2026 and 2031 projections of the Technical Group on Population Projections (NCP 2020, Table 21). PRS's own 2027 counterfactual gives UP 137, Bihar 75, TN 43 and Kerala 21; this page gives __PRS__.</li>
    <li><b>Replaying votes.</b> Each state's 2024 seats by party (ECI results via Wikipedia, checked against the audited bloc table) are scaled to the state's new seat count. Integers come from the largest remainder within each state. Boundaries, candidates and turnout don't change, so this measures the arithmetic of the map, not how a real redrawing would play out.</li>
    <li><b>2029.</b> The swing moves a share of each state's seats from one bloc to the other, and parties keep their 2024 proportions within their bloc. Where a bloc held no seat in 2024 and gains, the gain shows as "NDA (gain)" or "INDIA (gain)". The page has no polling input: it's a what-if, not a forecast. The repo's 2029 scenarios are in <code>dashboard/data/scenarios.json</code>.</li>
    <li><b>Majority.</b> 272 of 543; 413 of 824.</li>
    <li>Data: <code>dashboard/data/delimitation_sim.csv</code>, built by <code>tools/build_dashboard_data.py</code> from <code>data/delimitation/</code>; every column is listed in <code>data/provenance/ledger.csv</code>.</li>
  </ul>
</section>
</main>
<script>
const ROWS = __DATA__;
const MAPS = {ls_seats_now: ["Current 543", 543], bill: ["Bill ×1.5", 824], hh2011: ["Census 2011", 824], hh2027: ["2027 projection", 824]};
const BLOCS = ["nda", "india", "other"], BL = {nda: "NDA", india: "INDIA", other: "Other"};
const COL = {nda: "var(--nda)", india: "var(--india)", other: "var(--other)"};
const STATES = [...new Map(ROWS.map(r => [r.state, r])).values()].sort((a, b) => a.state.localeCompare(b.state));
const REGIONS = [...new Set(STATES.map(s => s.region))].sort();
const st = {map: "bill", year: "2024", swing: 0, reg: Object.fromEntries(REGIONS.map(r => [r, 0])), wstate: "Uttar Pradesh", rot: "act", sort: ["seats", -1]};
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));

function largestRemainder(shares, total) {
  const raw = shares.map(s => s * total), fl = raw.map(Math.floor);
  let left = total - fl.reduce((a, b) => a + b, 0);
  raw.map((v, i) => [v - fl[i], i]).sort((a, b) => b[0] - a[0] || a[1] - b[1]).slice(0, left).forEach(([, i]) => fl[i]++);
  return fl;
}

function stateResult(s) {
  const parties = ROWS.filter(r => r.state === s.state);
  const T = s.ls_seats_now, S = s[st.map];
  const share = {nda: 0, india: 0, other: 0};
  parties.forEach(p => share[p.bloc] += p.seats_2024 / T);
  let n = share.nda, i = share.india;
  if (st.year === "2029") {
    const x = (st.swing + st.reg[s.region]) / 100;
    if (x > 0) { const m = Math.min(x, n); n -= m; i += m; } else if (x < 0) { const m = Math.min(-x, i); i -= m; n += m; }
  }
  const tgt = {nda: n, india: i, other: share.other};
  const items = [];
  BLOCS.forEach(b => {
    const ps = parties.filter(p => p.bloc === b), tot = ps.reduce((a, p) => a + p.seats_2024, 0);
    if (tot > 0) ps.forEach(p => items.push({party: p.party, bloc: b, share: tgt[b] * p.seats_2024 / tot}));
    else if (tgt[b] > 1e-9) items.push({party: BL[b] + " (gain)", bloc: b, share: tgt[b]});
  });
  const seats = largestRemainder(items.map(x => x.share), S);
  items.forEach((x, k) => x.seats = seats[k]);
  const out = {state: s.state, region: s.region, seats: S, now: T, nda: 0, india: 0, other: 0, women: Math.round(S / 3), items};
  items.forEach(x => out[x.bloc] += x.seats);
  return out;
}

function draw() {
  const R = STATES.map(stateResult), H = MAPS[st.map][1], maj = Math.floor(H / 2) + 1;
  const tot = {nda: 0, india: 0, other: 0}; R.forEach(r => BLOCS.forEach(b => tot[b] += r[b]));
  $("tiles").innerHTML = BLOCS.map(b => `<div class="card tile"><div class="k"><span class="dot" style="background:${COL[b]}"></span>${BL[b]}</div>
    <div class="v">${tot[b]}</div><div class="k">${(100 * tot[b] / H).toFixed(1)}% of ${H}${b !== "other" ? (tot[b] >= maj ? " · majority" : ` · ${maj - tot[b]} short`) : ""}</div></div>`).join("") +
    `<div class="card tile"><div class="k">Majority</div><div class="v">${maj}</div><div class="k">${MAPS[st.map][0]}, ${st.year === "2024" ? "2024 replay" : "2029 what-if"}</div></div>`;
  $("bar").innerHTML = BLOCS.map(b => `<span style="width:${100 * tot[b] / H}%;background:${COL[b]}"></span>`).join("") + `<i class="maj" style="left:${100 * maj / H}%"></i>`;
  $("bar").setAttribute("aria-label", `NDA ${tot.nda}, INDIA ${tot.india}, other ${tot.other} of ${H}; majority ${maj}`);
  $("barnote").textContent = `Line = majority (${maj}). Actual 2024 on 543 seats: NDA 293, INDIA 234, other 16.`;
  // parties
  const P = {}; R.forEach(r => r.items.forEach(x => { P[x.party] = P[x.party] || {seats: 0, bloc: x.bloc}; P[x.party].seats += x.seats; }));
  const P24 = {}; ROWS.forEach(r => P24[r.party] = (P24[r.party] || 0) + r.seats_2024);
  $("parties").innerHTML = "<thead><tr><th>Party</th><th>Bloc</th><th class=n>Seats</th><th class=n>Share</th><th class=n>2024 (543)</th></tr></thead><tbody>" +
    Object.entries(P).filter(([, v]) => v.seats > 0).sort((a, b) => b[1].seats - a[1].seats).map(([k, v]) =>
      `<tr><td>${esc(k)}</td><td><span class="dot" style="background:${COL[v.bloc]}"></span>${BL[v.bloc]}</td><td class=n>${v.seats}</td><td class=n>${(100 * v.seats / H).toFixed(1)}%</td><td class=n>${P24[k] ?? "–"}</td></tr>`).join("") + "</tbody>";
  // movers: seat share change vs 543 in seats of this House
  const mv = R.map(r => ({state: r.state, d: r.seats - r.now * H / 543})).sort((a, b) => a.d - b.d);
  const pick = [...mv.slice(0, 5), ...mv.slice(-5).reverse()];
  $("movers").innerHTML = "<thead><tr><th>State</th><th class=n>Seats</th><th class=n>vs today's share</th></tr></thead><tbody>" +
    pick.map(m => `<tr><td>${esc(m.state)}</td><td class=n>${R.find(r => r.state === m.state).seats}</td><td class=n>${m.d >= 0 ? "+" : ""}${m.d.toFixed(1)}</td></tr>`).join("") +
    `</tbody><caption class="note" style="caption-side:bottom;text-align:left;padding-top:6px">Seats minus the state's current share of the House scaled to ${H}. On the bill map this is rounding only.</caption>`;
  // states
  const [sk, sd] = st.sort;
  R.sort((a, b) => (typeof a[sk] === "string" ? a[sk].localeCompare(b[sk]) : a[sk] - b[sk]) * sd);
  const cols = [["state", "State"], ["region", "Region"], ["now", "Now"], ["seats", "This map"], ["nda", "NDA"], ["india", "INDIA"], ["other", "Other"], ["women", "Women (⅓)"]];
  $("states").innerHTML = "<thead><tr>" + cols.map(([k, l]) => `<th class="${k === "state" || k === "region" ? "" : "n"}" data-k="${k}" tabindex="0" aria-sort="${sk === k ? (sd > 0 ? "ascending" : "descending") : "none"}">${l}</th>`).join("") + "</tr></thead><tbody>" +
    R.map(r => "<tr>" + cols.map(([k]) => `<td class="${k === "state" || k === "region" ? "" : "n"}">${esc(r[k])}</td>`).join("") + "</tr>").join("") + "</tbody>";
  $("states").querySelectorAll("th").forEach(th => { const go = () => { st.sort = [th.dataset.k, st.sort[0] === th.dataset.k ? -st.sort[1] : -1]; draw(); };
    th.onclick = go; th.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }; });
  // women
  const W = R.reduce((a, r) => a + r.women, 0);
  $("wtiles").innerHTML = `<div class="card tile"><div class="k">Seats reserved (sum of states)</div><div class="v">${W}</div><div class="k">${(100 * W / H).toFixed(1)}% of ${H}; one-third nationally is ${Math.round(H / 3)}</div></div>` +
    `<div class="card tile"><div class="k">States/UTs with no reserved seat</div><div class="v">${R.filter(r => r.women === 0).length}</div><div class="k">one-seat units round to zero</div></div>`;
  const ws = R.find(r => r.state === st.wstate), S = ws.seats, k = ws.women;
  const elections = ["1st election after delimitation", "2nd", "3rd"];
  $("rotation").innerHTML = `<p class="note" style="margin:8px 0">${esc(ws.state)}: ${S} seats, ${k} reserved. Each square is a constituency in a fixed order; purple = reserved for women. The every-election rule is a simple cycle for illustration; no law sets it.</p>` +
    elections.map((e, t) => {
      const off = st.rot === "act" ? 0 : t * k;
      const res = new Set(Array.from({length: k}, (_, j) => (off + j) % S));
      return `<div class="lab">${e}</div><div class="grid" role="img" aria-label="${k} of ${S} seats reserved">${Array.from({length: S}, (_, j) => `<i class="${res.has(j) ? "r" : ""}"></i>`).join("")}</div>`;
    }).join("") +
    `<p class="note">${st.rot === "act" ? `Under the Act, the same ${k} seats stay reserved until the next delimitation; with a 15-year life, ${S - k} seats may never be reserved at all.` : `Rotating every election, all ${S} seats are reserved once in three elections${S % 3 ? " (roughly, as " + S + " is not a multiple of 3)" : ""}.`}</p>`;
}

function init() {
  $("regions").innerHTML = REGIONS.map(r => `<label class="lab" for="reg_${r}">${esc(r)}: <output id="regv_${r}">0</output></label><input id="reg_${r}" data-r="${r}" type="range" min="-15" max="15" value="0">`).join("");
  $("wstate").innerHTML = STATES.map(s => `<option ${s.state === st.wstate ? "selected" : ""}>${esc(s.state)}</option>`).join("");
  document.addEventListener("input", e => {
    const t = e.target;
    if (t.name === "map") st.map = t.value;
    else if (t.name === "year") { st.year = t.value; $("swingbox").hidden = st.year !== "2029"; }
    else if (t.name === "rot") st.rot = t.value;
    else if (t.id === "swing") { st.swing = +t.value; $("swingv").textContent = t.value; }
    else if (t.dataset.r) { st.reg[t.dataset.r] = +t.value; $("regv_" + t.dataset.r).textContent = t.value; }
    else if (t.id === "wstate") st.wstate = t.value;
    draw();
  });
  document.addEventListener("change", e => { if (e.target.id === "wstate") { st.wstate = e.target.value; draw(); } });
  draw();
}
init();
</script>
</body>
</html>
"""


def main():
    D = pd.read_csv(SRC)
    cols = ["state", "region", "party", "bloc", "seats_2024", "ls_seats_now", "bill", "hh2011", "hh2027"]
    s = D.drop_duplicates("state").set_index("state").hh2027
    prs = f"UP {s['Uttar Pradesh']}, Bihar {s['Bihar']}, TN {s['Tamil Nadu']} and Kerala {s['Kerala']}"
    page = PAGE.replace("__DATA__", json.dumps(D[cols].to_dict("records"), ensure_ascii=False)).replace("__PRS__", prs)
    OUT.write_text(page, encoding="utf-8")
    print(f"{len(D)} rows -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
