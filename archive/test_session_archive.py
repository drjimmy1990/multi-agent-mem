"""Isolated automated verification suite for the session archive pipeline.

Covers:
1. All 5 source adapters (Antigravity App/IDE/CLI, Codex plain/zst/archived, Claude Code JSONL).
2. Antigravity transcript-first -> FTS search-index partial fallback -> binary .pb needs_export + WAL read-only safety.
3. Redaction of credentials/tokens/emails/Arabic passwords before model input and MemPalace output.
4. Double-run idempotency (stable counts & MemPalace drawer IDs).
5. Title-only mutation (updates same drawer WITHOUT re-summarizing) vs message append (re-summarizes & updates SAME drawer).
6. Mid-batch interrupt & resume (including crash during publish_pending AFTER remote add_drawer -> reconciles by session_key with zero duplicate drawers).
7. Local SQLite search & open by ID + MemPalace cleanup after test.

By default the suite talks to an in-memory MemPalace stand-in (``_FakeMemPalace``), so it is fast and
does not depend on the shared daemon. Set ``MEMPALACE_LIVE_TESTS=1`` to run it against the live server
on 127.0.0.1:8765 instead (it only touches the throwaway wing ``test_archive_verify_isolated``).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ARCHIVE_DIR = Path(__file__).resolve().parent
if str(ARCHIVE_DIR) not in sys.path:
    sys.path.insert(0, str(ARCHIVE_DIR))

from archiver.adapters import StoreRoots, discover_all_sources  # noqa: E402
from archiver.db import ArchiveDB  # noqa: E402
from archiver.graph import build_graph_payload  # noqa: E402
from archiver.graph_server import create_graph_server, export_graph_html  # noqa: E402
from archiver.kg_sync import sync_knowledge_graph  # noqa: E402
from archiver.mempalace_client import MemPalaceClient  # noqa: E402
from archiver.pipeline import (  # noqa: E402
    ArchiveConfig,
    apply_summaries,
    open_record,
    prepare_batches,
    run_dry_run,
    run_import,
    run_inventory,
    run_publish,
    run_search,
)
from archiver.projects import ProjectResolver  # noqa: E402
from archiver.redact import redact_text  # noqa: E402


class SimulatedInterrupt(BaseException):
    """Simulates Ctrl+C / process crash interrupting a batch cleanly."""


# A stand-in for the Antigravity CLI that speaks its stream-json protocol. FAKE_AGY_MODE picks the behaviour:
# ok / error / hang, or tool / unknown, where it starts a grandchild that would write FAKE_AGY_SENTINEL two seconds
# later (like the shell agy starts for run_command) and then announces a tool step.
_FAKE_AGY_SCRIPT = r"""
import json, os, subprocess, sys, time
mode = os.environ.get("FAKE_AGY_MODE", "ok")
argv = sys.argv[1:]
prompt = argv[argv.index("-p") + 1] if "-p" in argv else ""
if "--input-format" in argv:
    prompt = json.loads(sys.stdin.readline())["message"]["content"]
with open(os.environ["FAKE_AGY_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"cmdline_chars": len(" ".join(argv)), "prompt_chars": len(prompt), "prompt_head": prompt[:80]}) + "\n")
def emit(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)
emit({"event": "init", "init": {"model": "fake", "tools": ["run_command"], "permission_mode": "always-proceed"}})
emit({"event": "step_update", "step_update": {"step_index": 0, "state": "DONE", "step_type": "user_input"}})
if mode in ("tool", "unknown"):
    subprocess.Popen([sys.executable, "-c", "import sys, time; time.sleep(2); open(sys.argv[1], 'w').write('ran')",
                      os.environ["FAKE_AGY_SENTINEL"]])
    if mode == "tool":
        step = {"step_index": 1, "state": "ACTIVE", "step_type": "tool", "tool_name": "run_command"}
    else:
        step = {"step_index": 1, "state": "ACTIVE", "step_type": "browser_subagent"}
    emit({"event": "step_update", "step_update": step})
    time.sleep(10)
if mode == "hang":
    time.sleep(30)
emit({"event": "step_update", "step_update": {"step_index": 1, "state": "ACTIVE", "step_type": "agent_response", "text_delta": "{"}})
emit({"event": "step_update", "step_update": {"step_index": 2, "state": "DONE", "step_type": "finish"}})
if mode == "error":
    emit({"event": "result", "result": {"status": "ERROR", "error": "quota exceeded"}})
    sys.exit(1)
emit({"event": "result", "result": {"status": "SUCCESS", "structured_output": json.loads(os.environ.get("FAKE_AGY_SUMMARY") or "{}")}})
"""


@contextmanager
def _fake_agy_binary(tmp: Path, mode: str, summary: dict | None = None):
    """Make the summarizer launch ``_FAKE_AGY_SCRIPT`` instead of the real agy (only that launch is redirected)."""
    from unittest.mock import patch
    from archiver import summarizer as sm

    script = tmp / "fake_agy.py"
    script.write_text(_FAKE_AGY_SCRIPT, encoding="utf-8")
    log = tmp / f"fake_agy_{mode}.jsonl"
    sentinel = tmp / f"fake_agy_{mode}_sentinel.txt"
    real_popen = subprocess.Popen

    def _popen(cmd, *args, **kwargs):
        if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "FAKE-AGY":
            cmd = [sys.executable, str(script), *cmd[1:]]
        return real_popen(cmd, *args, **kwargs)

    env = {
        "FAKE_AGY_MODE": mode,
        "FAKE_AGY_LOG": str(log),
        "FAKE_AGY_SENTINEL": str(sentinel),
        "FAKE_AGY_SUMMARY": json.dumps(summary or {}, ensure_ascii=False),
    }
    with patch.object(sm, "resolve_agy_binary", return_value="FAKE-AGY"), \
         patch.object(sm.subprocess, "Popen", side_effect=_popen), \
         patch.dict(os.environ, env):
        yield {"sentinel": sentinel, "log": log}


class _FakeMemPalace:
    """In-memory MemPalace MCP server for the tests.

    It answers the same JSON-RPC ``tools/call`` requests over HTTP as the real server, so the real
    ``MemPalaceClient`` code is exercised end to end. Response shapes copy the live server
    (recorded 2026-12-10): ids are ``drawer_<wing>_<room>_<24 hex>`` derived from the content, adding
    identical content again answers ``reason: already_exists`` with the same id, list previews are the
    first 200 characters plus ``...``, and a missing drawer answers ``Drawer not found``.
    """

    PREVIEW_CHARS = 200

    def __init__(self) -> None:
        self.drawers: dict[str, dict] = {}
        self._lock = threading.Lock()
        fake = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args) -> None:  # keep test output quiet
                pass

            def do_POST(self) -> None:
                req = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                params = req.get("params") or {}
                data = fake.call(str(params.get("name") or ""), dict(params.get("arguments") or {}))
                body = json.dumps(
                    {"jsonrpc": "2.0", "id": req.get("id"),
                     "result": {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}},
                    ensure_ascii=False,
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}/mcp"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def call(self, name: str, args: dict) -> dict:
        handler = getattr(self, "_" + name.removeprefix("mempalace_"), None)
        if handler is None:
            return {"success": False, "error": f"Unknown tool: {name}"}
        with self._lock:
            return handler(**args)

    @staticmethod
    def _not_found(drawer_id: str) -> dict:
        return {"success": False, "error": f"Drawer not found: {drawer_id}"}

    def _view(self, drawer_id: str) -> dict:
        d = self.drawers[drawer_id]
        return {"drawer_id": drawer_id, "wing": d["wing"], "room": d["room"], "metadata": dict(d["metadata"])}

    def _status(self) -> dict:
        return {"total_drawers": len(self.drawers)}

    def _add_drawer(self, wing: str, room: str, content: str, added_by: str = "mcp", source_file: str = "") -> dict:
        digest = hashlib.sha256(f"{wing}\n{room}\n{content}".encode("utf-8")).hexdigest()[:24]
        drawer_id = f"drawer_{wing}_{room}_{digest}"
        if drawer_id in self.drawers:
            return {"success": True, "reason": "already_exists", "drawer_id": drawer_id}
        meta = {"added_by": added_by, "source_file": source_file, "wing": wing, "room": room}
        self.drawers[drawer_id] = {"wing": wing, "room": room, "content": content, "metadata": meta}
        return {"success": True, "drawer_id": drawer_id, "wing": wing, "room": room}

    def _get_drawer(self, drawer_id: str) -> dict:
        if drawer_id not in self.drawers:
            return self._not_found(drawer_id)
        return {**self._view(drawer_id), "content": self.drawers[drawer_id]["content"]}

    def _update_drawer(self, drawer_id: str, content: str | None = None, wing: str | None = None,
                       room: str | None = None) -> dict:
        d = self.drawers.get(drawer_id)
        if d is None:
            return self._not_found(drawer_id)
        if content is not None:
            d["content"] = content
        if wing is not None:
            d["wing"] = d["metadata"]["wing"] = wing
        if room is not None:
            d["room"] = d["metadata"]["room"] = room
        return {"success": True, "drawer_id": drawer_id, "wing": d["wing"], "room": d["room"]}

    def _delete_drawer(self, drawer_id: str) -> dict:
        if self.drawers.pop(drawer_id, None) is None:
            return self._not_found(drawer_id)
        return {"success": True, "drawer_id": drawer_id}

    def _matching(self, wing: str | None, room: str | None) -> list[str]:
        return [i for i, d in self.drawers.items() if (not wing or d["wing"] == wing) and (not room or d["room"] == room)]

    def _list_drawers(self, wing: str | None = None, room: str | None = None, limit: int = 100, offset: int = 0) -> dict:
        ids = self._matching(wing, room)
        page = ids[offset: offset + limit]
        drawers = []
        for i in page:
            text = self.drawers[i]["content"]
            preview = text if len(text) <= self.PREVIEW_CHARS else text[: self.PREVIEW_CHARS] + "..."
            drawers.append({**self._view(i), "content_preview": preview})
        return {"drawers": drawers, "total": len(ids), "count": len(drawers), "offset": offset, "limit": limit}

    def _search(self, query: str, wing: str | None = None, room: str | None = None, limit: int = 5,
                candidate_strategy: str | None = None) -> dict:
        needle = query.lower()
        hits = [i for i in self._matching(wing, room) if needle in self.drawers[i]["content"].lower()][:limit]
        results = [{**self._view(i), "text": self.drawers[i]["content"], "similarity": 1.0} for i in hits]
        return {"query": query, "results": results}


def _write_zst_lines(path: Path, lines: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = ("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n").encode("utf-8")
    try:
        from compression import zstd  # type: ignore[import-not-found]
        path.write_bytes(zstd.compress(payload))
    except ImportError:
        import zstandard  # type: ignore[import-not-found]
        cctx = zstandard.ZstdCompressor()
        path.write_bytes(cctx.compress(payload))


def _seed_synthetic_stores(home: Path, test_proj_path: str) -> dict[str, str]:
    """Create minimal realistic synthetic stores for all 5 clients under ``home``."""
    ids = {
        "ag_full": "11111111-1111-4111-8111-111111111111",
        "ag_fts": "22222222-2222-4222-8222-222222222222",
        "ag_sub": "33333333-3333-4333-8333-333333333333",
        "ag_ide_pb": "44444444-4444-4444-8444-444444444444",
        "ag_cli_trunc": "55555555-5555-4555-8555-555555555555",
        "codex_zst": "66666666-6666-4666-8666-666666666666",
        "claude_main": "77777777-7777-4777-8777-777777777777",
    }

    # --- 1. Antigravity App (WAL SQLite + full transcript + FTS partial + subagent) ---
    ag_root = home / ".gemini" / "antigravity"
    ag_root.mkdir(parents=True, exist_ok=True)
    uri_str = json.dumps(["file:///" + test_proj_path.replace("\\", "/")])

    db_path = ag_root / "conversation_summaries.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(
        """
        CREATE TABLE conversation_summaries (
            conversation_id TEXT PRIMARY KEY,
            title TEXT NOT NULL DEFAULT "",
            preview TEXT NOT NULL DEFAULT "",
            step_count INTEGER NOT NULL DEFAULT 0,
            last_modified_time DATETIME NOT NULL,
            workspace_uris TEXT NOT NULL,
            parent_conversation_id TEXT NOT NULL DEFAULT "",
            nesting_depth INTEGER NOT NULL DEFAULT 0,
            app_data_dir TEXT NOT NULL DEFAULT "antigravity"
        );
        CREATE VIRTUAL TABLE conversations_fts USING fts5(
            conversation_id UNINDEXED,
            chunk_index UNINDEXED,
            chunk_first_step UNINDEXED,
            chunk_last_step UNINDEXED,
            last_modified_time UNINDEXED,
            step_count UNINDEXED,
            last_step_created_at UNINDEXED,
            archived UNINDEXED,
            user_step_byte_offsets UNINDEXED,
            agent_step_byte_offsets UNINDEXED,
            title, workspace, project, user_body, agent_body
        );
        """
    )
    conn.execute(
        "INSERT INTO conversation_summaries VALUES (?,?,?,?,?,?,?,?,?)",
        (ids["ag_full"], "Initial App Title", "preview", 4, "2026-12-01 10:00:00+00:00", uri_str, "", 0, "antigravity"),
    )
    conn.execute(
        "INSERT INTO conversation_summaries VALUES (?,?,?,?,?,?,?,?,?)",
        (ids["ag_fts"], "FTS Partial Session", "preview", 2, "2026-12-02 10:00:00+00:00", uri_str, "", 0, "antigravity"),
    )
    conn.execute(
        "INSERT INTO conversation_summaries VALUES (?,?,?,?,?,?,?,?,?)",
        (ids["ag_sub"], "Internal Subagent", "", 2, "2026-12-02 11:00:00+00:00", uri_str, ids["ag_full"], 1, "antigravity"),
    )
    conn.execute(
        "INSERT INTO conversations_fts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            ids["ag_fts"], 0, 0, 2, "2026-12-02T10:00:00Z", 2, "2026-12-02T10:05:00Z", 0, "", "",
            "FTS Partial Session", uri_str, "",
            "المستخدم يسأل عن استخراج مقتطفات فهرس البحث",
            "المساعد يوضح أن البيانات مأخوذة من فهرس البحث الجزئي",
        ),
    )
    conn.commit()
    # Keep a WAL transaction committed cleanly (WAL file present on disk!)
    conn.close()

    # Write full transcript for ag_full (including secret to test redaction!)
    full_log = ag_root / "brain" / ids["ag_full"] / ".system_generated" / "logs" / "transcript_full.jsonl"
    full_log.parent.mkdir(parents=True, exist_ok=True)
    full_log.write_text(
        "\n".join(
            json.dumps(x, ensure_ascii=False)
            for x in [
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "created_at": "2026-12-01T09:00:00Z",
                    "content": "راجع إعدادات النشر ومفتاح sk-proj-SECRET1234567890ABCDEFGH وكلمة السر mypass123 وبريد user@example.com",
                },
                {
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "created_at": "2026-12-01T09:02:00Z",
                    "thinking": "secret internal reasoning should be excluded",
                    "content": "تمت مراجعة الإعدادات وتأكيد نجاح الفحص بدون تعديل الإنتاج.",
                },
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # --- 2. Antigravity IDE (binary .pb only -> needs_export) ---
    ide_root = home / ".gemini" / "antigravity-ide"
    (ide_root / "brain" / ids["ag_ide_pb"]).mkdir(parents=True, exist_ok=True)
    pb_file = ide_root / "conversations" / f"{ids['ag_ide_pb']}.pb"
    pb_file.parent.mkdir(parents=True, exist_ok=True)
    pb_file.write_bytes(b"\x08\x01\x12\x04test")

    # --- 3. Antigravity CLI (truncated compact transcript.jsonl -> partial) ---
    cli_root = home / ".gemini" / "antigravity-cli"
    cli_log = cli_root / "brain" / ids["ag_cli_trunc"] / ".system_generated" / "logs" / "transcript.jsonl"
    cli_log.parent.mkdir(parents=True, exist_ok=True)
    cli_log.write_text(
        "\n".join(
            json.dumps(x, ensure_ascii=False)
            for x in [
                {
                    "step_index": 0,
                    "type": "USER_INPUT",
                    "created_at": "2026-12-03T12:00:00Z",
                    "content": "افحص مسار ملفات CLI",
                },
                {
                    "step_index": 1,
                    "type": "PLANNER_RESPONSE",
                    "created_at": "2026-12-03T12:01:00Z",
                    "truncated_fields": ["content"],
                    "content": "تم فحص المسار وتأكدت الصلاحيات...",
                },
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    cli_db = cli_root / "conversation_summaries.db"
    cconn = sqlite3.connect(str(cli_db))
    cconn.execute(
        """
        CREATE TABLE conversation_summaries (
            conversation_id TEXT PRIMARY KEY, title TEXT, preview TEXT, step_count INTEGER,
            last_modified_time DATETIME, workspace_uris TEXT, parent_conversation_id TEXT,
            nesting_depth INTEGER, app_data_dir TEXT
        )
        """
    )
    cconn.execute(
        "INSERT INTO conversation_summaries VALUES (?,?,?,?,?,?,?,?,?)",
        (ids["ag_cli_trunc"], "", "", 2, "2026-12-03 12:01:00+00:00", uri_str, "", 0, "antigravity-cli"),
    )
    cconn.commit()
    cconn.close()

    # --- 4. Codex (.jsonl.zst in sessions/ + session_index.jsonl + event_msg assistant recovery) ---
    codex_root = home / ".codex"
    codex_root.mkdir(parents=True, exist_ok=True)
    (codex_root / "session_index.jsonl").write_text(
        json.dumps({"id": ids["codex_zst"], "thread_name": "Codex Zstd Thread", "updated_at": "2026-12-04T10:00:00Z"}) + "\n",
        encoding="utf-8",
    )
    zst_path = codex_root / "sessions" / "2026" / "12" / "04" / f"rollout-2026-12-04T10-00-00-{ids['codex_zst']}.jsonl.zst"
    _write_zst_lines(
        zst_path,
        [
            {"ordinal": 0, "timestamp": "2026-12-04T10:00:00Z", "type": "session_meta", "payload": {"id": ids["codex_zst"], "cwd": test_proj_path, "source": "vscode"}},
            {"ordinal": 1, "timestamp": "2026-12-04T10:00:05Z", "type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "اختبار فك ضغط ملف zst في كودكس"}]}},
            # Assistant reply ONLY in event_msg item_completed to verify fallback recovery!
            {"ordinal": 2, "timestamp": "2026-12-04T10:00:20Z", "type": "event_msg", "payload": {"type": "item_completed", "item": {"type": "AgentMessage", "content": [{"type": "Text", "text": "تم استخراج رد المساعد بنجاح من event_msg."}]}}},
        ],
    )

    # --- 5. Claude Code JSONL (with custom-title, tool_result user skip, and subagent provenance) ---
    claude_root = home / ".claude"
    proj_dir = claude_root / "projects" / "test-proj"
    proj_dir.mkdir(parents=True, exist_ok=True)
    claude_file = proj_dir / f"{ids['claude_main']}.jsonl"
    claude_file.write_text(
        "\n".join(
            json.dumps(x, ensure_ascii=False)
            for x in [
                {"type": "user", "sessionId": ids["claude_main"], "cwd": test_proj_path, "timestamp": "2026-12-05T14:00:00Z", "isSidechain": False, "message": {"role": "user", "content": "قارن بين خيارات الفهرسة في كلود كود"}},
                # Tool-result-only user row (must be ignored)
                {"type": "user", "sessionId": ids["claude_main"], "cwd": test_proj_path, "timestamp": "2026-12-05T14:00:30Z", "isSidechain": False, "toolUseResult": {"stdout": "ok"}, "message": {"role": "user", "content": [{"type": "tool_result", "content": "tool dump"}]}},
                {"type": "assistant", "sessionId": ids["claude_main"], "cwd": test_proj_path, "timestamp": "2026-12-05T14:01:00Z", "isSidechain": False, "message": {"role": "assistant", "content": [{"type": "thinking", "thinking": "hidden"}, {"type": "text", "text": "تمت المقارنة واختيار SQLite مع MemPalace."}]}},
                {"type": "custom-title", "sessionId": ids["claude_main"], "customTitle": "Claude Indexing Comparison"},
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    sub_dir = proj_dir / ids["claude_main"] / "subagents"
    sub_dir.mkdir(parents=True, exist_ok=True)
    (sub_dir / "agent-a1.jsonl").write_text("{}\n", encoding="utf-8")

    return ids


class TestSessionArchive(unittest.TestCase):
    TEST_WING = "test_archive_verify_isolated"

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="session_archive_test_"))
        self.home = self.tmp / "home"
        self.archive_root = self.tmp / "archive"
        self.proj_path = "D:/TEST_ARCHIVE_PROJECT"
        self.ids = _seed_synthetic_stores(self.home, self.proj_path)

        self.projects_map = self.tmp / "projects.json"
        self.projects_map.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "unmapped_roots": [],
                    "projects": [
                        {
                            "project_id": self.TEST_WING,
                            "wing": self.TEST_WING,
                            "aliases": [self.TEST_WING],
                            "paths": [self.proj_path],
                        }
                    ],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        live = os.environ.get("MEMPALACE_LIVE_TESTS") == "1"
        self.fake_mempalace = None if live else _FakeMemPalace()
        self.config = ArchiveConfig(
            archive_root=self.archive_root,
            db_path=self.archive_root / "archive.sqlite",
            projects_map_path=self.projects_map,
            schema_path=ARCHIVE_DIR.parent / "memory-kit" / "session-summary.schema.json",
            store_roots=StoreRoots.default(self.home),
            active_grace_seconds=0,
            **({} if live else {"mcp_url": self.fake_mempalace.url}),
        )
        self.mp = MemPalaceClient(url=self.config.mcp_url)
        self._cleanup_test_wing()

    def tearDown(self) -> None:
        self._cleanup_test_wing()
        if self.fake_mempalace is not None:
            self.fake_mempalace.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _cleanup_test_wing(self) -> None:
        try:
            page = self.mp.list_drawers(wing=self.TEST_WING, room="sessions", limit=100, offset=0)
            for d in page.get("drawers") or []:
                self.mp.delete_drawer(d["drawer_id"])
        except Exception:
            pass

    def test_01_redaction_strips_secrets(self) -> None:
        raw = (
            "key=sk-proj-SECRET1234567890ABCDEFGH\n"
            "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.signature123456\n"
            "كلمة السر: supersecret\n"
            "postgres://admin:pass1234@db.internal:5432/prod\n"
            "mail: test@example.com\n"
        )
        res = redact_text(raw)
        self.assertTrue(res.redacted)
        for forbidden in ("SECRET1234567890", "supersecret", "pass1234", "test@example.com", "eyJhbGci"):
            self.assertNotIn(forbidden, res.text)

    def test_02_adapters_and_inventory_dry_run(self) -> None:
        inv = run_inventory(self.config, include_subagents=False)
        # 5 mapped top-level + 1 unmapped ide_pb needs_export = 6 top-level (subagent skipped!)
        self.assertEqual(inv["total_matched"], 6)
        self.assertEqual(inv["by_source"]["antigravity"]["subagents_skipped"], 1)
        self.assertEqual(inv["by_source"]["antigravity"]["partial"], 1)  # FTS fallback
        self.assertEqual(inv["by_source"]["antigravity-ide"]["needs_export"], 1)  # binary .pb
        self.assertEqual(inv["by_source"]["antigravity-cli"]["partial"], 1)  # truncated_fields
        self.assertEqual(inv["by_source"]["codex"]["readable_full"], 1)  # zst + event_msg recovery
        self.assertEqual(inv["by_source"]["claude"]["readable_full"], 1)  # tool_result skipped

        # Dry run must NOT create archive.sqlite or any files!
        dry = run_dry_run(self.config, projects=[self.TEST_WING])
        self.assertEqual(dry["selected_count"], 5)
        self.assertFalse(self.config.db_path.exists())

        # Verify Codex move from sessions/ -> archived_sessions/ keeps EXACT same identity & hash!
        resolver = ProjectResolver(self.projects_map)
        before = discover_all_sources(self.config.store_roots, resolver, ["codex"])[0]
        src_zst = Path(before.source_ref)
        arch_dir = self.home / ".codex" / "archived_sessions"
        arch_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_zst), str(arch_dir / src_zst.name))
        after = discover_all_sources(self.config.store_roots, resolver, ["codex"])[0]
        self.assertEqual(before.session_key, after.session_key)
        self.assertEqual(before.content_sha256, after.content_sha256)

    def test_03_double_run_title_edit_content_append_and_crash_resume(self) -> None:
        # 1) First import + test-mock summarize + publish to isolated MemPalace wing
        res1 = run_import(
            self.config,
            projects=[self.TEST_WING],
            summarizer_mode="test-mock",
            publish=True,
        )
        self.assertEqual(res1["counts"]["normalized_new"], 5)
        self.assertEqual(res1["counts"]["summarized"], 5)
        self.assertEqual(res1["counts"]["published_added"], 5)
        self.assertEqual(res1["counts"]["failed"], 0)

        with ArchiveDB(self.config.db_path) as db:
            rows1 = {r["session_key"]: r for r in db.query_sessions()}
        drawers1 = {k: r["drawer_id"] for k, r in rows1.items()}
        self.assertEqual(len(drawers1), 5)
        self.assertTrue(all(drawers1.values()))

        # Verify secret was NOT stored in MemPalace drawer text, while session_key & local ref ARE intact!
        ag_key = f"antigravity_{self.ids['ag_full']}"
        drawer_data = self.mp.get_drawer(drawers1[ag_key])
        self.assertNotIn("SECRET1234567890", drawer_data["content"])
        self.assertNotIn("mypass123", drawer_data["content"])
        self.assertIn(f"session_key: {ag_key}", drawer_data["content"])
        self.assertIn("transcript.json", drawer_data["content"])

        # 2) DOUBLE-RUN STABILITY: rerun identical batch -> 0 new, 0 updated, exact same drawer IDs
        res2 = run_import(
            self.config,
            projects=[self.TEST_WING],
            summarizer_mode="test-mock",
            publish=True,
        )
        self.assertEqual(res2["counts"]["normalized_new"], 0)
        self.assertEqual(res2["counts"]["title_only_updated"], 0)
        self.assertEqual(res2["counts"]["content_changed"], 0)
        self.assertEqual(res2["counts"]["summarized"], 0)
        self.assertEqual(res2["counts"]["published_added"], 0)
        self.assertEqual(res2["counts"]["published_updated"], 0)
        self.assertEqual(res2["counts"]["published_unchanged"], 5)
        with ArchiveDB(self.config.db_path) as db:
            drawers2 = {r["session_key"]: r["drawer_id"] for r in db.query_sessions()}
        self.assertEqual(drawers1, drawers2)
        mp_list = self.mp.list_drawers(wing=self.TEST_WING, room="sessions", limit=100)
        self.assertEqual(mp_list["total"], 5)

        # 3) TITLE-ONLY MUTATION: change title in antigravity conversation_summaries.db ONLY
        conn = sqlite3.connect(str(self.home / ".gemini" / "antigravity" / "conversation_summaries.db"))
        conn.execute(
            "UPDATE conversation_summaries SET title = ? WHERE conversation_id = ?",
            ("Renamed App Title Only", self.ids["ag_full"]),
        )
        conn.commit()
        conn.close()

        res3 = run_import(
            self.config,
            projects=[self.TEST_WING],
            summarizer_mode="test-mock",
            publish=True,
        )
        self.assertEqual(res3["counts"]["title_only_updated"], 1)
        self.assertEqual(res3["counts"]["content_changed"], 0)
        self.assertEqual(res3["counts"]["summarized"], 0)  # MUST NOT re-summarize!
        self.assertEqual(res3["counts"]["published_updated"], 1)
        self.assertEqual(res3["counts"]["published_added"], 0)
        with ArchiveDB(self.config.db_path) as db:
            row_after_title = db.get_session(ag_key)
        assert row_after_title is not None
        self.assertEqual(row_after_title["drawer_id"], drawers1[ag_key])
        self.assertEqual(row_after_title["title"], "Renamed App Title Only")
        self.assertIn("Renamed App Title Only", self.mp.get_drawer(drawers1[ag_key])["content"])

        # 4) APPENDED MESSAGE MUTATION: append new turn to ag_full transcript_full.jsonl
        full_log = self.home / ".gemini" / "antigravity" / "brain" / self.ids["ag_full"] / ".system_generated" / "logs" / "transcript_full.jsonl"
        with open(full_log, "a", encoding="utf-8") as f:
            f.write(
                json.dumps(
                    {
                        "step_index": 2,
                        "type": "USER_INPUT",
                        "created_at": "2026-12-01T09:10:00Z",
                        "content": "أضف خطوة التحقق النهائي من السجل",
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

        res4 = run_import(
            self.config,
            projects=[self.TEST_WING],
            summarizer_mode="test-mock",
            publish=True,
        )
        self.assertEqual(res4["counts"]["content_changed"], 1)
        self.assertEqual(res4["counts"]["summarized"], 1)  # MUST re-summarize!
        self.assertEqual(res4["counts"]["published_updated"], 1)
        self.assertEqual(res4["counts"]["published_added"], 0)
        with ArchiveDB(self.config.db_path) as db:
            row_after_append = db.get_session(ag_key)
        assert row_after_append is not None
        self.assertEqual(row_after_append["drawer_id"], drawers1[ag_key])  # SAME drawer ID!
        self.assertEqual(row_after_append["turn_count"], 3)
        self.assertEqual(self.mp.list_drawers(wing=self.TEST_WING, room="sessions", limit=100)["total"], 5)

        # 5) SEARCH & OPEN VERIFICATION
        sres = run_search(self.config, query="Renamed App Title", projects=[self.TEST_WING], semantic=True)
        self.assertEqual(sres["local_count"], 1)
        self.assertGreaterEqual(sres["semantic_count"], 1)
        opened = open_record(self.config, identifier=ag_key, show_turns="1-3")
        self.assertTrue(opened["found"])
        self.assertTrue(opened["transcript_exists"])
        self.assertEqual(len(opened["turns"]), 3)

    def test_04_interrupt_and_resume_with_publish_pending_reconciliation(self) -> None:
        # Clean DB & wing for a fresh crash-and-resume simulation
        # Phase A: interrupt mid-normalize after 2 sessions
        seen_norm = 0

        def crash_on_third_norm(stage: str, skey: str) -> None:
            nonlocal seen_norm
            if stage == "normalize":
                seen_norm += 1
                if seen_norm == 3:
                    raise SimulatedInterrupt("power loss mid-normalize")

        with self.assertRaises(SimulatedInterrupt):
            run_import(
                self.config,
                projects=[self.TEST_WING],
                summarizer_mode="none",
                on_before_session_step=crash_on_third_norm,
            )

        with ArchiveDB(self.config.db_path) as db:
            partial_count = len(db.query_sessions(statuses=["normalized"]))
        self.assertEqual(partial_count, 2)

        # Resume normalization -> finishes remaining 3 without redoing first 2
        res_resume = run_import(self.config, projects=[self.TEST_WING], summarizer_mode="none")
        self.assertEqual(res_resume["counts"]["normalized_new"], 3)
        self.assertEqual(res_resume["counts"]["unchanged"], 2)

        # Phase B: prepare worker batches, apply batch 1, prepare again -> skips already-applied!
        bdir1 = self.tmp / "batches1"
        prep1 = prepare_batches(self.config, out_dir=bdir1, projects=[self.TEST_WING], batch_size=2)
        self.assertEqual(prep1["pending_sessions"], 5)
        self.assertEqual(len(prep1["batch_files"]), 3)

        # Summarize only first batch file (2 items)
        b1_items = json.loads(Path(prep1["batch_files"][0]).read_text(encoding="utf-8"))
        b1_results = [
            {
                "session_key": it["session_key"],
                "suggested_title": None if it["source_title"] else f"عنوان مولد {i}",
                "summary": "المطلوب: اختبار. المنفّذ والمؤكّد: نجح الاستكمال.",
                "outcomes": ["نتيجة اختبارية"],
                "decisions": [],
                "open_items": [],
                "source_turns": [str(it["excerpts"][0]["turn"])],
            }
            for i, it in enumerate(b1_items, start=1)
        ]
        res_file1 = bdir1 / "result-1.json"
        res_file1.write_text(json.dumps(b1_results, ensure_ascii=False), encoding="utf-8")
        applied1 = apply_summaries(self.config, result_files=[res_file1], publish=False)
        self.assertEqual(applied1["applied_count"], 2)

        # Prepare batches again -> MUST only include the remaining 3 pending sessions!
        bdir2 = self.tmp / "batches2"
        prep2 = prepare_batches(self.config, out_dir=bdir2, projects=[self.TEST_WING], batch_size=2)
        self.assertEqual(prep2["pending_sessions"], 3)

        # Apply remaining 3 summaries
        rem_items = [it for f in prep2["batch_files"] for it in json.loads(Path(f).read_text(encoding="utf-8"))]
        rem_results = [
            {
                "session_key": it["session_key"],
                "suggested_title": None if it["source_title"] else f"عنوان متبقي {i}",
                "summary": "المطلوب: استكمال الدفعة. المنفّذ: تم بنجاح.",
                "outcomes": [],
                "decisions": [],
                "open_items": [],
                "source_turns": [str(it["excerpts"][0]["turn"])],
            }
            for i, it in enumerate(rem_items, start=1)
        ]
        res_file2 = bdir2 / "result-rem.json"
        res_file2.write_text(json.dumps(rem_results, ensure_ascii=False), encoding="utf-8")
        applied2 = apply_summaries(self.config, result_files=[res_file2], publish=False)
        self.assertEqual(applied2["applied_count"], 3)

        # Phase C: CRASH RIGHT AFTER remote mempalace_add_drawer succeeds (before SQLite stores drawer_id!)
        crashed_key = ""

        def crash_after_first_remote_add(stage: str, skey: str) -> None:
            nonlocal crashed_key
            if stage == "publish_after_remote_add" and not crashed_key:
                crashed_key = skey
                raise SimulatedInterrupt("network drop after remote add before sqlite commit")

        with self.assertRaises(SimulatedInterrupt):
            run_publish(
                self.config,
                projects=[self.TEST_WING],
                on_before_step=crash_after_first_remote_add,
            )

        with ArchiveDB(self.config.db_path) as db:
            crashed_row = db.get_session(crashed_key)
        assert crashed_row is not None
        self.assertEqual(crashed_row["status"], "publish_pending")
        self.assertEqual(crashed_row["drawer_id"], "")
        # Remote server ALREADY has 1 drawer!
        self.assertEqual(self.mp.list_drawers(wing=self.TEST_WING, room="sessions", limit=100)["total"], 1)

        # Resume publish -> MUST reconcile crashed_key by session_key and add only remaining 4 (total = 5, ZERO dupes!)
        pub_res = run_publish(self.config, projects=[self.TEST_WING])
        self.assertEqual(pub_res["reconciled"], 1)
        self.assertEqual(pub_res["added"], 4)
        self.assertEqual(pub_res["failed"], 0)
        self.assertEqual(self.mp.list_drawers(wing=self.TEST_WING, room="sessions", limit=100)["total"], 5)

        with ArchiveDB(self.config.db_path) as db:
            final_rows = db.query_sessions(statuses=["indexed"])
        self.assertEqual(len(final_rows), 5)

    def _seed_graph_fixtures(self) -> tuple[Path, str, str]:
        """Populate archive DB + summary decision + pilot.sqlite + temporal KG (active & expired triples)."""
        run_import(self.config, projects=[self.TEST_WING], summarizer_mode="test-mock", publish=False)

        ag_key = f"antigravity_{self.ids['ag_full']}"
        with ArchiveDB(self.config.db_path) as db:
            row = db.get_session(ag_key)
        assert row is not None
        # Add a concrete structured decision into summary.json and a raw sentinel into transcript.json
        sjson = Path(row["summary_json_ref"])
        sobj = json.loads(sjson.read_text(encoding="utf-8"))
        sobj["decisions"] = [
            {
                "decision": "اعتماد SQLite للقراءة فقط في مستكشف الذاكرة",
                "reason": "حماية قواعد البيانات الأصلية من أي تعديل عرضي",
                "source_turns": ["1", "2"],
            }
        ]
        sjson.write_text(json.dumps(sobj, ensure_ascii=False, indent=2), encoding="utf-8")

        raw_sentinel = "RAW_PRIVATE_TRANSCRIPT_SENTINEL_NEVER_EXPORT_999"
        tpath = Path(row["transcript_ref"])
        turns = json.loads(tpath.read_text(encoding="utf-8"))
        turns.append({"role": "user", "text": raw_sentinel, "time": "2026-12-01T09:05:00Z"})
        tpath.write_text(json.dumps(turns, ensure_ascii=False), encoding="utf-8")

        # Seed pilot.sqlite for --include-pilot verification
        pilot_dir = self.archive_root / "pilot" / "codex" / "88888888-8888-4888-8888-888888888888"
        pilot_dir.mkdir(parents=True, exist_ok=True)
        pilot_t = pilot_dir / "transcript.json"
        pilot_t.write_text(json.dumps([{"role": "user", "text": "pilot turn", "time": "2026-06-01T00:00:00Z"}]), encoding="utf-8")
        pilot_db = self.archive_root / "pilot.sqlite"
        pcon = sqlite3.connect(str(pilot_db))
        pcon.execute(
            "CREATE TABLE sessions (session_key TEXT PRIMARY KEY, source TEXT, title TEXT, title_source TEXT, "
            "started_at TEXT, last_activity TEXT, project TEXT, summary TEXT, transcript TEXT, drawer_id TEXT)"
        )
        pcon.execute(
            "INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                "codex_88888888-8888-4888-8888-888888888888",
                "codex",
                "Pilot Baseline Session",
                "أصلي",
                "2026-06-01T00:00:00Z",
                "2026-06-01T00:05:00Z",
                self.proj_path,
                "ملخص تجربة العينة المرجعية",
                str(pilot_t),
                "drawer_archive_pilot_sessions_test",
            ),
        )
        pcon.commit()
        pcon.close()

        # Seed synthetic temporal KG with 1 active triple and 1 expired triple
        palace_dir = self.tmp / "palace"
        palace_dir.mkdir(parents=True, exist_ok=True)
        kg_db = palace_dir / "knowledge_graph.sqlite3"
        kcon = sqlite3.connect(str(kg_db))
        kcon.executescript(
            """
            CREATE TABLE entities (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, type TEXT DEFAULT 'unknown',
                properties TEXT DEFAULT '{}', created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE triples (
                id TEXT PRIMARY KEY, subject TEXT NOT NULL, predicate TEXT NOT NULL, object TEXT NOT NULL,
                valid_from TEXT, valid_to TEXT, confidence REAL DEFAULT 1.0,
                source_closet TEXT, source_file TEXT, source_drawer_id TEXT,
                adapter_name TEXT, extracted_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        kcon.execute("INSERT INTO entities VALUES ('ent_app', 'TestApp', 'system', '{}', '2026-10-01 00:00:00')")
        kcon.execute("INSERT INTO entities VALUES ('ent_old_db', 'OldDB', 'store', '{}', '2026-10-01 00:00:00')")
        kcon.execute("INSERT INTO entities VALUES ('ent_new_db', 'MemPalace', 'store', '{}', '2026-12-01 00:00:00')")
        kcon.execute(
            "INSERT INTO triples VALUES ('t_exp', 'ent_app', 'uses_store', 'ent_old_db', '2026-10-01', '2026-11-15', 1.0, NULL, ?, NULL, NULL, '2026-10-01 00:00:00')",
            (self.proj_path,),
        )
        kcon.execute(
            "INSERT INTO triples VALUES ('t_act', 'ent_app', 'uses_store', 'ent_new_db', '2026-11-16', NULL, 1.0, NULL, ?, NULL, NULL, '2026-11-16 00:00:00')",
            (self.proj_path,),
        )
        kcon.commit()
        kcon.close()
        return palace_dir, ag_key, raw_sentinel

    def test_05_graph_payload_kg_decisions_and_pilot(self) -> None:
        palace_dir, ag_key, _ = self._seed_graph_fixtures()
        g_no_pilot = build_graph_payload(
            self.config, include_pilot=False, palace_dir=palace_dir, query_mempalace=False
        )
        kinds = g_no_pilot["counts"]["nodes_by_kind"]
        layers = g_no_pilot["counts"]["edges_by_layer"]
        self.assertEqual(kinds.get("wing"), 1)
        self.assertEqual(kinds.get("session"), 5)
        self.assertEqual(kinds.get("decision"), 1)
        self.assertEqual(kinds.get("entity"), 3)
        self.assertEqual(layers.get("decisions"), 1)
        self.assertEqual(layers.get("kg"), 2)

        # Verify active vs expired temporal KG triples
        kg_edges = {e["id"]: e for e in g_no_pilot["edges"] if e["layer"] == "kg"}
        self.assertTrue(kg_edges["e:kg:t_act"]["active"])
        self.assertIsNone(kg_edges["e:kg:t_act"]["valid_to"])
        self.assertFalse(kg_edges["e:kg:t_exp"]["active"])
        self.assertEqual(kg_edges["e:kg:t_exp"]["valid_to"], "2026-11-15")

        # Verify summary decision carries reason + source_turns
        dec_node = next(n for n in g_no_pilot["nodes"] if n["kind"] == "decision")
        self.assertEqual(dec_node["session_key"], ag_key)
        self.assertEqual(dec_node["source_turns"], ["1", "2"])
        self.assertIn("قواعد البيانات", dec_node["reason"])

        # Verify --include-pilot adds archive_pilot wing + pilot session
        g_with_pilot = build_graph_payload(
            self.config, include_pilot=True, palace_dir=palace_dir, query_mempalace=False
        )
        self.assertEqual(g_with_pilot["counts"]["nodes_by_kind"].get("wing"), 2)
        self.assertEqual(g_with_pilot["counts"]["nodes_by_kind"].get("session"), 6)
        self.assertIn("archive_pilot", [w["wing"] for w in g_with_pilot["wings"]])

    def test_06_offline_export_graph_self_contained_and_no_transcript_leak(self) -> None:
        palace_dir, ag_key, raw_sentinel = self._seed_graph_fixtures()
        out_html = self.archive_root / "exported-graph.html"
        res = export_graph_html(
            self.config,
            output_path=out_html,
            include_pilot=True,
            default_skin="astrolabe",
            default_layout="timeline",
            palace_dir=palace_dir,
            query_mempalace=False,
        )
        self.assertTrue(out_html.is_file())
        html = out_html.read_text(encoding="utf-8")

        # 1. Zero external CDN URLs (<script src="http...>, <link href="http...>, @import url(http...))
        self.assertIsNone(re.search(r"<(?:script|link)\b[^>]+https?://", html, re.I))
        self.assertNotIn("cdn.", html.lower())
        self.assertNotIn("gstatic.com", html.lower())
        self.assertNotIn("fonts.googleapis.com", html.lower())

        # 2. Raw transcript content MUST NEVER leak into static offline HTML
        self.assertNotIn(raw_sentinel, html)

        # 3. Embedded JSON payloads parse cleanly
        m_boot = re.search(r'<script id="boot-config" type="application/json">(.*?)</script>', html, re.S)
        m_data = re.search(r'<script id="graph-data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(m_boot)
        self.assertIsNotNone(m_data)
        boot = json.loads(m_boot.group(1))
        data = json.loads(m_data.group(1))
        self.assertEqual(boot["mode"], "offline")
        self.assertEqual(boot["defaultSkin"], "astrolabe")
        self.assertEqual(boot["defaultLayout"], "timeline")
        self.assertEqual(data["counts"]["nodes"], res["counts"]["nodes"])
        self.assertTrue(any(n.get("session_key") == ag_key for n in data["nodes"]))

        # 4. New interactive controls, 6th layout ("orbital" / Solar Rings), and 6 UX upgrades present
        for expected_token in (
            'id="project-pills"',
            'id="btn-move"',
            'data-layout="orbital"',
            'data-skin="dendrites"',
            'data-layout="dendrites"',
            'data-skin="obsidian"',
            'data-layout="dandelion"',
            'id="search-dropdown"',
            'id="btn-recent"',
            'id="recent-panel"',
            'id="btn-jump-latest"',
            'id="btn-open-items"',
            'id="btn-export-png"',
            'id="btn-dock-toggle"',
            'id="btn-pan"',
            'id="btn-fit"',
            'id="btn-tune"',
            'id="tune-panel"',
            'id="btn-rearrange"',
            'id="tune-order"',
            'id="tune-geometry"',
            'id="tune-speed"',
            'id="tune-spread"',
            'id="btn-entities"',
            'id="btn-labels"',
            'id="btn-docs"',
            'id="date-from"',
            'id="date-to"',
            'id="time-from-slider"',
            'id="dual-range-fill"',
            'data-date-preset="7"',
            'id="sync-engine"',
            'id="sync-agy-model"',
            'id="sync-scan-stores"',
            'id="insp-copy-brief"',
            'z-index: 9500',
            'memory_graph_state_v1',
            'Semantic Links',
        ):
            self.assertIn(expected_token, html)

        # 5. Companion bilingual offline Visual Docs HTML is exported & 100% zero-CDN
        docs_out = Path(res["docs_output"])
        self.assertTrue(docs_out.is_file())
        docs_html = docs_out.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"<(?:script|link)\b[^>]+https?://", docs_html, re.I))
        self.assertNotIn("cdn.", docs_html.lower())
        self.assertNotIn("gstatic.com", docs_html.lower())
        self.assertNotIn("fonts.googleapis.com", docs_html.lower())
        self.assertNotIn(raw_sentinel, docs_html)
        self.assertIn("Visual Guide", docs_html)
        self.assertIn("الدليل المرئي", docs_html)
        self.assertIn("exported-graph.html", docs_html)
        out_orbital = self.archive_root / "exported-orbital.html"
        export_graph_html(
            self.config,
            output_path=out_orbital,
            include_pilot=False,
            default_skin="nebula",
            default_layout="orbital",
            palace_dir=palace_dir,
            query_mempalace=False,
        )
        html_orb = out_orbital.read_text(encoding="utf-8")
        m_boot_orb = re.search(r'<script id="boot-config" type="application/json">(.*?)</script>', html_orb, re.S)
        self.assertIsNotNone(m_boot_orb)
        self.assertEqual(json.loads(m_boot_orb.group(1))["defaultLayout"], "orbital")
        self.assertNotIn(raw_sentinel, html_orb)

        out_dend = self.archive_root / "exported-dendrites.html"
        export_graph_html(
            self.config,
            output_path=out_dend,
            include_pilot=False,
            default_skin="dendrites",
            default_layout="dendrites",
            palace_dir=palace_dir,
            query_mempalace=False,
        )
        html_dend = out_dend.read_text(encoding="utf-8")
        m_boot_dend = re.search(r'<script id="boot-config" type="application/json">(.*?)</script>', html_dend, re.S)
        self.assertIsNotNone(m_boot_dend)
        boot_dend = json.loads(m_boot_dend.group(1))
        self.assertEqual(boot_dend["defaultSkin"], "dendrites")
        self.assertEqual(boot_dend["defaultLayout"], "dendrites")
        self.assertNotIn(raw_sentinel, html_dend)

    def test_07_serve_graph_http_endpoints_and_security(self) -> None:
        palace_dir, ag_key, raw_sentinel = self._seed_graph_fixtures()

        # Non-loopback host MUST be rejected
        with self.assertRaises(ValueError):
            create_graph_server(self.config, host="0.0.0.0", port=0, palace_dir=palace_dir, query_mempalace=False)

        # Insert an outside-archive row to verify path containment rejection (403)
        outside_file = self.tmp / "outside_secret.json"
        outside_file.write_text('[{"role":"user","text":"outside"}]', encoding="utf-8")
        with ArchiveDB(self.config.db_path) as db:
            db.upsert_session(
                {
                    "session_key": "codex_99999999-9999-4999-8999-999999999999",
                    "source": "codex",
                    "source_session_id": "99999999-9999-4999-8999-999999999999",
                    "project_id": self.TEST_WING,
                    "wing": self.TEST_WING,
                    "project_status": "mapped",
                    "title": "Outside Ref Test",
                    "transcript_ref": str(outside_file),
                    "status": "normalized",
                }
            )

        server = create_graph_server(
            self.config,
            host="127.0.0.1",
            port=0,
            include_pilot=True,
            palace_dir=palace_dir,
            query_mempalace=False,
        )
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"

        try:
            # GET / serves live HTML
            with urlopen(f"{base}/", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                page = resp.read().decode("utf-8")
                self.assertIn('"mode":"live"', page)
                self.assertIn('id="btn-docs"', page)
                self.assertNotIn(raw_sentinel, page)

            # GET /docs serves bilingual (English + Arabic) zero-CDN visual documentation
            with urlopen(f"{base}/docs", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                dpage = resp.read().decode("utf-8")
                self.assertIsNone(re.search(r"<(?:script|link)\b[^>]+https?://", dpage, re.I))
                self.assertNotIn("cdn.", dpage.lower())
                self.assertIn("Visual Guide", dpage)
                self.assertIn("الدليل المرئي", dpage)
                self.assertNotIn(raw_sentinel, dpage)

            # Optional local-only /showcase endpoint (present locally, omitted in public repo)
            from archiver.graph_server import render_showcase_html
            if render_showcase_html is not None:
                with urlopen(f"{base}/showcase", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    sc_html = resp.read().decode("utf-8")
                    self.assertIsNone(re.search(r"<(?:script|link)\b[^>]+https?://", sc_html, re.I))
                    self.assertNotIn("cdn.", sc_html.lower())
                    self.assertNotIn(raw_sentinel, sc_html)

            # GET /api/graph returns full JSON snapshot
            with urlopen(f"{base}/api/graph", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                gdata = json.loads(resp.read().decode("utf-8"))
                self.assertGreaterEqual(gdata["counts"]["nodes"], 10)
                self.assertGreaterEqual(gdata["counts"]["edges"], 7)

            # GET /api/search?q=... returns scored matches for Arabic & English queries with honest score fields
            q_ar = quote("SQLite للقراءة فقط")
            with urlopen(f"{base}/api/search?q={q_ar}&mode=local", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                sdata = json.loads(resp.read().decode("utf-8"))
                self.assertGreaterEqual(sdata["count"], 1)
                self.assertTrue(any(m["kind"] == "decision" for m in sdata["matches"]))
                self.assertIn("local_score", sdata["matches"][0])
                self.assertIn("semantic_score", sdata["matches"][0])

            # GET /api/transcript with valid key + turn range
            with urlopen(f"{base}/api/transcript?key={quote(ag_key)}&turns=1-3", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                tdata = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(tdata["session_key"], ag_key)
                self.assertEqual(tdata["returned_turns"], 3)
                self.assertEqual(tdata["turns"][2]["text"], raw_sentinel)

            # Unknown key -> 404
            with self.assertRaises(HTTPError) as ctx_404:
                urlopen(f"{base}/api/transcript?key=codex_00000000-0000-4000-8000-000000000000", timeout=5)
            self.assertEqual(ctx_404.exception.code, 404)

            # Path traversal key -> 400
            with self.assertRaises(HTTPError) as ctx_400:
                urlopen(f"{base}/api/transcript?key={quote('../../windows/win.ini')}", timeout=5)
            self.assertEqual(ctx_400.exception.code, 400)

            # Transcript path pointing outside archive_root -> 403
            with self.assertRaises(HTTPError) as ctx_403:
                urlopen(f"{base}/api/transcript?key=codex_99999999-9999-4999-8999-999999999999", timeout=5)
            self.assertEqual(ctx_403.exception.code, 403)

            # POST rejected (read-only server -> 405)
            req_post = Request(f"{base}/api/graph", data=b"{}", method="POST")
            with self.assertRaises(HTTPError) as ctx_405:
                urlopen(req_post, timeout=5)
            self.assertEqual(ctx_405.exception.code, 405)

            req_sync_ro = Request(f"{base}/api/sync", data=b"{}", method="POST")
            with self.assertRaises(HTTPError) as ctx_405_sync:
                urlopen(req_sync_ro, timeout=5)
            self.assertEqual(ctx_405_sync.exception.code, 405)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)

        # Opt-in allow_sync=True server: POST /api/graph stays 405, POST /api/sync enforces X-Sync-Token CSRF protection
        sync_server = create_graph_server(
            self.config,
            host="127.0.0.1",
            port=0,
            include_pilot=False,
            palace_dir=palace_dir,
            query_mempalace=False,
            allow_sync=True,
        )
        sync_port = sync_server.server_address[1]
        sync_thread = threading.Thread(target=sync_server.serve_forever, daemon=True)
        sync_thread.start()
        sbase = f"http://127.0.0.1:{sync_port}"
        try:
            with urlopen(f"{sbase}/", timeout=5) as resp:
                spage = resp.read().decode("utf-8")
                self.assertIn('id="btn-sync"', spage)
                m_boot = re.search(r'<script id="boot-config" type="application/json">(.*?)</script>', spage, re.S)
                self.assertIsNotNone(m_boot)
                sboot = json.loads(m_boot.group(1))
                self.assertTrue(sboot["syncEnabled"])
                token = sboot["syncToken"]
                self.assertTrue(len(token) >= 16)

            # POST /api/graph STILL 405
            with self.assertRaises(HTTPError) as ctx_graph_405:
                urlopen(Request(f"{sbase}/api/graph", data=b"{}", method="POST"), timeout=5)
            self.assertEqual(ctx_graph_405.exception.code, 405)

            # POST /api/sync without valid CSRF token -> 403
            with self.assertRaises(HTTPError) as ctx_403_no_tok:
                urlopen(Request(f"{sbase}/api/sync", data=b"{}", method="POST"), timeout=5)
            self.assertEqual(ctx_403_no_tok.exception.code, 403)

            # POST /api/sync with valid X-Sync-Token -> 200 JSON summary
            req_ok = Request(
                f"{sbase}/api/sync",
                data=b'{"scan_stores":false}',
                method="POST",
                headers={"Content-Type": "application/json", "X-Sync-Token": token},
            )
            with urlopen(req_ok, timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                sync_data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(sync_data["ok"])
                self.assertEqual(sync_data["total_sessions"], 6)

            # POST /api/sync with async_job=true -> 202 Accepted + GET /api/sync/status completes cleanly
            req_async = Request(
                f"{sbase}/api/sync",
                data=b'{"scan_stores":false,"summarizer":"none","async_job":true}',
                method="POST",
                headers={"Content-Type": "application/json", "X-Sync-Token": token},
            )
            with urlopen(req_async, timeout=10) as resp:
                self.assertEqual(resp.status, 202)
                started_data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(started_data["ok"])
                self.assertTrue(started_data["started"])
                job_id = started_data["job_id"]
            st_final = None
            for _ in range(40):
                with urlopen(f"{sbase}/api/sync/status", timeout=5) as sresp:
                    self.assertEqual(sresp.status, 200)
                    st = json.loads(sresp.read().decode("utf-8"))
                    if st.get("job_id") == job_id and not st.get("running"):
                        st_final = st
                        break
                time.sleep(0.05)
            self.assertIsNotNone(st_final)
            assert st_final is not None
            self.assertEqual(st_final["stage"], "done")
            self.assertTrue(st_final["result"]["ok"])
        finally:
            sync_server.shutdown()
            sync_server.server_close()
            sync_thread.join(timeout=3)

    def test_08_kg_sync_deterministic_and_idempotent(self) -> None:
        palace_dir, ag_key, _ = self._seed_graph_fixtures()
        with ArchiveDB(self.config.db_path) as db:
            row = db.get_session(ag_key)
        assert row is not None
        sjson = Path(row["summary_json_ref"])
        sobj = json.loads(sjson.read_text(encoding="utf-8"))
        sobj["summary"] = "المطلوب: بناء مستكشف بـ Python وSQLite بدلاً من PostgreSQL. المنفّذ والمؤكّد: تم بنجاح."
        sjson.write_text(json.dumps(sobj, ensure_ascii=False, indent=2), encoding="utf-8")

        class _FakeKGClient:
            url = "http://127.0.0.1:0/mcp"

            def __init__(self) -> None:
                self.triples: list[dict] = []
                self.tunnels: list[dict] = []

            def status(self) -> dict:
                return {"ok": True}

            def list_drawers(self, **_: object) -> dict:
                return {"drawers": [], "total": 0}

            def list_tunnels(self, **_: object) -> list[dict]:
                return list(self.tunnels)

            def kg_query(self, *, entity: str, **_: object) -> dict:
                facts = [t for t in self.triples if t["subject"].lower() == entity.lower()]
                return {"facts": facts}

            def kg_add(self, *, subject: str, predicate: str, obj: str, **kw: object) -> dict:
                self.triples.append({"subject": subject, "predicate": predicate, "object": obj, **kw})
                return {"success": True}

            def create_tunnel(self, **kw: object) -> dict:
                self.tunnels.append(dict(kw))
                return {"success": True}

        fake_mp = _FakeKGClient()
        dry = sync_knowledge_graph(self.config, dry_run=True, palace_dir=palace_dir, client=fake_mp)  # type: ignore[arg-type]
        self.assertTrue(dry["dry_run"])
        self.assertGreaterEqual(dry["triples_planned"], 3)
        self.assertEqual(dry["triples_added"], 0)
        self.assertIn("Python", dry["entities_discovered"])
        self.assertIn("SQLite", dry["entities_discovered"])
        self.assertNotIn("PostgreSQL", dry["entities_discovered"])  # negated ("بدلاً من PostgreSQL")

        run1 = sync_knowledge_graph(self.config, dry_run=False, palace_dir=palace_dir, client=fake_mp)  # type: ignore[arg-type]
        self.assertEqual(run1["triples_added"], dry["triples_planned"])
        self.assertEqual(run1["triples_skipped_existing"], 0)

        run2 = sync_knowledge_graph(self.config, dry_run=False, palace_dir=palace_dir, client=fake_mp)  # type: ignore[arg-type]
        self.assertEqual(run2["triples_added"], 0)
        self.assertEqual(run2["triples_skipped_existing"], run1["triples_added"])

    def test_09_auto_summarizer_agy_priority_and_gemini_fallback(self) -> None:
        from unittest.mock import patch
        from archiver.sync_ops import run_sync

        # Import sessions with summarizer="none" so they land in status="normalized"
        imp = run_import(
            self.config,
            projects=[self.TEST_WING],
            summarizer_mode="none",
            publish=False,
        )
        self.assertGreaterEqual(imp["counts"]["normalized_new"], 3)

        with ArchiveDB(self.config.db_path) as db:
            pending_rows = db.query_sessions(statuses=["normalized"], include_subagents=True)
        self.assertGreaterEqual(len(pending_rows), 3)
        k1 = pending_rows[0]["session_key"]
        k2 = pending_rows[1]["session_key"]
        k3 = pending_rows[2]["session_key"]

        def _fake_summary_dict(skey: str, tag: str) -> dict:
            return {
                "session_key": skey,
                "suggested_title": None,
                "summary": f"ملخص تجريبي ({tag}): تم تنفيذ الاختبار والتحقق منه بنجاح.",
                "outcomes": [f"اكتمل اختبار {tag}."],
                "decisions": [],
                "open_items": [],
                "source_turns": ["1"],
            }

        # 1. Priority 1: agy (gemini-4-hydrogen-medium) succeeds -> Gemini API must NOT be called
        with patch("archiver.summarizer._agy_print_json", return_value=_fake_summary_dict(k1, "agy-hydrogen")) as m_agy, \
             patch("archiver.summarizer._gemini_api_chat_json") as m_gem:
            res1 = run_sync(
                self.config,
                projects=[self.TEST_WING],
                scan_stores=False,
                summarizer="auto",
                max_summarize=1,
                publish=False,
                sync_kg=False,
                query_mempalace=False,
            )
            self.assertEqual(m_agy.call_count, 1)
            self.assertEqual(m_gem.call_count, 0)
            self.assertEqual(res1["summarize"]["succeeded"], 1)
            self.assertEqual(res1["summarize"]["via_agy"], 1)
            self.assertEqual(res1["summarize"]["via_gemini_api"], 0)
            self.assertEqual(res1["summarize"]["fallback_count"], 0)

        with ArchiveDB(self.config.db_path) as db:
            r1 = db.get_session(k1)
        assert r1 is not None
        self.assertEqual(r1["status"], "summary_ready")
        self.assertEqual(r1["summarizer_mode"], "agy")
        self.assertEqual(r1["summarizer_model"], "gemini-4-hydrogen-medium")

        # 2. Priority 2 fallback: agy raises error -> auto seamlessly falls back to Gemini API (gemini-flash-lite-latest)
        with patch("archiver.summarizer._agy_print_json", side_effect=RuntimeError("agy quota exceeded")) as m_agy2, \
             patch("archiver.summarizer._gemini_api_chat_json", return_value=_fake_summary_dict(k2, "gemini-fallback")) as m_gem2:
            res2 = run_sync(
                self.config,
                projects=[self.TEST_WING],
                scan_stores=False,
                summarizer="auto",
                max_summarize=1,
                gemini_api_key="test-key-only",
                publish=False,
                sync_kg=False,
                query_mempalace=False,
            )
            self.assertEqual(m_agy2.call_count, 1)
            self.assertEqual(m_gem2.call_count, 1)
            self.assertEqual(res2["summarize"]["succeeded"], 1)
            self.assertEqual(res2["summarize"]["via_agy"], 0)
            self.assertEqual(res2["summarize"]["via_gemini_api"], 1)
            self.assertEqual(res2["summarize"]["fallback_count"], 1)
            self.assertTrue(any("fallback" in w.lower() for w in res2["warnings"]))

        with ArchiveDB(self.config.db_path) as db:
            r2 = db.get_session(k2)
        assert r2 is not None
        self.assertEqual(r2["status"], "summary_ready")
        self.assertEqual(r2["summarizer_mode"], "gemini-api")
        self.assertEqual(r2["summarizer_model"], "gemini-flash-lite-latest")

        # 3. Strict agy-only mode: agy fails -> does NOT call Gemini API and marks failed cleanly
        with patch("archiver.summarizer._agy_print_json", side_effect=RuntimeError("agy offline")) as m_agy3, \
             patch("archiver.summarizer._gemini_api_chat_json") as m_gem3:
            res3 = run_sync(
                self.config,
                projects=[self.TEST_WING],
                scan_stores=False,
                summarizer="agy",
                max_summarize=1,
                publish=False,
                sync_kg=False,
                query_mempalace=False,
            )
            self.assertEqual(m_agy3.call_count, 1)
            self.assertEqual(m_gem3.call_count, 0)
            self.assertEqual(res3["summarize"]["failed"], 1)

        with ArchiveDB(self.config.db_path) as db:
            r3 = db.get_session(k3)
        assert r3 is not None
        self.assertEqual(r3["status"], "failed")

    def test_10_server_host_check_sync_lock_and_orbit_route(self) -> None:
        import http.client

        palace_dir, _ag_key, raw_sentinel = self._seed_graph_fixtures()
        server = create_graph_server(
            self.config,
            host="127.0.0.1",
            port=0,
            palace_dir=palace_dir,
            query_mempalace=False,
            allow_sync=True,
        )
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def _raw(method: str, path: str, headers: dict[str, str], body: bytes = b"") -> tuple[int, bytes]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                conn.putrequest(method, path, skip_host="Host" in headers, skip_accept_encoding=True)
                for k, v in headers.items():
                    conn.putheader(k, v)
                conn.endheaders(body or None)
                resp = conn.getresponse()
                return resp.status, resp.read()
            finally:
                conn.close()

        try:
            # DNS rebinding: a foreign Host header is refused on every route; loopback names are served
            for path in ("/", "/api/graph", "/orbit", "/api/sync/status"):
                status, _ = _raw("GET", path, {"Host": f"evil.example:{port}"})
                self.assertEqual(status, 403, path)
            for host in (f"127.0.0.1:{port}", f"localhost:{port}", f"[::1]:{port}", f"LOCALHOST:{port}", "127.0.0.1"):
                status, _ = _raw("GET", "/api/graph", {"Host": host})
                self.assertEqual(status, 200, host)
            # Malformed Host headers that merely contain a loopback name are refused too
            for host in ("[::1]junk", "localhost:abc", "127.0.0.1:", "::1", f"127.0.0.1:{port}:1",
                         "localhost.evil.example", "[::1", "127.0.0.1 evil.example"):
                status, _ = _raw("GET", "/api/graph", {"Host": host})
                self.assertEqual(status, 403, host)

            status, body = _raw("GET", "/", {"Host": f"127.0.0.1:{port}"})
            self.assertEqual(status, 200)
            page = body.decode("utf-8")
            token_m = re.search(r'"syncToken":"([^"]+)"', page)
            assert token_m is not None
            token = token_m.group(1)
            # Embedded JSON never carries a raw "<" (so "<!--" + "<script" cannot break the page)
            for blob in re.findall(r'<script id="(?:boot-config|graph-data)" type="application/json">(.*?)</script>', page, re.S):
                self.assertNotIn("<", blob)
                json.loads(blob)
            self.assertIn('id="btn-orbit"', page)

            # A malformed request is rejected BEFORE the sync lock is taken: no 409 lock-out afterwards.
            # An oversized body is refused (413), never silently ignored in favour of default settings.
            post_h = {"Host": f"127.0.0.1:{port}", "X-Sync-Token": token}
            for _ in range(2):
                for cl, body, want in (
                    ("abc", b"", 400),
                    ("-5", b"", 400),
                    ("9000", b"x" * 9000, 413),
                    ("8", b"not json", 400),
                    ("3", b"[1]", 400),
                    ("4", b"\xff\xfe{}", 400),
                    ("1200", b"[" * 1200, 400),
                ):
                    status, _ = _raw("POST", "/api/sync", {**post_h, "Content-Length": cl}, body)
                    self.assertEqual(status, want, (cl, body[:12]))
                # A chunked body has no Content-Length: refused (411), never run on default settings
                status, _ = _raw("POST", "/api/sync", {**post_h, "Transfer-Encoding": "chunked"}, b"2\r\n{}\r\n0\r\n\r\n")
                self.assertEqual(status, 411)
            status, body = _raw("GET", "/api/sync/status", {"Host": f"127.0.0.1:{port}"})
            self.assertEqual(status, 200)
            self.assertFalse(json.loads(body)["running"])

            # /orbit: self-contained, real data only, no transcript text, no sync token
            status, body = _raw("GET", "/orbit", {"Host": f"127.0.0.1:{port}"})
            self.assertEqual(status, 200)
            orbit = body.decode("utf-8")
            self.assertIsNone(re.search(r"<(?:script|link)\b[^>]+https?://", orbit, re.I))
            self.assertNotIn(raw_sentinel, orbit)
            self.assertNotIn(token, orbit)
            self.assertNotIn("__ORBIT_DATA__", orbit)
            self.assertNotIn("makeDemo", orbit)
            self.assertNotIn("abstractSats", orbit)
            data_m = re.search(r'<script id="orbit-data" type="application/json">(.*?)</script>', orbit, re.S)
            assert data_m is not None
            self.assertNotIn("<", data_m.group(1))
            odata = json.loads(data_m.group(1))
            kinds = {n["kind"] for n in odata["nodes"]}
            self.assertIn("wing", kinds)
            self.assertIn("session", kinds)
            self.assertTrue(kinds <= {"wing", "session", "decision", "handoff", "entity"})
            ids = {n["id"] for n in odata["nodes"]}
            self.assertTrue(all(e["s"] in ids and e["t"] in ids for e in odata["edges"]))
            self.assertFalse(any("summary" in n or "excerpts" in n for n in odata["nodes"]))
        finally:
            server.shutdown()
            server.server_close()

    def test_11_safe_embed_and_agy_command_line_budget(self) -> None:
        from unittest.mock import patch
        from archiver.graph_ui import _safe_embed_json
        from archiver import summarizer as sm

        tricky = {"label": "<!--<script>alert(1)</script> & \u2028"}
        embedded = _safe_embed_json(tricky)
        for ch in ("<", ">", "&", "\u2028"):
            self.assertNotIn(ch, embedded)
        self.assertEqual(json.loads(embedded), tricky)

        # An over-cap prompt is refused before agy is ever launched (callers split long sessions first)
        with patch.object(sm, "resolve_agy_binary", return_value="C:/fake/agy.exe"), patch.object(sm.subprocess, "Popen") as m_popen:
            with self.assertRaises(sm.AgyPromptTooLongError) as ctx:
                sm._agy_print_json(prompt="x" * (sm.AGY_MAX_PROMPT_CHARS + 1), schema_obj={"type": "object"})
            m_popen.assert_not_called()
        self.assertTrue(sm.is_agy_prompt_too_long(str(ctx.exception)))
        self.assertFalse(sm.is_agy_prompt_too_long("agy quota exceeded"))

        # Batches are packed by the size of each session's full (every-turn) item
        row = {"session_key": "codex_x", "source": "codex", "source_title": "t"}
        big_turns = [{"role": "user" if i % 2 == 0 else "assistant", "text": ("word " * 700), "time": "2026-12-01T00:00:00Z"} for i in range(40)]
        small_turns = [{"role": "user", "text": "hi there", "time": "2026-12-01T00:00:00Z"}]
        batches = sm.pack_agy_batches([(row, big_turns)] * 5 + [(row, small_turns)] * 3, max_items=5)
        self.assertGreater(len(batches), 2)
        for batch in batches:
            self.assertLessEqual(len(batch), 5)
            size = sum(len(json.dumps(sm._agy_full_item(r, t)[0], ensure_ascii=False, indent=2)) for r, t in batch)
            if len(batch) > 1:
                self.assertLessEqual(size, sm.AGY_BATCH_PROMPT_BUDGET)

    def test_12_failed_sessions_only_retried_on_request(self) -> None:
        from unittest.mock import patch
        from archiver.sync_ops import run_sync

        run_import(self.config, projects=[self.TEST_WING], summarizer_mode="none", publish=False)
        with ArchiveDB(self.config.db_path) as db:
            pending = db.query_sessions(statuses=["normalized"], include_subagents=True)
            self.assertGreaterEqual(len(pending), 3)
            for row in pending:
                db.update_fields(row["session_key"], status="failed", last_error="earlier failure")

        common = dict(projects=[self.TEST_WING], scan_stores=False, summarizer="gemini-api", gemini_api_key="test-key-only",
                      max_summarize=10, publish=False, sync_kg=False, query_mempalace=False)
        with patch("archiver.summarizer._gemini_api_chat_json", side_effect=RuntimeError("still failing")) as m_gem:
            res = run_sync(self.config, **common)
            self.assertEqual(res["summarize"]["pending_found"], 0)
            self.assertEqual(m_gem.call_count, 0)
            res_retry = run_sync(self.config, retry_failed=True, **common)
            self.assertGreaterEqual(res_retry["summarize"]["pending_found"], 3)
            self.assertGreaterEqual(m_gem.call_count, 3)

    def test_13_install_rules_never_treats_options_as_files(self) -> None:
        import subprocess

        script = ARCHIVE_DIR.parent / "memory-kit" / "install_rules.py"
        work = self.tmp / "rules"
        work.mkdir()
        res = subprocess.run([sys.executable, str(script), "--help"], cwd=work, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0)
        self.assertIn("usage", res.stdout)
        res_bad = subprocess.run([sys.executable, str(script), "--force", "x.md"], cwd=work, capture_output=True, text=True)
        self.assertEqual(res_bad.returncode, 2)
        self.assertEqual(list(work.iterdir()), [])
        target = work / "CLAUDE.md"
        res_ok = subprocess.run([sys.executable, str(script), str(target)], cwd=work, capture_output=True, text=True)
        self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
        self.assertIn("shared-agent-memory:start", target.read_text(encoding="utf-8"))

    def test_14_orbit_folds_entities_named_like_a_project(self) -> None:
        """A KG entity with a project's name is drawn once (as the project), and keeps its links."""
        from archiver.graph_orbit import build_orbit_payload

        payload = {
            "nodes": [
                {"id": "wing:latest_nzamy_full", "kind": "wing", "label": "latest_nzamy_full", "wing": "latest_nzamy_full"},
                {"id": "entity:Latest-Nzamy Full", "kind": "entity", "label": "Latest-Nzamy Full", "wing": "latest_nzamy_full"},
                {"id": "entity:python", "kind": "entity", "label": "python", "wing": "latest_nzamy_full"},
                {"id": "entity:arabic", "kind": "entity", "label": "عربي", "wing": "latest_nzamy_full"},
            ],
            "edges": [
                {"source": "wing:latest_nzamy_full", "target": "entity:Latest-Nzamy Full", "relation": "wing_entity"},
                {"source": "entity:Latest-Nzamy Full", "target": "entity:python", "relation": "uses_stack"},
                {"source": "entity:Latest-Nzamy Full", "target": "entity:python", "relation": "uses_stack"},
                {"source": "entity:python", "target": "entity:arabic", "relation": "mentions_entity"},
            ],
        }
        out = build_orbit_payload(payload)
        ids = [n["id"] for n in out["nodes"]]
        self.assertEqual(ids, ["wing:latest_nzamy_full", "entity:python", "entity:arabic"])
        self.assertEqual(
            out["edges"],
            [
                {"s": "wing:latest_nzamy_full", "t": "entity:python", "r": "uses_stack"},
                {"s": "entity:python", "t": "entity:arabic", "r": "mentions_entity"},
            ],
        )

        # The graph cuts an entity's label to 40 characters; the full name is in "title". A long
        # project name must still fold, and so must an Arabic name that differs only in alef form,
        # teh marbuta or tatweel (the Explorer's search treats those as the same word).
        long_name = "a_project_with_a_really_long_folder_name_2026"
        ar_wing = "\u0627\u062f\u0627\u0631\u0629_\u0627\u0644\u0645\u0647\u0627\u0645"      # ادارة_المهام
        ar_entity = "\u0625\u062f\u0627\u0631\u0629 \u0627\u0644\u0645\u0640\u0647\u0627\u0645"  # إدارة المـهام
        out2 = build_orbit_payload({
            "nodes": [
                {"id": f"wing:{long_name}", "kind": "wing", "label": long_name, "wing": long_name},
                {"id": "entity:long", "kind": "entity", "label": long_name[:39] + "\u2026", "title": long_name, "wing": long_name},
                {"id": f"wing:{ar_wing}", "kind": "wing", "label": ar_wing, "wing": ar_wing},
                {"id": "entity:ar", "kind": "entity", "label": ar_entity, "title": ar_entity, "wing": ar_wing},
            ],
            "edges": [],
        })
        self.assertEqual([n["id"] for n in out2["nodes"]], [f"wing:{long_name}", f"wing:{ar_wing}"])


    def test_15_agy_is_stopped_when_it_starts_a_tool(self) -> None:
        """Headless agy runs with tools and no prompts; the summarizer stops it on any tool step."""
        from unittest.mock import patch
        from archiver import summarizer as sm
        from archiver.sync_ops import run_sync

        schema = {"type": "object"}
        ok_summary = {"session_key": "codex_x", "summary": "ok"}

        # 1. A normal run (answer + finish steps) returns the structured output. The prompt goes on stdin,
        #    so a prompt four times the Windows command-line limit reaches agy whole.
        with _fake_agy_binary(self.tmp, "ok", ok_summary) as fake:
            self.assertEqual(sm._agy_print_json(prompt="لخّص " + "x" * 120_000, schema_obj=schema), ok_summary)
            seen = json.loads(fake["log"].read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(seen["prompt_chars"], len("لخّص ") + 120_000)
        self.assertLess(seen["cmdline_chars"], 2_000)

        # 2. A tool step, or any step type we do not know, stops the whole process tree before it can act.
        for mode in ("tool", "unknown"):
            with _fake_agy_binary(self.tmp, mode, ok_summary) as fake:
                t0 = time.monotonic()
                with self.assertRaises(sm.AgyToolAttemptError) as ctx:
                    sm._agy_print_json(prompt="لخّص", schema_obj=schema)
                self.assertLess(time.monotonic() - t0, 8, mode)
                self.assertTrue(sm.is_agy_tool_attempt(str(ctx.exception)), mode)
                time.sleep(3)  # the grandchild would have written by now if it survived
                self.assertFalse(fake["sentinel"].exists(), f"{mode}: a child of agy survived the stop")

        # 3. A failed run is an ordinary error, not a tool attempt; a hung run is killed at the hard timeout.
        with _fake_agy_binary(self.tmp, "error"):
            with self.assertRaises(RuntimeError) as ctx:
                sm._agy_print_json(prompt="لخّص", schema_obj=schema)
            self.assertFalse(sm.is_agy_tool_attempt(str(ctx.exception)))
            self.assertIn("quota exceeded", str(ctx.exception))
        with _fake_agy_binary(self.tmp, "hang"):
            t0 = time.monotonic()
            with self.assertRaises(RuntimeError) as ctx:
                sm._run_agy_stream(["FAKE-AGY"], cwd=str(self.tmp), hard_timeout=2, model="fake")
            self.assertIn("timed out", str(ctx.exception))
            self.assertLess(time.monotonic() - t0, 12)

        # 4. In a sync, only the session that triggered it goes to the Gemini API; agy keeps the rest.
        run_import(self.config, projects=[self.TEST_WING], summarizer_mode="none", publish=False)
        with ArchiveDB(self.config.db_path) as db:
            keys = [r["session_key"] for r in db.query_sessions(statuses=["normalized"], include_subagents=True)]
        self.assertGreaterEqual(len(keys), 3)

        def _summary_for(text: str, tag: str) -> dict:
            key = next(k for k in keys if k in text)
            return {"session_key": key, "suggested_title": None, "summary": f"ملخص تجريبي ({tag}).",
                    "outcomes": [], "decisions": [], "open_items": [], "source_turns": ["1"]}

        agy_calls: list[list[str]] = []

        def _fake_agy(*, prompt, schema_obj, model=sm.DEFAULT_AGY_MODEL, agy_bin=None, timeout=180):
            agy_calls.append([k for k in keys if k in prompt])
            if len(agy_calls) <= 2:  # the 2-session batch, then the first session on its own
                raise sm.AgyToolAttemptError(f"{sm.AGY_TOOL_ATTEMPT_MARKER}: it started 'run_command' while summarizing")
            return _summary_for(prompt, "agy")

        with patch("archiver.summarizer._agy_print_json", side_effect=_fake_agy), \
             patch("archiver.summarizer._gemini_api_chat_json", side_effect=lambda **kw: _summary_for(kw["user_prompt"], "gemini")) as m_gem:
            res = run_sync(self.config, projects=[self.TEST_WING], scan_stores=False, summarizer="auto", max_summarize=2,
                           gemini_api_key="test-key-only", publish=False, sync_kg=False, query_mempalace=False)
        st = res["summarize"]
        self.assertEqual([len(c) for c in agy_calls], [2, 1, 1])
        poisoned, clean = agy_calls[1][0], agy_calls[2][0]
        self.assertEqual(m_gem.call_count, 1)
        self.assertEqual((st["succeeded"], st["via_agy"], st["via_gemini_api"], st["agy_tool_attempts"]), (2, 1, 1, 1))
        self.assertTrue(any(poisoned in w and "tool" in w for w in res["warnings"]), res["warnings"])
        with ArchiveDB(self.config.db_path) as db:
            self.assertEqual(db.get_session(poisoned)["summarizer_mode"], "gemini-api")
            self.assertEqual(db.get_session(clean)["summarizer_mode"], "agy")

        # 5. agy-only mode never falls back: the session is marked failed and the attempt is counted.
        with patch("archiver.summarizer._agy_print_json",
                   side_effect=sm.AgyToolAttemptError(f"{sm.AGY_TOOL_ATTEMPT_MARKER}: it started 'write_to_file'")), \
             patch("archiver.summarizer._gemini_api_chat_json") as m_gem2:
            res2 = run_sync(self.config, projects=[self.TEST_WING], scan_stores=False, summarizer="agy", max_summarize=1,
                            publish=False, sync_kg=False, query_mempalace=False)
        self.assertEqual(m_gem2.call_count, 0)
        self.assertEqual((res2["summarize"]["failed"], res2["summarize"]["agy_tool_attempts"]), (1, 1))

    def test_16_agy_reads_every_turn_and_splits_long_sessions(self) -> None:
        """agy gets every usable turn (not a 24-turn sample); a session over the budget is split, then merged."""
        from unittest.mock import patch
        from archiver import summarizer as sm

        schema = sm.load_schema(self.config.schema_path)
        row = {"session_key": "codex_long", "source": "codex", "source_title": ""}

        def _turns(n: int, width: int) -> list[dict]:
            return [{"role": "user" if i % 2 == 0 else "assistant", "time": "2026-12-01T00:00:00Z",
                     "text": f"MARK{i + 1:04d} " + ("سطر عادي في الجلسة " * width)[:width]} for i in range(n)]

        prompts: list[str] = []

        def _fake_agy(*, prompt, schema_obj, model=sm.DEFAULT_AGY_MODEL, agy_bin=None, timeout=300):
            prompts.append(prompt)
            return {"session_key": "codex_long", "suggested_title": "عنوان", "summary": f"جزء {len(prompts)}",
                    "outcomes": [], "decisions": [], "open_items": [], "source_turns": ["1"]}

        # 1. A 60-turn session fits one call, and that call carries every turn.
        with patch("archiver.summarizer._agy_print_json", side_effect=_fake_agy):
            sm.summarize_with_agy(row, _turns(60, 300), schema=schema)
        self.assertEqual(len(prompts), 1)
        self.assertTrue(all(f"MARK{i:04d}" in prompts[0] for i in range(1, 61)))

        # 2. A session far over the budget is split on turn boundaries: every turn lands in exactly one part,
        #    each call stays under the hard cap, and a final call merges the part summaries.
        prompts.clear()
        n = 420
        with patch("archiver.summarizer._agy_print_json", side_effect=_fake_agy):
            out, _, _ = sm.summarize_with_agy(row, _turns(n, 600), schema=schema)
        parts, merge = prompts[:-1], prompts[-1]
        self.assertGreaterEqual(len(parts), 3)
        for i in range(1, n + 1):
            self.assertEqual(sum(f"MARK{i:04d}" in p for p in parts), 1, i)
        self.assertTrue(all(len(p) <= sm.AGY_MAX_PROMPT_CHARS for p in prompts))
        self.assertIn("part_summaries", merge)
        self.assertNotIn("MARK0001", merge)
        self.assertEqual(out["session_key"], "codex_long")

if __name__ == "__main__":
    unittest.main(verbosity=2)
