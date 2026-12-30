#!/usr/bin/env python3
"""Cache the raw wikitext of Wikipedia articles (index.php?action=raw; the API answers 429 from this machine).

Usage: python3 -I tools/fetch_wiki.py data/elections/election_list.csv [--force]
Reads the `article` column, writes data/cache/wiki/<Article_title>.txt (gitignored: third-party text) and
data/cache/wiki/_fetch_log.csv (title, final title after redirects, sha256, bytes, fetched_on).
Polite: one request every 1.5 s, a generic User-Agent, back-off on HTTP 429, follows #REDIRECT once.
"""
import csv
import hashlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/cache/wiki"
UA = {"User-Agent": "politics-research-script/0.1 (public-data research; python urllib)"}
PAUSE = 1.5


def fname(title):
    return CACHE / (title.replace(" ", "_").replace("/", "_") + ".txt")


def raw(title):
    url = "https://en.wikipedia.org/w/index.php?" + urllib.parse.urlencode({"title": title, "action": "raw"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"gave up on {title}")


def fetch(title, force=False):
    """Return (final_title, text) and cache the text under the *requested* title."""
    p = fname(title)
    if p.exists() and not force:
        return title, p.read_text(encoding="utf-8")
    text = raw(title)
    time.sleep(PAUSE)
    final = title
    m = re.match(r"\s*#REDIRECT\s*\[\[([^\]#|]+)", text or "", re.I)
    if m:
        final = m.group(1).strip()
        text = raw(final)
        time.sleep(PAUSE)
    if text is None:
        return final, None
    CACHE.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    log = CACHE / "_fetch_log.csv"
    new = not log.exists()
    with log.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["title", "final_title", "sha256", "bytes", "fetched_on"])
        w.writerow([title, final, hashlib.sha256(text.encode()).hexdigest(), len(text.encode()), date.today().isoformat()])
    return final, text


if __name__ == "__main__":
    force = "--force" in sys.argv
    titles = [r["article"] for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))]
    for t in titles:
        final, text = fetch(t, force)
        print(("MISSING " if text is None else "ok      ") + t + ("" if final == t else f" -> {final}"), flush=True)
