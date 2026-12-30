#!/usr/bin/env python3
"""Fetch the economic-voting series (research/01_hypotheses.md section 16) and write derived tables to data/economy/.

Usage: .venv/bin/python tools/fetch_econ.py [rain] [gsdp] [cpi]      (default: all three)
  rain  ERA5 daily precipitation (Open-Meteo archive API), June-September totals 1971-2026 at fixed points per state;
        raw JSON cached in data/cache/econ/ (gitignored). Writes state_monsoon_rain.csv.
  gsdp  nominal GSDP at current prices, FY2011-12..2022-23 (PRS via Wikipedia, cached by tools/fetch_wiki.py).
        Writes gsdp_nominal.csv (levels and growth; growth is cross-checked against the article's own growth table).
  cpi   India CPI inflation, World Bank FP.CPI.TOTL.ZG. Writes india_cpi_inflation.csv.
One request every 2 s, generic User-Agent, no personal data in any request.
"""
import hashlib
import json
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
CACHE = ROOT / "data/cache/econ"
OUT = ROOT / "data/economy"
UA = {"User-Agent": "politics-research-script/0.1 (public-data research; python urllib)"}

# Two points per state. The first fifteen are CURIOSITY-LAB's (projects/connections STATE_POINTS); the rest were
# fixed here before any rain was fetched (capital + a second city; one point for small states).
POINTS = {
    "Uttar Pradesh": [(26.8, 80.9), (27.2, 78.0)], "Bihar": [(25.6, 85.1), (26.1, 86.6)], "West Bengal": [(22.6, 88.4), (24.8, 88.1)],
    "Maharashtra": [(19.1, 74.7), (21.1, 79.1)], "Madhya Pradesh": [(23.2, 79.9), (22.7, 75.9)],
    "Tamil Nadu": [(13.1, 80.3), (10.8, 78.7)], "Gujarat": [(23.0, 72.6), (21.2, 72.8)], "Karnataka": [(12.97, 77.6), (15.3, 75.1)],
    "Rajasthan": [(26.9, 75.8), (26.2, 73.0)], "Odisha": [(20.3, 85.8), (21.5, 84.0)], "Kerala": [(10.5, 76.2), (8.5, 76.9)],
    "Haryana": [(29.0, 76.1), (28.4, 77.0)], "Assam": [(26.2, 91.7), (26.7, 94.2)], "Punjab": [(30.9, 75.8), (31.6, 74.9)],
    "Andhra Pradesh (undivided)": [(17.4, 78.5), (15.9, 80.0)],
    "Andhra Pradesh": [(16.5, 80.6), (15.9, 80.0)], "Telangana": [(17.4, 78.5), (18.0, 79.6)],
    "Jharkhand": [(23.35, 85.33), (22.8, 86.2)], "Chhattisgarh": [(21.25, 81.63), (22.08, 82.15)],
    "Uttarakhand": [(30.32, 78.03), (29.21, 79.51)], "Himachal Pradesh": [(31.1, 77.17), (32.22, 76.32)],
    "Jammu and Kashmir": [(34.08, 74.8), (32.73, 74.86)], "Delhi": [(28.61, 77.21)], "Goa": [(15.49, 73.83)],
    "Puducherry": [(11.93, 79.83)], "Manipur": [(24.82, 93.94)], "Meghalaya": [(25.57, 91.88)], "Mizoram": [(23.73, 92.72)],
    "Nagaland": [(25.67, 94.11)], "Tripura": [(23.83, 91.28)], "Arunachal Pradesh": [(27.08, 93.61)], "Sikkim": [(27.33, 88.61)],
}


def get(url, name, timeout=300):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / name
    if f.exists():
        return f.read_text(encoding="utf-8")
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                text = r.read().decode("utf-8")
            f.write_text(text, encoding="utf-8")
            time.sleep(2)
            return text
        except Exception as e:  # noqa
            print("retry", name, e, flush=True)
            time.sleep(600 if "429" in str(e) else 30 * (attempt + 1))   # HTTP 429: wait out the quota window
    raise SystemExit(f"could not fetch {name}")


def rain():
    pts = [(s, p) for s, ps in POINTS.items() for p in ps]
    rows = []

    def url(chunk):
        lat = ",".join(str(p[0]) for _, p in chunk)
        lon = ",".join(str(p[1]) for _, p in chunk)
        return (f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date=1971-06-01"
                f"&end_date=2026-09-30&daily=precipitation_sum&timezone=Asia%2FKolkata")
    got = []
    for i in range(0, len(pts), 8):
        chunk = pts[i:i + 8]
        if (CACHE / f"era5_points_{i:02d}.json").exists():      # first fetch: eight points per request
            data = json.loads(get(url(chunk), f"era5_points_{i:02d}.json"))
            got += list(zip(chunk, data if isinstance(data, list) else [data]))
        else:                                                     # after HTTP 429: one point per request, slower
            for sp in chunk:
                d = json.loads(get(url([sp]), f"era5_pt_{sp[1][0]}_{sp[1][1]}.json"))
                got.append((sp, d))
                time.sleep(20)
    for (s, p), d in got:
        df = pd.DataFrame(d["daily"])
        df["time"] = pd.to_datetime(df.time)
        df = df[df.time.dt.month.between(6, 9)]
        for y, g in df.groupby(df.time.dt.year):
            rows.append({"state": s, "lat": p[0], "lon": p[1], "year": y, "jjas_mm": g.precipitation_sum.sum(min_count=100)})
    R = pd.DataFrame(rows)
    S = R.groupby(["state", "year"]).agg(jjas_mm=("jjas_mm", "mean"), points=("lat", "size")).reset_index()
    norm = S[S.year.between(1971, 2020)].groupby("state").jjas_mm.mean().rename("normal_mm")
    S = S.merge(norm, on="state")
    S["departure_pct"] = 100 * (S.jjas_mm / S.normal_mm - 1)
    S["source"] = "S16"
    S["accessed_on"] = date.today().isoformat()
    OUT.mkdir(parents=True, exist_ok=True)
    S.round(2).to_csv(OUT / "state_monsoon_rain.csv", index=False)
    print(f"rain: {S.state.nunique()} states x {S.year.nunique()} years -> data/economy/state_monsoon_rain.csv")


def gsdp():
    from wikiparse import clean
    src = ROOT / "data/cache/wiki/List_of_Indian_states_and_union_territories_by_GDP.txt"
    if not src.exists():
        raise SystemExit("fetch the article first: tools/fetch_wiki.py with 'List of Indian states and union territories by GDP'")
    text = src.read_text(encoding="utf-8")

    def table(caption):
        i = text.index(caption)
        j = text.index("\n|}", i)
        t = text[i:j]
        years = re.findall(r'! class="nowrap"\|(\d{4})–(\d{2})', t)
        out = {}
        for chunk in t.split("\n|-")[1:]:
            m = re.search(r"\{\{flagg\|[^|]*\|([^|}]+)", chunk)
            if not m:
                continue
            vals = [re.sub(r"\{\{(increase|decrease|steady)\}\}", "", v) for v in re.findall(r"^\| (.+)$", chunk, flags=re.M)[1:]]
            nums = []
            for v in vals:
                v = re.sub(r"\{\{val\|([\d.,-]+).*?\}\}", r"\1", v).replace(",", "")
                try:
                    nums.append(float(clean(v)))
                except ValueError:
                    nums.append(float("nan"))
            out[m.group(1).strip()] = dict(zip([f"{a}-{b}" for a, b in years], nums))
        return out
    lev = table("|+ GSDP at current prices")
    gro = table("|+Growth rate (%)")
    rows = []
    for st, ys in lev.items():
        fys = list(ys)
        for k, fy in enumerate(fys):
            g = 100 * (ys[fy] / ys[fys[k - 1]] - 1) if k else float("nan")
            rows.append({"state": st, "fy": fy, "fy_end_year": int(fy[:4]) + 1, "gsdp_bn_inr": ys[fy], "growth_pct": g,
                         "growth_pct_article": gro.get(st, {}).get(fy, float("nan"))})
    G = pd.DataFrame(rows)
    both = G.dropna(subset=["growth_pct", "growth_pct_article"])
    agree = ((both.growth_pct - both.growth_pct_article).abs() <= 0.6).mean()
    G["source"] = "S17"
    G["source_sha256"] = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    OUT.mkdir(parents=True, exist_ok=True)
    G.round(3).to_csv(OUT / "gsdp_nominal.csv", index=False)
    print(f"gsdp: {G.state.nunique()} states, FY {G.fy.min()}..{G.fy.max()}; growth from levels agrees with the "
          f"article's growth table (within 0.6 pts) in {agree:.0%} of {len(both)} state-years")


def cpi():
    url = "https://api.worldbank.org/v2/country/IND/indicator/FP.CPI.TOTL.ZG?format=json&per_page=100&date=1995:2026"
    d = json.loads(get(url, "worldbank_cpi_ind.json", timeout=60))
    rows = [{"year": int(r["date"]), "cpi_inflation_pct": r["value"]} for r in d[1] if r["value"] is not None]
    C = pd.DataFrame(rows).sort_values("year")
    C["source"] = "S18"
    C["accessed_on"] = date.today().isoformat()
    OUT.mkdir(parents=True, exist_ok=True)
    C.round(3).to_csv(OUT / "india_cpi_inflation.csv", index=False)
    print(f"cpi: {C.year.min()}..{C.year.max()} -> data/economy/india_cpi_inflation.csv")


if __name__ == "__main__":
    which = sys.argv[1:] or ["rain", "gsdp", "cpi"]
    for w in which:
        {"rain": rain, "gsdp": gsdp, "cpi": cpi}[w]()
