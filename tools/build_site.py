#!/usr/bin/env python3
"""Build the static site for GitHub Pages into _site/ (stdlib only; nothing is published by this script).

Usage: python3 tools/build_site.py [--out _site]
Pages: index (README, methods first), hypotheses, findings, research log, data README, the delimitation simulator,
and the CSV data files with their provenance ledger. The second-coder page is left out on purpose: it is a coding
instrument, and its sample must stay blind until the owner has coded it. The dashboard (dashboard/index.html) needs
the claude.ai dashboard runtime and is linked, not copied.
"""
import html
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = [("index.html", "README.md", "Overview"), ("hypotheses.html", "research/01_hypotheses.md", "Hypotheses"),
         ("findings.html", "research/02_findings.md", "Findings"), ("log.html", "research/00_research_log.md", "Research log"),
         ("data.html", "data/elections/README.md", "Election data")]
COPY = ["dashboard/delimitation.html", "dashboard/data", "data/elections/state_assembly_2004_2026.csv",
        "data/elections/state_assembly_parties.csv", "data/elections/seat_results_2007_2022.csv", "data/provenance/ledger.csv",
        "data/provenance/sources.csv", "knowledge/forecasts.csv"]
LINKS = {p[1]: p[0] for p in PAGES}


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)

    def link(m):
        text, url = m.group(1), m.group(2)
        key = url.split("#")[0].lstrip("./")
        for src, page in LINKS.items():
            if key and src.endswith(key):
                url = page + ("#" + url.split("#")[1] if "#" in url else "")
        if not re.match(r"https?://|#|[\w-]+\.html", url):
            repo = os.environ.get("GITHUB_REPOSITORY")   # set by GitHub Actions; locally links fall back to the path
            if not repo:
                return f"<code>{html.escape(url.replace('../', ''))}</code> ({text})" if text != url else f"<code>{text}</code>"
            url = f"https://github.com/{repo}/blob/main/" + url.replace("../", "")
        return f'<a href="{html.escape(url)}">{text}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, s)


def md(text):
    out, lines, i = [], text.splitlines(), 0
    stack = []   # open list tags

    def close_lists():
        while stack:
            out.append(f"</{stack.pop()}>")
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            close_lists()
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            close_lists()
            head = [c.strip() for c in ln.strip().strip("|").split("|")]
            out.append("<div class=tw><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>")
                i += 1
            out.append("</tbody></table></div>")
            continue
        m = re.match(r"^(#{1,4}) (.*)", ln)
        b = re.match(r"^(\s*)[-*] (.*)", ln)
        n = re.match(r"^(\s*)\d+\. (.*)", ln)
        if m:
            close_lists()
            k = len(m.group(1))
            slug = re.sub(r"[^\w]+", "-", m.group(2).lower()).strip("-")
            out.append(f'<h{k} id="{slug}">{inline(m.group(2))}</h{k}>')
        elif b or n:
            tag = "ul" if b else "ol"
            depth = len((b or n).group(1)) // 2 + 1
            while len(stack) > depth:
                out.append(f"</{stack.pop()}>")
            while len(stack) < depth:
                stack.append(tag)
                out.append(f"<{tag}>")
            out.append(f"<li>{inline((b or n).group(2))}</li>")
        elif ln.strip() == "---":
            close_lists()
            out.append("<hr>")
        elif ln.strip():
            close_lists()
            para = [ln.strip()]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"^(#|\||```|\s*[-*] |\s*\d+\. |---)", lines[i + 1]):
                i += 1
                para.append(lines[i].strip())
            out.append(f"<p>{inline(' '.join(para))}</p>")
        else:
            close_lists()
        i += 1
    close_lists()
    return "\n".join(out)


SHELL = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Indian politics 2016–2031</title>
<style>
body {{ margin:0; font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif; color:#1f1f22; background:#fbfbfa; }}
nav {{ border-bottom:1px solid #dcdce3; background:#fff; padding:10px 20px; display:flex; gap:16px; flex-wrap:wrap; font-size:14px; }}
nav a {{ color:#1f1f22; text-decoration:none; }} nav a[aria-current] {{ font-weight:700; }}
main {{ max-width:860px; margin:0 auto; padding:24px 20px 80px; }}
h1, h2 {{ font-family:Georgia,"Times New Roman",serif; font-weight:400; }}
code {{ background:#f0f0f3; padding:1px 4px; border-radius:3px; font-size:.9em; }}
pre {{ background:#f0f0f3; padding:12px; overflow:auto; }}
.tw {{ overflow-x:auto; }} table {{ border-collapse:collapse; font-size:14px; margin:12px 0; }}
th, td {{ border-bottom:1px solid #dcdce3; padding:6px 8px; text-align:left; vertical-align:top; }}
a {{ color:#2a5bd7; }}
</style></head><body>
<nav aria-label="Site">{nav}</nav>
<main>{body}</main></body></html>
"""


def build(out):
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    links = [(p, t) for p, _, t in PAGES] + [("delimitation.html", "Delimitation simulator"), ("data/", "Data files")]
    for page, src, title in PAGES:
        nav = " ".join(f'<a href="{p}"{" aria-current=page" if p == page else ""}>{t}</a>' for p, t in links)
        body = md((ROOT / src).read_text(encoding="utf-8"))
        (out / page).write_text(SHELL.format(title=title, nav=nav, body=body), encoding="utf-8")
    for rel in COPY:
        src = ROOT / rel
        dst = out / ("delimitation.html" if rel.endswith("delimitation.html") else "data/" + src.name)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)
    files = sorted(p.relative_to(out / "data").as_posix() for p in (out / "data").rglob("*") if p.is_file())
    listing = "<h1>Data files</h1><p>Every file in <code>dashboard/</code> is traced in <a href=\"ledger.csv\">ledger.csv</a> " \
              "to a source in <a href=\"sources.csv\">sources.csv</a>.</p><ul>" + "".join(f'<li><a href="{f}">{f}</a></li>' for f in files) + "</ul>"
    nav = " ".join(f'<a href="../{p}">{t}</a>' for p, t in links)
    (out / "data/index.html").write_text(SHELL.format(title="Data files", nav=nav, body=listing), encoding="utf-8")
    (out / ".nojekyll").write_text("")
    print(f"built {len(PAGES)} pages, the simulator and {len(files)} data files -> {out}")


if __name__ == "__main__":
    o = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else str(ROOT / "_site")
    build(o)
