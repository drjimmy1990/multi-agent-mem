"""Read-only local HTTP server and static HTML exporter for the Memory & Session Graph Explorer."""
from __future__ import annotations

import json
import secrets
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .graph import build_graph_payload, read_transcript_safe, search_graph
from .graph_docs import render_docs_html
from .graph_ui import VALID_LAYOUTS, VALID_SKINS, render_graph_html
from .sync_ops import run_sync

try:
    from .graph_showcase import render_showcase_html
except ImportError:  # Optional local-only showcase module
    render_showcase_html = None  # type: ignore[assignment]
from .pipeline import ArchiveConfig
from .utils import write_text_atomic

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def export_graph_html(
    config: ArchiveConfig,
    *,
    output_path: Path | None = None,
    projects: list[str] | None = None,
    sources: list[str] | None = None,
    include_pilot: bool = False,
    default_skin: str = "nebula",
    default_layout: str = "force3d",
    palace_dir: Path | None = None,
    query_mempalace: bool = True,
) -> dict[str, Any]:
    """Generate a 100% self-contained offline HTML graph explorer file."""
    if default_skin not in VALID_SKINS:
        raise ValueError(f"Unsupported skin: {default_skin}. Choose from {VALID_SKINS}")
    if default_layout not in VALID_LAYOUTS:
        raise ValueError(f"Unsupported layout: {default_layout}. Choose from {VALID_LAYOUTS}")

    out_file = (output_path or (config.archive_root / "graph.html")).resolve()
    docs_file = out_file.with_name(f"{out_file.stem}-docs.html")
    payload = build_graph_payload(
        config,
        projects=projects,
        sources=sources,
        include_pilot=include_pilot,
        palace_dir=palace_dir,
        query_mempalace=query_mempalace,
    )
    html = render_graph_html(
        payload,
        mode="offline",
        default_skin=default_skin,
        default_layout=default_layout,
        docs_href=docs_file.name,
    )
    docs_html = render_docs_html(
        mode="offline",
        explorer_href=out_file.name,
    )
    write_text_atomic(out_file, html)
    write_text_atomic(docs_file, docs_html)
    return {
        "output": str(out_file),
        "docs_output": str(docs_file),
        "bytes": len(html.encode("utf-8")),
        "docs_bytes": len(docs_html.encode("utf-8")),
        "default_skin": default_skin,
        "default_layout": default_layout,
        "include_pilot": include_pilot,
        "mempalace_available": payload["mempalace_available"],
        "counts": payload["counts"],
        "date_range": {
            "min": payload["date_range"]["min"],
            "max": payload["date_range"]["max"],
        },
    }


def create_graph_server(
    config: ArchiveConfig,
    *,
    host: str = "127.0.0.1",
    port: int = 8766,
    include_pilot: bool = False,
    default_skin: str = "nebula",
    default_layout: str = "force3d",
    palace_dir: Path | None = None,
    query_mempalace: bool = True,
    allow_sync: bool = False,
) -> ThreadingHTTPServer:
    """Create a loopback ThreadingHTTPServer (strictly read-only unless ``allow_sync=True``)."""
    if host not in LOOPBACK_HOSTS:
        raise ValueError(f"serve-graph only binds to loopback hosts ({sorted(LOOPBACK_HOSTS)}), got: {host!r}")
    if default_skin not in VALID_SKINS:
        raise ValueError(f"Unsupported skin: {default_skin}")
    if default_layout not in VALID_LAYOUTS:
        raise ValueError(f"Unsupported layout: {default_layout}")

    sync_token = secrets.token_urlsafe(24) if allow_sync else ""
    sync_lock = threading.Lock()

    class GraphRequestHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Quiet structured server logs to stderr
            pass

        def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                return

        def _send_json(self, status: int, obj: Any) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self._send_bytes(status, "application/json; charset=utf-8", body)

        def _reject_write(self) -> None:
            self._send_json(HTTPStatus.METHOD_NOT_ALLOWED, {"error": "Read-only server: GET only"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            if not allow_sync or parsed.path != "/api/sync":
                self._reject_write()
                return
            req_token = (self.headers.get("X-Sync-Token") or "").strip()
            if not req_token or not secrets.compare_digest(req_token, sync_token):
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or missing X-Sync-Token"})
                return
            origin = (self.headers.get("Origin") or "").strip()
            if origin:
                orig_host = (urlparse(origin).hostname or "").lower()
                if orig_host not in ("127.0.0.1", "localhost", "::1"):
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Cross-origin sync rejected"})
                    return
            if not sync_lock.acquire(blocking=False):
                self._send_json(HTTPStatus.CONFLICT, {"error": "Sync already in progress"})
                return
            try:
                content_len = int(self.headers.get("Content-Length") or "0")
                scan_stores = False
                if 0 < content_len <= 8192:
                    raw_body = self.rfile.read(content_len)
                    try:
                        body_obj = json.loads(raw_body.decode("utf-8"))
                        if isinstance(body_obj, dict):
                            scan_stores = bool(body_obj.get("scan_stores", False))
                    except Exception:
                        pass
                res = run_sync(
                    config,
                    scan_stores=scan_stores,
                    publish=True,
                    sync_kg=True,
                    export_offline=False,
                    include_pilot=include_pilot,
                    palace_dir=palace_dir,
                    query_mempalace=query_mempalace,
                )
                self._send_json(200, res)
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                self._send_json(500, {"ok": False, "error": str(exc)})
            finally:
                sync_lock.release()

        do_PUT = _reject_write
        do_DELETE = _reject_write
        do_PATCH = _reject_write

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query, keep_blank_values=False)

            if path in ("/", "/index.html"):
                payload = build_graph_payload(
                    config,
                    include_pilot=include_pilot,
                    palace_dir=palace_dir,
                    query_mempalace=query_mempalace,
                )
                html = render_graph_html(
                    payload,
                    mode="live",
                    default_skin=default_skin,
                    default_layout=default_layout,
                    showcase_available=render_showcase_html is not None,
                    docs_href="/docs",
                    sync_enabled=allow_sync,
                    sync_token=sync_token,
                )
                self._send_bytes(200, "text/html; charset=utf-8", html.encode("utf-8"))
                return

            if path in ("/docs", "/docs.html"):
                docs_html = render_docs_html(mode="live", explorer_href="/")
                self._send_bytes(200, "text/html; charset=utf-8", docs_html.encode("utf-8"))
                return

            if path in ("/showcase", "/showcase.html") and render_showcase_html is not None:
                payload = build_graph_payload(
                    config,
                    include_pilot=include_pilot,
                    palace_dir=palace_dir,
                    query_mempalace=query_mempalace,
                )
                html = render_showcase_html(payload, mode="live")
                self._send_bytes(200, "text/html; charset=utf-8", html.encode("utf-8"))
                return

            if path == "/api/graph":
                proj = qs.get("project") or None
                src = qs.get("source") or None
                inc_pilot = include_pilot
                if "include_pilot" in qs:
                    inc_pilot = qs["include_pilot"][0].lower() in ("1", "true", "yes")
                payload = build_graph_payload(
                    config,
                    projects=proj,
                    sources=src,
                    include_pilot=inc_pilot,
                    palace_dir=palace_dir,
                    query_mempalace=query_mempalace,
                )
                self._send_json(200, payload)
                return

            if path == "/api/search":
                q = (qs.get("q") or [""])[0]
                wing = (qs.get("wing") or [None])[0]
                mode = (qs.get("mode") or ["hybrid"])[0].lower()
                if mode not in ("hybrid", "local", "semantic"):
                    self._send_json(400, {"error": f"Invalid search mode: {mode}"})
                    return
                res = search_graph(
                    config,
                    query=q,
                    wing=wing,
                    mode=mode if query_mempalace else "local",
                    include_pilot=include_pilot,
                    palace_dir=palace_dir,
                )
                self._send_json(200, res)
                return

            if path == "/api/transcript":
                key = (qs.get("key") or [""])[0]
                turns = (qs.get("turns") or [None])[0]
                status, data = read_transcript_safe(
                    config,
                    session_key=key,
                    turns_spec=turns,
                    include_pilot=include_pilot,
                )
                self._send_json(status, data)
                return

            self._send_json(404, {"error": f"Not found: {path}"})

    return ThreadingHTTPServer((host, port), GraphRequestHandler)


def serve_graph(
    config: ArchiveConfig,
    *,
    host: str = "127.0.0.1",
    port: int = 8766,
    include_pilot: bool = False,
    default_skin: str = "nebula",
    default_layout: str = "force3d",
    open_browser: bool = False,
    palace_dir: Path | None = None,
    allow_sync: bool = True,
) -> int:
    """Run the local loopback graph server until interrupted."""
    server = create_graph_server(
        config,
        host=host,
        port=port,
        include_pilot=include_pilot,
        default_skin=default_skin,
        default_layout=default_layout,
        palace_dir=palace_dir,
        allow_sync=allow_sync,
    )
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}/"
    mode_lbl = "loopback + sync" if allow_sync else "read-only"
    print(f"Memory Graph Explorer ({mode_lbl}) serving at {url}", flush=True)
    print(f"  skin={default_skin} layout={default_layout} include_pilot={include_pilot}", flush=True)
    apis = "/docs  /api/graph  /api/search?q=...  /api/transcript?key=..." + ("  POST /api/sync" if allow_sync else "")
    print(f"  APIs: {apis}", flush=True)
    print("  Press Ctrl+C to stop.", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Memory Graph Explorer server.", flush=True)
    finally:
        server.server_close()
    return 0
