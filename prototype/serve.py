#!/usr/bin/env python3
"""Static file server + PUT /save (writes request body to dataset.json).
Used by the LAB recorder (?lab=1) running under headless chromium."""
import http.server
import os
import urllib.parse
import urllib.request

YOLO_URL = "http://127.0.0.1:8000/predict"


class H(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == "/yolo":
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            req = urllib.request.Request(
                YOLO_URL, data=body, method="POST",
                headers={"Content-Type": self.headers.get("Content-Type", "")})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = r.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception as exc:  # noqa: BLE001
                msg = f'{{"error":"yolo-host unreachable: {exc}"}}'.encode()
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(msg)
        else:
            self.send_error(404)

    def do_PUT(self):
        if self.path.startswith("/save"):
            qs = urllib.parse.urlparse(self.path).query
            name = urllib.parse.parse_qs(qs).get("name", ["dataset.json"])[0]
            name = os.path.basename(name)
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(n)
            with open(os.path.join(os.path.dirname(__file__), name), "wb") as f:
                f.write(body)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok\n")
            print(f"PUT /save?name={name} ({n} bytes)", flush=True)
        else:
            self.send_error(404)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8095"))
    http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
