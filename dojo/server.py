"""Lokaler Webserver – nur 127.0.0.1, keine Abhängigkeiten außer der Standardbibliothek."""
from __future__ import annotations

import json
import mimetypes
import threading
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import api, config

_lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    server_version = "Dojo/1"

    def log_message(self, fmt, *args):  # nichts Persönliches ins Terminal
        pass

    # Sicherheit: nur lokale Hosts, keine Cross-Site-Schreibzugriffe
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def _origin_ok(self) -> bool:
        o = self.headers.get("Origin")
        if not o:
            return True
        return urllib.parse.urlparse(o).hostname in ("127.0.0.1", "localhost")

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False, default=str).encode(), "application/json; charset=utf-8")

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def _handle(self, method):
        if not self._host_ok() or (method != "GET" and not self._origin_ok()):
            return self._json({"fehler": "nur lokal erlaubt"}, 403)
        u = urllib.parse.urlparse(self.path)
        try:
            if method == "GET" and u.path in ("/", "/index.html"):
                return self._static("index.html")
            if method == "GET" and u.path.startswith("/static/"):
                return self._static(u.path[len("/static/"):])
            if u.path.startswith("/api/"):
                with _lock:     # die Markdown-Dateien werden nie gleichzeitig geschrieben
                    return self._json(api.route(method, u.path, self._body() if method != "GET" else {}))
            self._json({"fehler": "unbekannter Pfad"}, 404)
        except KeyError as e:
            self._json({"fehler": f"nicht gefunden: {e}"}, 404)
        except ValueError as e:
            self._json({"fehler": str(e)}, 400)
        except Exception as e:  # noqa
            traceback.print_exc()
            self._json({"fehler": f"{type(e).__name__}: {e}"}, 500)

    def _static(self, name):
        f = (config.WEB / name).resolve()
        if config.WEB.resolve() not in f.parents or not f.is_file():
            return self._json({"fehler": "nicht gefunden"}, 404)
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript") or ctype.endswith("svg+xml"):
            ctype += "; charset=utf-8"
        self._send(200, f.read_bytes(), ctype)


class LokalerServer(ThreadingHTTPServer):
    daemon_threads = True

    def server_bind(self):
        # ohne socket.getfqdn(): die DNS-Rückwärtsauflösung kann auf macOS minutenlang hängen
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def serve(port: int | None = None):
    port = port or config.PORT
    httpd = LokalerServer((config.HOST, port), Handler)
    print(f"Dojo läuft: http://{config.HOST}:{port}  (Strg+C beendet)")
    print(f"Daten: {config.US}")
    try:
        from . import push
        push.starten()
    except Exception:  # noqa
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")
