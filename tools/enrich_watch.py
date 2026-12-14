#!/usr/bin/env python3
"""Add exact publish dates and page metadata to a channel inventory by fetching each watch page (plain HTTP).

Usage: python3 -I tools/enrich_watch.py <videos_inventory.csv> <out_meta.csv> [cache_dir] [--all]

By default only long-form rows (is_short == 0) are fetched. Resumable: ids already in out_meta.csv are skipped.
Writes video_id, publish_date, views, likes, length_s, category, keywords (| joined). The description goes to
cache_dir/<id>.txt (gitignored) because it is third-party text. One request every ~2.5 s with back-off on HTTP 429; reads only the first ~1.1 MB of each page.
"""
import csv, json, os, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
WORKERS = 1  # YouTube answers 429 above roughly one request every couple of seconds
PAUSE = 2.5
FIELDS = ["video_id", "publish_date", "views", "likes", "length_s", "category", "keywords"]


def fetch(vid):
    req = urllib.request.Request(f"https://www.youtube.com/watch?v={vid}", headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(1_150_000).decode("utf-8", "replace")  # every field we use sits in the first ~1.05 MB


def grab(pat, html, default=""):
    m = re.search(pat, html)
    return m.group(1) if m else default


def parse(vid, html):
    likes = grab(r'"likeCount":"(\d+)"', html) or grab(r'like this video along with ([\d,]+) other', html).replace(",", "")
    kw = grab(r'"keywords":(\[[^\]]*\])', html, "[]")
    try:
        kw = "|".join(json.loads(kw))
    except Exception:
        kw = ""
    desc = grab(r'"shortDescription":"((?:[^"\\]|\\.)*)"', html)
    try:
        desc = json.loads('"' + desc + '"')
    except Exception:
        pass
    return {"video_id": vid, "publish_date": grab(r'"publishDate":"([^"]+)"', html)[:10],
            "views": grab(r'"viewCount":"(\d+)"', html), "likes": likes,
            "length_s": grab(r'"lengthSeconds":"(\d+)"', html), "category": grab(r'"category":"([^"]+)"', html),
            "keywords": kw[:600]}, desc


def main():
    inv, out = sys.argv[1], sys.argv[2]
    cache = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else None
    all_rows = "--all" in sys.argv
    rows = list(csv.DictReader(open(inv, encoding="utf-8")))
    todo = [r["video_id"] for r in rows if all_rows or r.get("is_short", "0") == "0"]
    done = set()
    if os.path.exists(out):
        done = {r["video_id"] for r in csv.DictReader(open(out, encoding="utf-8"))}
    new = not os.path.exists(out)
    f = open(out, "a", encoding="utf-8", newline="")
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new:
        w.writeheader()
    if cache:
        os.makedirs(cache, exist_ok=True)
    lock = threading.Lock()
    count = [0]

    def work(vid):
        rec, desc = None, ""
        for attempt in range(3):
            try:
                rec, desc = parse(vid, fetch(vid))
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    print("429, backing off", flush=True)
                    time.sleep(180 * (attempt + 1))
                else:
                    time.sleep(5 * (attempt + 1))
            except Exception:  # noqa
                time.sleep(5 * (attempt + 1))
        with lock:
            if rec is None:
                print("FAIL", vid, flush=True)
                return
            w.writerow(rec); f.flush()
            if cache and desc:
                open(os.path.join(cache, vid + ".txt"), "w", encoding="utf-8").write(desc)
            count[0] += 1
            if count[0] % 100 == 0:
                print(count[0], "done", flush=True)
        time.sleep(PAUSE)

    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(work, [v for v in todo if v not in done]))
    n = count[0]
    print("finished", n, flush=True)


if __name__ == "__main__":
    main()
