"""Read-only local HTTP server and static HTML exporter for the Memory & Session Graph Explorer."""
from __future__ import annotations

import json
import re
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
from .graph_orbit import render_orbit_html
from .graph_ui import VALID_LAYOUTS, VALID_SKINS, render_graph_html
from .summarizer import (
    DEFAULT_AGY_MODEL,
    DEFAULT_GEMINI_API_MODEL,
    VALID_SYNC_SUMMARIZERS,
)
from .sync_ops import run_sync
from .utils import utc_now_iso

try:
    from .graph_showcase import render_showcase_html
except ImportError:  # Optional local-only showcase module
    render_showcase_html = None  # type: ignore[assignment]
from .pipeline import ArchiveConfig
from .utils import write_text_atomic

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
# A Host header is "name[:port]" or "[ipv6][:port]" and nothing else (RFC 9110 section 7.2).
_HOST_HEADER_RE = re.compile(r"^(?:\[(?P<v6>[0-9a-f:.]+)\]|(?P<name>[^\[\]:]+))(?::(?P<port>[0-9]{1,5}))?$")
MAX_SYNC_BODY_BYTES = 8192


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
    sync_state_lock = threading.Lock()
    sync_state: dict[str, Any] = {
        "running": False,
        "job_id": None,
        "stage": "idle",
        "message": "",
        "done": 0,
        "total": 0,
        "engine": "",
        "started_at": None,
        "finished_at": None,
        "result": None,
        "error": None,
    }
    _model_name_re = re.compile(r"^[A-Za-z0-9._:-]{2,80}$")

    def _safe_model(val: Any, default: str) -> str:
        s = str(val or "").strip()
        return s if _model_name_re.fullmatch(s) else default

    def _safe_opt_int(val: Any, lo: int, hi: int) -> int | None:
        if val is None or val == "":
            return None
        try:
            n = int(val)
        except (TypeError, ValueError, OverflowError):  # OverflowError: JSON "Infinity"
            return None
        return max(lo, min(hi, n))

    def _snapshot_sync_state() -> dict[str, Any]:
        with sync_state_lock:
            return dict(sync_state)

    def _update_sync_progress(info: dict[str, Any]) -> None:
        with sync_state_lock:
            sync_state["stage"] = str(info.get("stage") or sync_state["stage"])
            sync_state["message"] = str(info.get("message") or "")
            sync_state["done"] = int(info.get("done") or 0)
            sync_state["total"] = int(info.get("total") or 0)
            if "engine" in info:
                sync_state["engine"] = str(info.get("engine") or "")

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

        def _host_allowed(self) -> bool:
            """Refuse DNS-rebinding requests: the Host header must name a loopback address."""
            raw = (self.headers.get("Host") or "").strip().lower()
            if not raw:
                return True  # HTTP/1.0 clients without Host cannot come from a rebinding browser page
            m = _HOST_HEADER_RE.match(raw)
            if m is None:
                return False  # e.g. "[::1]junk", "localhost:abc", "127.0.0.1:" or a bare "::1"
            return (m.group("v6") or m.group("name")) in LOOPBACK_HOSTS

        def _reject_host(self) -> None:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Host not allowed: Memory Graph Explorer only answers loopback hosts"})

        def do_POST(self) -> None:
            if not self._host_allowed():
                self._reject_host()
                return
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
            # Parse the request fully BEFORE taking the sync lock, so a malformed request can never leave it held.
            try:
                content_len = int(self.headers.get("Content-Length") or "0")
            except ValueError:
                content_len = -1
            if content_len < 0:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length"})
                return
            if content_len > MAX_SYNC_BODY_BYTES:
                # Never run a sync with settings the client did not send: refuse instead of ignoring the body.
                self.close_connection = True
                self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": f"Sync request body over {MAX_SYNC_BODY_BYTES} bytes"})
                return
            scan_stores = False
            per_project: int | None = None
            limit: int | None = None
            summarizer = "none"
            agy_model = DEFAULT_AGY_MODEL
            gemini_model = DEFAULT_GEMINI_API_MODEL
            max_summarize = 5
            async_job = False
            retry_failed = False
            if content_len > 0:
                raw_body = self.rfile.read(content_len)
                try:
                    body_obj = json.loads(raw_body.decode("utf-8"))
                except (UnicodeDecodeError, ValueError, RecursionError):
                    body_obj = None
                if not isinstance(body_obj, dict):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Sync request body must be a JSON object"})
                    return
                scan_stores = bool(body_obj.get("scan_stores", False))
                per_project = _safe_opt_int(body_obj.get("per_project"), 1, 50)
                limit = _safe_opt_int(body_obj.get("limit"), 1, 100)
                raw_sum = str(body_obj.get("summarizer") or "none").strip().lower()
                if raw_sum in VALID_SYNC_SUMMARIZERS:
                    summarizer = raw_sum
                agy_model = _safe_model(body_obj.get("agy_model"), DEFAULT_AGY_MODEL)
                gemini_model = _safe_model(body_obj.get("gemini_model"), DEFAULT_GEMINI_API_MODEL)
                ms = _safe_opt_int(body_obj.get("max_summarize"), 1, 25)
                if ms is not None:
                    max_summarize = ms
                async_job = bool(body_obj.get("async_job", False))
                retry_failed = bool(body_obj.get("retry_failed", False))

            if not sync_lock.acquire(blocking=False):
                self._send_json(HTTPStatus.CONFLICT, {"error": "Sync already in progress", "status": _snapshot_sync_state()})
                return

            job_id = secrets.token_hex(8)
            with sync_state_lock:
                sync_state.update(
                    {
                        "running": True,
                        "job_id": job_id,
                        "stage": "starting",
                        "message": "Starting memory sync…",
                        "done": 0,
                        "total": 0,
                        "engine": summarizer,
                        "started_at": utc_now_iso(),
                        "finished_at": None,
                        "result": None,
                        "error": None,
                    }
                )

            def _execute_sync() -> dict[str, Any]:
                try:
                    res = run_sync(
                        config,
                        scan_stores=scan_stores,
                        per_project=per_project,
                        limit=limit,
                        summarizer=summarizer,
                        agy_model=agy_model,
                        gemini_model=gemini_model,
                        max_summarize=max_summarize,
                        retry_failed=retry_failed,
                        publish=True,
                        sync_kg=True,
                        export_offline=False,
                        include_pilot=include_pilot,
                        palace_dir=palace_dir,
                        query_mempalace=query_mempalace,
                        progress_cb=_update_sync_progress,
                    )
                    with sync_state_lock:
                        sync_state["running"] = False
                        sync_state["stage"] = "done"
                        sync_state["finished_at"] = utc_now_iso()
                        sync_state["result"] = res
                        sync_state["error"] = None
                    return res
                except Exception as exc:  # pragma: no cover - defensive runtime guard
                    with sync_state_lock:
                        sync_state["running"] = False
                        sync_state["stage"] = "error"
                        sync_state["finished_at"] = utc_now_iso()
                        sync_state["error"] = str(exc)
                    raise
                finally:
                    sync_lock.release()

            if async_job:
                def _bg_worker() -> None:
                    try:
                        _execute_sync()
                    except Exception:
                        pass

                try:
                    threading.Thread(target=_bg_worker, name=f"sync-{job_id}", daemon=True).start()
                except Exception as exc:  # pragma: no cover - thread exhaustion guard
                    with sync_state_lock:
                        sync_state.update({"running": False, "stage": "error", "finished_at": utc_now_iso(), "error": str(exc)})
                    sync_lock.release()
                    self._send_json(500, {"ok": False, "error": f"Could not start sync worker: {exc}"})
                    return
                self._send_json(
                    HTTPStatus.ACCEPTED,
                    {
                        "ok": True,
                        "started": True,
                        "job_id": job_id,
                        "status": _snapshot_sync_state(),
                    },
                )
                return

            try:
                res = _execute_sync()
                self._send_json(200, res)
            except Exception as exc:  # pragma: no cover - defensive runtime guard
                self._send_json(500, {"ok": False, "error": str(exc)})

        do_PUT = _reject_write
        do_DELETE = _reject_write
        do_PATCH = _reject_write

        def do_GET(self) -> None:
            if not self._host_allowed():
                self._reject_host()
                return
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

            if path in ("/orbit", "/orbit.html"):
                payload = build_graph_payload(
                    config,
                    include_pilot=include_pilot,
                    palace_dir=palace_dir,
                    query_mempalace=query_mempalace,
                )
                orbit_html = render_orbit_html(payload, mode="live", explorer_href="/")
                self._send_bytes(200, "text/html; charset=utf-8", orbit_html.encode("utf-8"))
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

            if path == "/api/sync/status":
                if not allow_sync:
                    self._send_json(404, {"error": "Sync disabled"})
                    return
                self._send_json(200, _snapshot_sync_state())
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
    apis = "/docs  /orbit  /api/graph  /api/search?q=...  /api/transcript?key=..." + ("  POST /api/sync" if allow_sync else "")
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
