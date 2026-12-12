#!/usr/bin/env python3
"""TailGuard web server — Python 3 standard library only, zero dependencies.

Run:  python3 app.py            (http://127.0.0.1:8765)
Env:  COINGECKO_API_KEY, COINGECKO_API_TIER=pro|demo, SOLANA_RPC_URL, PORT
Without a key the UI runs in clearly-labelled sample-data demo mode.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from tailguard import load_dotenv
from tailguard.coingecko import CoinGeckoClient
from tailguard.report import live_report, sample_report

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css",
                 ".js": "text/javascript", ".png": "image/png", ".svg": "image/svg+xml"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep console quiet
        pass

    def _send(self, code, body: bytes, content_type: str):
        self.send_response(code)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code, payload):
        self._send(code, json.dumps(payload).encode(), "application/json")

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            return self._send(200, (STATIC / "index.html").read_bytes(), CONTENT_TYPES[".html"])
        if path.startswith("/static/"):
            file = (STATIC / path[len("/static/"):]).resolve()
            if STATIC.resolve() in file.parents and file.is_file():
                return self._send(200, file.read_bytes(),
                                  CONTENT_TYPES.get(file.suffix, "application/octet-stream"))
            return self._json(404, {"error": "not found"})
        if path == "/api/health":
            return self._json(200, {"ok": True,
                                    "coingecko_key_configured": CoinGeckoClient().configured})
        if path == "/api/report":
            qs = parse_qs(parsed.query)
            demo = qs.get("demo", ["0"])[0] in ("1", "true")
            wallet = qs.get("wallet", [""])[0]
            try:
                if demo or not CoinGeckoClient().configured:
                    return self._json(200, sample_report())
                return self._json(200, live_report(wallet))
            except ValueError as e:
                return self._json(400, {"error": str(e)})
            except Exception as e:  # never leak stack traces / keys to the client
                return self._json(502, {"error": f"Report failed: {type(e).__name__}"})
        return self._json(404, {"error": "not found"})


def main():
    load_dotenv(ROOT / ".env")
    port = int(os.environ.get("PORT", "8765"))
    # Cloud hosts (Render/Railway/Fly) inject PORT and route to the container
    # from outside, so bind all interfaces there; stay loopback-only locally.
    host = os.environ.get("HOST") or ("0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    mode = "live (CoinGecko key found)" if CoinGeckoClient().configured else "demo (sample data)"
    print(f"TailGuard running at http://{host}:{port}  [{mode}]")
    server.serve_forever()


if __name__ == "__main__":
    main()
