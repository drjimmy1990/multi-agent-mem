"""SQLite state tracker for resumable, idempotent session archiving."""
from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .utils import utc_now_iso

SCHEMA_SQL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sessions (
    session_key TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_session_id TEXT NOT NULL,
    project_id TEXT,
    wing TEXT,
    project_status TEXT NOT NULL DEFAULT 'unmapped',
    raw_project TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    title_source TEXT NOT NULL DEFAULT 'fallback',
    source_title TEXT NOT NULL DEFAULT '',
    title_sha256 TEXT NOT NULL DEFAULT '',
    content_sha256 TEXT NOT NULL DEFAULT '',
    summarized_content_sha256 TEXT NOT NULL DEFAULT '',
    started_at TEXT,
    last_activity_at TEXT,
    archived_at TEXT,
    fs_mtime_hint TEXT,
    source_ref TEXT NOT NULL DEFAULT '',
    transcript_ref TEXT NOT NULL DEFAULT '',
    summary_json_ref TEXT NOT NULL DEFAULT '',
    summary_md_ref TEXT NOT NULL DEFAULT '',
    extraction_mode TEXT NOT NULL DEFAULT '',
    is_partial INTEGER NOT NULL DEFAULT 0,
    partial_reason TEXT NOT NULL DEFAULT '',
    is_subagent INTEGER NOT NULL DEFAULT 0,
    parent_session_id TEXT NOT NULL DEFAULT '',
    subagent_count INTEGER NOT NULL DEFAULT 0,
    turn_count INTEGER NOT NULL DEFAULT 0,
    user_turns INTEGER NOT NULL DEFAULT 0,
    assistant_turns INTEGER NOT NULL DEFAULT 0,
    redaction_applied INTEGER NOT NULL DEFAULT 0,
    redaction_notes TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'discovered',
    drawer_id TEXT NOT NULL DEFAULT '',
    published_payload_sha256 TEXT NOT NULL DEFAULT '',
    published_wing TEXT NOT NULL DEFAULT '',
    summary_text TEXT NOT NULL DEFAULT '',
    parser_version TEXT NOT NULL DEFAULT '',
    summary_schema_version TEXT NOT NULL DEFAULT '',
    summarizer_model TEXT NOT NULL DEFAULT '',
    summarizer_mode TEXT NOT NULL DEFAULT '',
    last_error TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    UNIQUE(source, source_session_id)
);

CREATE INDEX IF NOT EXISTS idx_sessions_status ON sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_wing ON sessions(wing);
CREATE INDEX IF NOT EXISTS idx_sessions_source ON sessions(source);
CREATE INDEX IF NOT EXISTS idx_sessions_project ON sessions(project_id);
CREATE INDEX IF NOT EXISTS idx_sessions_activity ON sessions(last_activity_at);

CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    command TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL,
    filters_json TEXT NOT NULL DEFAULT '{}',
    counts_json TEXT NOT NULL DEFAULT '{}',
    report_path TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS exclusions (
    session_key TEXT PRIMARY KEY,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""


class ArchiveDB:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path), timeout=30.0)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA_SQL)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "ArchiveDB":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def is_excluded(self, session_key: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM exclusions WHERE session_key = ?", (session_key,)
        ).fetchone()
        return row is not None

    def add_exclusion(self, session_key: str, reason: str = "owner_requested") -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO exclusions(session_key, reason, created_at) VALUES (?, ?, ?)",
                (session_key, reason, utc_now_iso()),
            )

    def get_session(self, session_key: str) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM sessions WHERE session_key = ?", (session_key,)
        ).fetchone()
        return dict(row) if row else None

    def find_by_id(self, identifier: str) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT * FROM sessions
            WHERE session_key = ? OR source_session_id = ? OR drawer_id = ?
            ORDER BY last_activity_at DESC
            """,
            (identifier, identifier, identifier),
        ).fetchall()
        if rows:
            return [dict(r) for r in rows]
        like = f"%{identifier}%"
        rows = self.conn.execute(
            """
            SELECT * FROM sessions
            WHERE session_key LIKE ? OR source_session_id LIKE ?
            ORDER BY last_activity_at DESC
            LIMIT 20
            """,
            (like, like),
        ).fetchall()
        return [dict(r) for r in rows]

    def upsert_session(self, fields: dict[str, Any]) -> None:
        data = dict(fields)
        data["updated_at"] = utc_now_iso()
        cols = list(data.keys())
        placeholders = ", ".join("?" for _ in cols)
        updates = ", ".join(f"{c}=excluded.{c}" for c in cols if c != "session_key")
        sql = f"""
            INSERT INTO sessions ({", ".join(cols)})
            VALUES ({placeholders})
            ON CONFLICT(session_key) DO UPDATE SET {updates}
        """
        with self.conn:
            self.conn.execute(sql, [data[c] for c in cols])

    def update_fields(self, session_key: str, **fields: Any) -> None:
        if not fields:
            return
        fields["updated_at"] = utc_now_iso()
        assignments = ", ".join(f"{k} = ?" for k in fields)
        values = list(fields.values()) + [session_key]
        with self.conn:
            self.conn.execute(f"UPDATE sessions SET {assignments} WHERE session_key = ?", values)

    def query_sessions(
        self,
        *,
        sources: list[str] | None = None,
        projects: list[str] | None = None,
        statuses: list[str] | None = None,
        title_contains: str | None = None,
        text_query: str | None = None,
        since: str | None = None,
        before: str | None = None,
        partial_only: bool = False,
        needs_export_only: bool = False,
        include_subagents: bool = True,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: list[Any] = []
        if sources:
            where.append(f"source IN ({','.join('?' for _ in sources)})")
            params.extend(sources)
        if projects:
            where.append(
                f"(project_id IN ({','.join('?' for _ in projects)}) OR wing IN ({','.join('?' for _ in projects)}))"
            )
            params.extend(projects)
            params.extend(projects)
        if statuses:
            where.append(f"status IN ({','.join('?' for _ in statuses)})")
            params.extend(statuses)
        if title_contains:
            where.append("LOWER(title) LIKE LOWER(?)")
            params.append(f"%{title_contains}%")
        if text_query:
            where.append(
                "(LOWER(title) LIKE LOWER(?) OR LOWER(summary_text) LIKE LOWER(?) OR LOWER(raw_project) LIKE LOWER(?) OR LOWER(session_key) LIKE LOWER(?))"
            )
            q = f"%{text_query}%"
            params.extend([q, q, q, q])
        if since:
            where.append("(COALESCE(last_activity_at, started_at, '') >= ?)")
            params.append(since)
        if before:
            where.append("(COALESCE(started_at, last_activity_at, '') < ?)")
            params.append(before)
        if partial_only:
            where.append("is_partial = 1")
        if needs_export_only:
            where.append("status = 'needs_export'")
        if not include_subagents:
            where.append("is_subagent = 0")

        sql = "SELECT * FROM sessions"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY COALESCE(last_activity_at, started_at, fs_mtime_hint, '') DESC, session_key ASC"
        if limit is not None and limit > 0:
            sql += f" LIMIT {int(limit)}"
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def start_run(self, command: str, filters: dict[str, Any]) -> str:
        run_id = f"{utc_now_iso().replace(':', '').replace('-', '')}_{uuid.uuid4().hex[:8]}"
        with self.conn:
            self.conn.execute(
                "INSERT INTO runs(run_id, command, started_at, status, filters_json) VALUES (?, ?, ?, ?, ?)",
                (run_id, command, utc_now_iso(), "running", json.dumps(filters, ensure_ascii=False)),
            )
        return run_id

    def finish_run(self, run_id: str, status: str, counts: dict[str, Any], report_path: str = "") -> None:
        with self.conn:
            self.conn.execute(
                "UPDATE runs SET finished_at = ?, status = ?, counts_json = ?, report_path = ? WHERE run_id = ?",
                (utc_now_iso(), status, json.dumps(counts, ensure_ascii=False), report_path, run_id),
            )

    def get_summary_counts(self) -> dict[str, Any]:
        by_status = dict(
            self.conn.execute("SELECT status, COUNT(*) FROM sessions GROUP BY status").fetchall()
        )
        by_source = {}
        for row in self.conn.execute(
            """
            SELECT source,
                   COUNT(*) AS total,
                   SUM(CASE WHEN is_subagent = 0 THEN 1 ELSE 0 END) AS top_level,
                   SUM(CASE WHEN is_partial = 1 THEN 1 ELSE 0 END) AS partial,
                   SUM(CASE WHEN status = 'needs_export' THEN 1 ELSE 0 END) AS needs_export,
                   SUM(CASE WHEN status = 'indexed' THEN 1 ELSE 0 END) AS indexed,
                   SUM(CASE WHEN status = 'normalized' THEN 1 ELSE 0 END) AS awaiting_summary,
                   SUM(CASE WHEN status = 'summary_ready' THEN 1 ELSE 0 END) AS summary_ready,
                   SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed
            FROM sessions
            GROUP BY source
            ORDER BY source
            """
        ).fetchall():
            by_source[row["source"]] = dict(row)

        by_project = [
            dict(r)
            for r in self.conn.execute(
                """
                SELECT COALESCE(project_id, '<unmapped>') AS project_id,
                       COALESCE(wing, '') AS wing,
                       project_status,
                       COUNT(*) AS total,
                       SUM(CASE WHEN status = 'indexed' THEN 1 ELSE 0 END) AS indexed,
                       SUM(CASE WHEN status = 'normalized' THEN 1 ELSE 0 END) AS awaiting_summary,
                       SUM(CASE WHEN is_partial = 1 THEN 1 ELSE 0 END) AS partial,
                       SUM(CASE WHEN status = 'needs_export' THEN 1 ELSE 0 END) AS needs_export
                FROM sessions
                GROUP BY COALESCE(project_id, '<unmapped>'), COALESCE(wing, ''), project_status
                ORDER BY total DESC
                """
            ).fetchall()
        ]
        partial_reasons = dict(
            self.conn.execute(
                "SELECT partial_reason, COUNT(*) FROM sessions WHERE is_partial = 1 GROUP BY partial_reason"
            ).fetchall()
        )
        export_reasons = dict(
            self.conn.execute(
                "SELECT partial_reason, COUNT(*) FROM sessions WHERE status = 'needs_export' GROUP BY partial_reason"
            ).fetchall()
        )
        total = self.conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        return {
            "total": total,
            "by_status": by_status,
            "by_source": by_source,
            "by_project": by_project,
            "partial_reasons": partial_reasons,
            "needs_export_reasons": export_reasons,
        }
