#!/usr/bin/env python3
"""Inventory a big YouTube channel via its own search page (no API key, no yt-dlp).

Usage: python3 -I inventory.py <handle> <queries.txt> <out.csv> [raw_dir]

For each query line it fetches https://www.youtube.com/@<handle>/search?query=<q>, parses ytInitialData and
collects videoRenderer entries (id, title, age, views, length). Videos found by several queries keep all of them in
the `queries` column. Shorts are flagged (length under 2:00). Age is "N units ago"; approx_date converts it.
"""
import csv, datetime as dt, json, re, sys, time, urllib.parse, urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def initial_data(html):
    i = html.find("var ytInitialData = ")
    if i < 0:
        return None
    return json.JSONDecoder().raw_decode(html, i + len("var ytInitialData = "))[0]


def walk(o, out):
    if isinstance(o, dict):
        if "videoRenderer" in o:
            v = o["videoRenderer"]
            out.append({
                "id": v.get("videoId"),
                "title": "".join(r.get("text", "") for r in v.get("title", {}).get("runs", [])),
                "age": v.get("publishedTimeText", {}).get("simpleText", ""),
                "views": v.get("viewCountText", {}).get("simpleText", ""),
                "length": v.get("lengthText", {}).get("simpleText", ""),
            })
        for x in o.values():
            walk(x, out)
    elif isinstance(o, list):
        for x in o:
            walk(x, out)


def secs(length):
    p = [int(x) for x in length.split(":")] if length else []
    s = 0
    for x in p:
        s = s * 60 + x
    return s


def approx_date(age, today):
    m = re.match(r"(?:Streamed )?(\d+)\s*(second|minute|hour|day|week|month|year|mo|[smhdwy])", age.strip())
    if not m:
        return ""
    n, u = int(m.group(1)), m.group(2)
    days = {"second": 0, "s": 0, "minute": 0, "m": 0, "hour": 0, "h": 0, "day": 1, "d": 1, "week": 7, "w": 7,
            "month": 30.4, "mo": 30.4, "year": 365.25, "y": 365.25}[u] * n
    d = today - dt.timedelta(days=days)
    return d.strftime("%Y") if u in ("year", "y") else d.strftime("%Y-%m")  # "N years ago" is only year-precise


def views_int(v):
    d = re.sub(r"[^\d]", "", v)
    return int(d) if d else ""


def main():
    handle, qfile, out_csv = sys.argv[1:4]
    raw_dir = sys.argv[4] if len(sys.argv) > 4 else None
    queries = [q.strip() for q in open(qfile, encoding="utf-8") if q.strip() and not q.startswith("#")]
    today = dt.date.today()
    allv = {}
    for q in queries:
        url = f"https://www.youtube.com/@{handle}/search?query={urllib.parse.quote(q)}"
        try:
            html = fetch(url)
        except Exception as e:
            print("FAIL", q, e, file=sys.stderr)
            continue
        if raw_dir:
            slug = re.sub(r"[^\w]+", "_", q)
            open(f"{raw_dir}/search_{slug}.html", "w").write(html)
        out = []
        walk(initial_data(html) or {}, out)
        for v in out:
            if not v["id"]:
                continue
            if v["id"] in allv:
                if q not in allv[v["id"]]["queries"]:
                    allv[v["id"]]["queries"].append(q)
            else:
                v["queries"] = [q]
                allv[v["id"]] = v
        print(f"{q}: {len(out)} (total {len(allv)})", file=sys.stderr)
        time.sleep(0.4)
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "approx_date", "age", "views", "length", "length_s", "is_short", "title", "queries"])
        for v in sorted(allv.values(), key=lambda v: -(views_int(v["views"]) or 0)):
            s = secs(v["length"])
            w.writerow([v["id"], approx_date(v["age"], today), v["age"], views_int(v["views"]), v["length"], s,
                        int(0 < s < 120), v["title"], "; ".join(v["queries"])])
    print(len(allv), "videos ->", out_csv, file=sys.stderr)


if __name__ == "__main__":
    main()
