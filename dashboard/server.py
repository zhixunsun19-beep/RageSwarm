"""Local RageSwarm dashboard — stdlib http.server + JSON API."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.replay import (  # noqa: E402
    DEFAULT_SAMPLE,
    build_dashboard,
    load_jsonl,
    sanitize_events,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
HOST_DEFAULT = "127.0.0.1"
PORT_DEFAULT = 8765


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class DashboardApp:
    def __init__(self, events_path: Path, sample: bool = True) -> None:
        self.events_path = events_path
        self.sample = sample
        self.started_at = utc_now()
        self.last_updated = self.started_at

    def refresh(self) -> dict[str, Any]:
        payload = build_dashboard(self.events_path, sample=self.sample)
        self.last_updated = utc_now()
        payload["last_updated"] = self.last_updated
        payload["server_started"] = self.started_at
        payload["project"] = "RageSwarm"
        return payload

    def health(self) -> dict[str, Any]:
        return {
            "ok": True,
            "mode": "sample" if self.sample else "live",
            "sample": self.sample,
            "last_updated": self.last_updated,
            "events_path": str(self.events_path.as_posix()),
            "host_bound": True,
        }

    def events(self) -> dict[str, Any]:
        raw = load_jsonl(self.events_path)
        safe = sanitize_events(raw)
        self.last_updated = utc_now()
        return {
            "sample": self.sample,
            "mode": "sample" if self.sample else "live",
            "last_updated": self.last_updated,
            "count": len(safe),
            "events": safe,
        }


def make_handler(app: DashboardApp):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

        def _send(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, payload: dict[str, Any]) -> None:
            data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self._send(code, data, "application/json; charset=utf-8")

        def _not_found(self) -> None:
            self._json(404, {"error": "not_found"})

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/api/health":
                self._json(200, app.health())
                return
            if path == "/api/state":
                try:
                    self._json(200, app.refresh())
                except Exception as exc:  # noqa: BLE001 — surface to client
                    self._json(500, {"error": "replay_failed", "detail": str(exc)})
                return
            if path == "/api/events":
                try:
                    self._json(200, app.events())
                except Exception as exc:  # noqa: BLE001
                    self._json(500, {"error": "events_failed", "detail": str(exc)})
                return
            if path in ("/", "/index.html"):
                self._serve_static("index.html", "text/html; charset=utf-8")
                return
            if path.startswith("/static/"):
                rel = path[len("/static/") :]
                ctype = _content_type(rel)
                self._serve_static(rel, ctype)
                return
            # Also allow /app.js /styles.css at root for simple relative links
            if path.lstrip("/") in {"app.js", "styles.css"}:
                rel = path.lstrip("/")
                self._serve_static(rel, _content_type(rel))
                return
            self._not_found()

        def _serve_static(self, name: str, content_type: str) -> None:
            target = (STATIC_DIR / name).resolve()
            if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
                self._not_found()
                return
            body = target.read_bytes()
            self._send(200, body, content_type)

    return Handler


def _content_type(name: str) -> str:
    lower = name.lower()
    if lower.endswith(".html"):
        return "text/html; charset=utf-8"
    if lower.endswith(".js"):
        return "text/javascript; charset=utf-8"
    if lower.endswith(".css"):
        return "text/css; charset=utf-8"
    if lower.endswith(".svg"):
        return "image/svg+xml"
    return "application/octet-stream"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="RageSwarm local dashboard (sample replay)")
    parser.add_argument("--host", default=HOST_DEFAULT, help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=PORT_DEFAULT, help="Bind port")
    parser.add_argument(
        "--events",
        type=Path,
        default=DEFAULT_SAMPLE,
        help="JSONL event path (default sample fixtures)",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Mark mode as live (controls still require a real host; default is sample)",
    )
    args = parser.parse_args(argv)
    sample = not args.live
    app = DashboardApp(args.events, sample=sample)
    handler = make_handler(app)
    server = ThreadingHTTPServer((args.host, args.port), handler)
    mode = "sample" if sample else "live"
    print(
        f"RageSwarm dashboard ({mode}) http://{args.host}:{args.port}/  events={args.events}",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
