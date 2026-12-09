#!/usr/bin/env python3
"""Public-facing wrapper for the AI NXT kerb prototype.

Hardening vs serve.py:
  * token gate      - cookie set by ?k=<TOKEN>, everything else 401
  * no PUT /save    - dataset/frame writes disabled unless ALLOW_SAVE=1
  * /yolo throttle  - global 400 ms spacing + 1-concurrency + 3 MB body cap
  * gzip            - three.module.js 1.27 MB -> ~330 kB on the wire
  * binds loopback  - put a tunnel in front (tailscale funnel / cloudflared)
"""
import gzip
import http.server
import json
import os
import secrets
import threading
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
YOLO_URL = os.environ.get("YOLO_URL", "http://127.0.0.1:8000/predict")
TOKEN = os.environ.get("TOKEN") or secrets.token_urlsafe(9)
PORT = int(os.environ.get("PORT", "8097"))
ALLOW_SAVE = os.environ.get("ALLOW_SAVE") == "1"
YOLO_GAP = float(os.environ.get("YOLO_GAP", "0.4"))
MAX_BODY = 3 * 1024 * 1024
INC_BODY = 32 * 1024
DATA_DIR = os.path.join(ROOT, "data")
INC_FILE = os.path.join(DATA_DIR, "incidents.jsonl")
GZIP_EXT = (".html", ".js", ".json", ".css", ".svg")

_lock = threading.Lock()
_yolo_last = [0.0]
_yolo_busy = [False]

DENY = (b"<!doctype html><meta name=viewport content='width=device-width'>"
        b"<body style='font:15px system-ui;background:#0f172a;color:#e2e8f0;padding:2em'>"
        b"<h3>401 - token required</h3><p>Append <code>?k=YOUR_TOKEN</code> to the URL.</p>")


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        self._pending = []
        super().__init__(*a, directory=ROOT, **kw)

    # ---------- helpers ----------
    def _strip_prefix(self):
        """Tolerate being mounted under /ainxt whether or not the proxy strips it."""
        pref = os.environ.get("PREFIX", "/ainxt")
        if pref and self.path.startswith(pref + "/"):
            self.path = self.path[len(pref):]
        elif pref and self.path == pref:
            self.path = pref + "/"

    def _authed(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        if q.get("k", [""])[0] == TOKEN:
            return "grant"
        for part in self.headers.get("Cookie", "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "ainxt" and v == TOKEN:
                return "cookie"
        return None

    def _gate(self):
        state = self._authed()
        if state == "grant":
            self._pending.append(
                ("Set-Cookie", f"ainxt={TOKEN}; Path=/; HttpOnly; SameSite=Lax; Max-Age=86400"))
            return True
        if state == "cookie":
            return True
        self.send_response(401)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(DENY)))
        self.end_headers()
        self.wfile.write(DENY)
        return False

    def end_headers(self):
        for k, v in getattr(self, "_pending", []):
            self.send_header(k, v)
        if self.path.endswith((".js", ".png", ".json")):
            self.send_header("Cache-Control", "public, max-age=3600")
        else:
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _inc_read(self):
        if not os.path.isfile(INC_FILE):
            return []
        out = []
        with open(INC_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
        return out

    def _inc_append(self, obj):
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(INC_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")

    def _inc_post(self):
        n = int(self.headers.get("Content-Length", 0))
        if n > INC_BODY:
            self.send_error(413, "incident too large")
            return
        raw = self.rfile.read(n)
        try:
            obj = json.loads(raw.decode("utf-8"))
        except Exception:
            self.send_error(400, "invalid json")
            return
        if not isinstance(obj, dict):
            self.send_error(400, "object required")
            return
        with _lock:
            rows = self._inc_read()
            existing = set()
            highest = 0
            for r in rows:
                try:
                    rid = int(r.get("id", 0)); existing.add(rid); highest = max(highest, rid)
                except (TypeError, ValueError):
                    pass
            try:
                cid = int(obj.get("id"))
            except (TypeError, ValueError):
                cid = None
            if cid is not None and cid in existing:
                obj["id"] = cid                  # continuation of a known incident
            else:
                obj["id"] = highest + 1          # new id, assigned server-side
            self._inc_append(obj)
        body = json.dumps({"ok": True, "id": obj["id"]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _inc_get(self, path):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        rows = self._inc_read()
        if path.startswith("/incidents/"):
            try:
                want = int(path.rsplit("/", 1)[1])
            except ValueError:
                self.send_error(400, "id required")
                return
            rows = [r for r in rows if r.get("id") == want]
        else:
            try:
                limit = max(0, min(200, int(q.get("limit", ["50"])[0])))
            except ValueError:
                limit = 50
            rows = rows[-limit:] if limit else []
        body = json.dumps(rows, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # ---------- GET with gzip ----------
    def do_GET(self):
        self._strip_prefix()
        if not self._gate():
            return
        path = urllib.parse.urlparse(self.path).path
        if path == "/incidents" or path.startswith("/incidents/"):
            self._inc_get(path)
            return
        if path in ("/", ""):
            path = "/index.html"
        fs = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))
        if not fs.startswith(ROOT) or not os.path.isfile(fs):
            self.send_error(404)
            return
        accepts = "gzip" in self.headers.get("Accept-Encoding", "")
        if accepts and fs.endswith(GZIP_EXT):
            with open(fs, "rb") as f:
                raw = f.read()
            body = gzip.compress(raw, 6)
            ext = os.path.splitext(fs)[1]
            ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript",
                     ".json": "application/json", ".css": "text/css", ".svg": "image/svg+xml"}[ext]
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.log_message("GET %s %dB -> %dB gz", path, len(raw), len(body))
            return
        return super().do_GET()

    # ---------- PUT /save (opt-in) ----------
    def do_PUT(self):
        self._strip_prefix()
        if not self._gate():
            return
        if urllib.parse.urlparse(self.path).path.startswith("/incidents"):
            self.send_error(405, "method not allowed")
            return
        if not ALLOW_SAVE:
            self.send_error(403, "writes disabled (set ALLOW_SAVE=1)")
            return
        if not self.path.startswith("/save"):
            self.send_error(404)
            return
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        name = os.path.basename(q.get("name", ["dataset.json"])[0])
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_BODY * 40:
            self.send_error(413)
            return
        with open(os.path.join(ROOT, name), "wb") as f:
            f.write(self.rfile.read(n))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok\n")

    # ---------- POST /yolo proxy ----------
    def do_POST(self):
        self._strip_prefix()
        if not self._gate():
            return
        path = urllib.parse.urlparse(self.path).path
        if path == "/incidents":
            self._inc_post()
            return
        if not path.startswith("/yolo"):
            self.send_error(404)
            return
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_BODY:
            self.send_error(413, "frame too large")
            return
        body = self.rfile.read(n)
        with _lock:
            now = time.time()
            if _yolo_busy[0] or now - _yolo_last[0] < YOLO_GAP:
                self.send_response(429)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"error":"throttled"}')
                return
            _yolo_busy[0] = True
            _yolo_last[0] = now
        try:
            req = urllib.request.Request(YOLO_URL, data=body, method="POST",
                                         headers={"Content-Type": self.headers.get("Content-Type", "")})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except Exception as exc:  # noqa: BLE001
            msg = ('{"error":"yolo-host unreachable: %s"}' % str(exc)[:120]).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(msg)
        finally:
            with _lock:
                _yolo_busy[0] = False

    def do_DELETE(self):
        self._strip_prefix()
        if urllib.parse.urlparse(self.path).path.startswith("/incidents"):
            self.send_error(405, "method not allowed")
            return
        self.send_error(404)

    def do_PATCH(self):
        self.do_DELETE()

    def log_message(self, fmt, *args):  # noqa: A002
        print(time.strftime("%H:%M:%S"), self.address_string(), fmt % args, flush=True)


if __name__ == "__main__":
    print(f"root={ROOT} port={PORT} save={'on' if ALLOW_SAVE else 'off'} token={TOKEN}", flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
