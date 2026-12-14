#!/usr/bin/env python3
"""Local sink for transcripts captured in the built-in browser.

The browser page (youtube.com watch page) POSTs JSON {id, channel, date, title, segs:[...]} to
http://127.0.0.1:8765/save; this writes data/transcripts/<channel>/<id>.json. Raw transcripts are
gitignored (third-party content in a public repo); only derived statistics are committed.
"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = sys.argv[1] if len(sys.argv) > 1 else "data/transcripts"


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):  # /have?channel=X -> list of ids already saved
        ch = self.path.split("channel=")[-1] if "channel=" in self.path else ""
        d = os.path.join(ROOT, os.path.basename(ch))
        ids = [f[:-5] for f in os.listdir(d)] if ch and os.path.isdir(d) else []
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(ids).encode())

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        try:
            o = json.loads(self.rfile.read(n).decode("utf-8"))
            ch = os.path.basename(o.get("channel", "unknown")); vid = os.path.basename(o["id"])
            os.makedirs(os.path.join(ROOT, ch), exist_ok=True)
            with open(os.path.join(ROOT, ch, vid + ".json"), "w", encoding="utf-8") as f:
                json.dump(o, f, ensure_ascii=False)
            msg = {"ok": True, "segs": len(o.get("segs", []))}
        except Exception as e:  # noqa
            msg = {"ok": False, "err": str(e)}
        self.send_response(200); self._cors(); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(json.dumps(msg).encode())

    def log_message(self, *a):
        pass


HTTPServer(("127.0.0.1", 8765), H).serve_forever()
