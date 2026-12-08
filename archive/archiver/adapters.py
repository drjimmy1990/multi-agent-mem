"""Strict read-only source adapters for Antigravity (App/IDE/CLI), Codex, and Claude Code."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .projects import ProjectResolver
from .utils import (
    UUID_RE,
    connect_sqlite_ro,
    hash_turns,
    normalize_timestamp,
    open_text_maybe_zst,
)


@dataclass
class StoreRoots:
    antigravity: Path
    antigravity_ide: Path
    antigravity_cli: Path
    codex: Path
    claude: Path

    @classmethod
    def default(cls, home: Path | None = None) -> "StoreRoots":
        h = home or Path.home()
        return cls(
            antigravity=h / ".gemini" / "antigravity",
            antigravity_ide=h / ".gemini" / "antigravity-ide",
            antigravity_cli=h / ".gemini" / "antigravity-cli",
            codex=h / ".codex",
            claude=h / ".claude",
        )


@dataclass
class ExtractedSession:
    source: str
    source_session_id: str
    session_key: str
    raw_project: str
    project_id: str | None
    wing: str | None
    project_status: str  # mapped | unmapped
    source_title: str
    fallback_title: str
    title_source: str  # original | fallback
    started_at: str | None
    last_activity_at: str | None
    fs_mtime_hint: str | None
    source_ref: str
    extraction_mode: str  # transcript_full | transcript | fts_excerpts | jsonl | zst | needs_export | empty
    is_partial: bool
    partial_reason: str
    needs_export: bool
    is_subagent: bool
    parent_session_id: str
    subagent_count: int
    turns: list[dict[str, Any]] = field(default_factory=list)
    content_sha256: str = ""
    extra_meta: dict[str, Any] = field(default_factory=dict)


def _mtime_iso(path: Path | None) -> str | None:
    if path is None or not path.exists():
        return None
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    except OSError:
        return None


def _short_fallback(text: str, max_len: int = 90) -> str:
    cleaned = " ".join((text or "").split()).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 1].rstrip() + "…"


# ---------------------------------------------------------------------------
# Antigravity App / IDE / CLI
# ---------------------------------------------------------------------------

def _load_antigravity_db_metadata(root: Path) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """Read conversation_summaries and conversations_fts strictly read-only with WAL visibility."""
    db_path = root / "conversation_summaries.db"
    summaries: dict[str, dict[str, Any]] = {}
    fts_chunks: dict[str, list[dict[str, Any]]] = {}
    if not db_path.is_file():
        return summaries, fts_chunks
    try:
        with connect_sqlite_ro(db_path) as conn:
            tables = {
                r[0]
                for r in conn.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')").fetchall()
            }
            if "conversation_summaries" in tables:
                cols = {r[1] for r in conn.execute("PRAGMA table_info(conversation_summaries)").fetchall()}
                select_cols = [
                    c
                    for c in (
                        "conversation_id",
                        "title",
                        "preview",
                        "step_count",
                        "last_modified_time",
                        "workspace_uris",
                        "status",
                        "source",
                        "project_id",
                        "parent_conversation_id",
                        "nesting_depth",
                        "last_user_input_time",
                        "app_data_dir",
                    )
                    if c in cols
                ]
                for row in conn.execute(f"SELECT {', '.join(select_cols)} FROM conversation_summaries"):
                    d = dict(row)
                    cid = d.get("conversation_id")
                    if cid:
                        summaries[cid] = d
            if "conversations_fts" in tables:
                for row in conn.execute(
                    """
                    SELECT conversation_id, chunk_index, chunk_first_step, chunk_last_step,
                           last_modified_time, last_step_created_at, title, workspace,
                           project, user_body, agent_body
                    FROM conversations_fts
                    ORDER BY conversation_id, chunk_index
                    """
                ):
                    d = dict(row)
                    cid = d.get("conversation_id")
                    if cid:
                        fts_chunks.setdefault(cid, []).append(d)
    except (sqlite3.Error, OSError):
        pass
    return summaries, fts_chunks


def _parse_antigravity_transcript(path: Path) -> tuple[list[dict[str, Any]], bool, bool]:
    """Parse transcript_full.jsonl or transcript.jsonl.

    Returns ``(turns, had_content_truncation, saw_system_only_start)``.
    """
    turns: list[dict[str, Any]] = []
    had_content_truncation = False
    saw_system_msg = False
    saw_user_input = False

    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            if (
                '"USER_INPUT"' not in line
                and '"PLANNER_RESPONSE"' not in line
                and '"SYSTEM_MESSAGE"' not in line
            ):
                continue
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(d, dict):
                continue
            ev_type = d.get("type")
            if ev_type == "SYSTEM_MESSAGE":
                saw_system_msg = True
                continue
            if ev_type not in ("USER_INPUT", "PLANNER_RESPONSE"):
                continue
            if ev_type == "USER_INPUT":
                saw_user_input = True
            trunc = d.get("truncated_fields")
            if isinstance(trunc, list) and "content" in trunc:
                had_content_truncation = True
            body = d.get("content")
            if not isinstance(body, str) or not body.strip():
                continue
            role = "user" if ev_type == "USER_INPUT" else "assistant"
            ts = normalize_timestamp(d.get("created_at") or d.get("timestamp"))
            turns.append({"role": role, "text": body, "time": ts})

    saw_system_only_start = (not saw_user_input) and saw_system_msg and bool(turns)
    return turns, had_content_truncation, saw_system_only_start


def _turns_from_fts_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    turns: list[dict[str, Any]] = []
    for ch in chunks:
        ts = normalize_timestamp(ch.get("last_step_created_at") or ch.get("last_modified_time"))
        ub = (ch.get("user_body") or "").strip()
        ab = (ch.get("agent_body") or "").strip()
        if ub:
            turns.append({"role": "user", "text": ub, "time": ts})
        if ab:
            turns.append({"role": "assistant", "text": ab, "time": ts})
    return turns


def discover_antigravity_source(
    source: str,
    root: Path,
    resolver: ProjectResolver,
    *,
    cross_root_summaries: dict[str, dict[str, Any]] | None = None,
    cross_root_fts: dict[str, list[dict[str, Any]]] | None = None,
    include_subagents: bool = True,
    project_filter: set[str] | None = None,
) -> list[ExtractedSession]:
    """Discover and normalize sessions from one Antigravity surface (App / IDE / CLI)."""
    if not root.exists():
        return []

    summaries, fts_chunks = _load_antigravity_db_metadata(root)
    brain_dir = root / "brain"
    conv_dir = root / "conversations"

    brain_ids: set[str] = set()
    if brain_dir.is_dir():
        for entry in brain_dir.iterdir():
            if entry.is_dir() and UUID_RE.fullmatch(entry.name):
                brain_ids.add(entry.name)

    db_conv_ids: set[str] = set()
    pb_conv_ids: set[str] = set()
    if conv_dir.is_dir():
        for entry in conv_dir.iterdir():
            if not entry.is_file():
                continue
            m = UUID_RE.fullmatch(entry.stem)
            if not m:
                continue
            cid = m.group(0)
            suf = entry.suffix.lower()
            if suf == ".db":
                db_conv_ids.add(cid)
            elif suf == ".pb":
                pb_conv_ids.add(cid)

    # Own summary rows only (avoid duplicating antigravity-only rows mirrored in antigravity-cli DB)
    own_summary_ids: set[str] = set()
    for cid, meta in summaries.items():
        app_dir = (meta.get("app_data_dir") or "").strip()
        if not app_dir or app_dir == source or cid in brain_ids or cid in db_conv_ids or cid in pb_conv_ids:
            own_summary_ids.add(cid)

    all_cids = sorted(brain_ids | db_conv_ids | pb_conv_ids | own_summary_ids)
    results: list[ExtractedSession] = []

    for cid in all_cids:
        meta = summaries.get(cid)
        used_cross_hint = False
        if meta is None and cross_root_summaries and cid in cross_root_summaries:
            meta = cross_root_summaries[cid]
            used_cross_hint = True

        chunks = fts_chunks.get(cid)
        if not chunks and cross_root_fts and cid in cross_root_fts and source == "antigravity-ide":
            # Only use cross-root FTS for IDE if the session has local files and no local transcript
            chunks = cross_root_fts[cid]

        logs_dir = brain_dir / cid / ".system_generated" / "logs"
        full_log = logs_dir / "transcript_full.jsonl"
        compact_log = logs_dir / "transcript.jsonl"

        source_title = ((meta or {}).get("title") or "").strip()
        if not source_title and chunks:
            source_title = (chunks[0].get("title") or "").strip()

        raw_project = ((meta or {}).get("workspace_uris") or "").strip()
        if not raw_project and chunks:
            raw_project = (chunks[0].get("workspace") or chunks[0].get("project") or "").strip()

        proj = resolver.resolve_path(raw_project)
        parent_id = ((meta or {}).get("parent_conversation_id") or "").strip()
        nesting_depth = int((meta or {}).get("nesting_depth") or 0)
        is_subagent = bool(parent_id or nesting_depth > 0)

        # Fast-path skip heavy transcript parsing for known subagents or non-matching projects
        if is_subagent and not include_subagents:
            results.append(
                ExtractedSession(
                    source=source,
                    source_session_id=cid,
                    session_key=f"{source}_{cid}",
                    raw_project=proj.normalized_path or raw_project,
                    project_id=proj.project_id,
                    wing=proj.wing,
                    project_status=proj.project_status,
                    source_title=source_title,
                    fallback_title=cid,
                    title_source="original" if source_title else "fallback",
                    started_at=None,
                    last_activity_at=None,
                    fs_mtime_hint=normalize_timestamp((meta or {}).get("last_modified_time")),
                    source_ref=str(full_log if full_log.is_file() else (compact_log if compact_log.is_file() else (brain_dir / cid))),
                    extraction_mode="subagent_skipped",
                    is_partial=False,
                    partial_reason="",
                    needs_export=False,
                    is_subagent=True,
                    parent_session_id=parent_id,
                    subagent_count=0,
                    turns=[],
                    content_sha256="",
                    extra_meta={"nesting_depth": nesting_depth},
                )
            )
            continue

        if project_filter is not None and proj.project_status == "mapped":
            if proj.project_id not in project_filter and proj.wing not in project_filter:
                continue

        turns: list[dict[str, Any]] = []
        extraction_mode = "needs_export"
        is_partial = False
        partial_reason = ""
        needs_export = False
        source_ref = ""
        fs_hint: str | None = None

        chosen_log: Path | None = None
        if full_log.is_file() and full_log.stat().st_size > 0:
            chosen_log = full_log
            extraction_mode = "transcript_full"
        elif compact_log.is_file() and compact_log.stat().st_size > 0:
            chosen_log = compact_log
            extraction_mode = "transcript"

        if chosen_log is not None:
            source_ref = str(chosen_log)
            fs_hint = _mtime_iso(chosen_log)
            try:
                turns, truncated, system_only = _parse_antigravity_transcript(chosen_log)
                if system_only:
                    is_subagent = True
                if truncated and extraction_mode == "transcript":
                    is_partial = True
                    partial_reason = "transcript_truncated_fields"
            except OSError:
                turns = []

            if not turns:
                # Fallback to search index FTS if transcript had no visible messages
                fts_turns = _turns_from_fts_chunks(chunks or [])
                if fts_turns:
                    turns = fts_turns
                    extraction_mode = "fts_excerpts"
                    is_partial = True
                    partial_reason = "search_index_excerpts_only"
                    source_ref = str(root / "conversation_summaries.db")
                else:
                    needs_export = True
                    extraction_mode = "needs_export"
                    partial_reason = "transcript_no_visible_messages"
            else:
                roles = {t["role"] for t in turns}
                if len(roles) < 2 and not is_subagent:
                    is_partial = True
                    partial_reason = (
                        f"{partial_reason};single_role_only" if partial_reason else "single_role_only"
                    )
        else:
            # No nonempty transcript file: try search index excerpts first
            fts_turns = _turns_from_fts_chunks(chunks or [])
            if fts_turns:
                turns = fts_turns
                extraction_mode = "fts_excerpts"
                is_partial = True
                partial_reason = "search_index_excerpts_only"
                fts_db = root / "conversation_summaries.db"
                source_ref = str(fts_db if fts_db.is_file() else (brain_dir / cid))
                fs_hint = normalize_timestamp((meta or {}).get("last_modified_time")) or _mtime_iso(brain_dir / cid)
            else:
                needs_export = True
                extraction_mode = "needs_export"
                has_empty_log = (full_log.is_file() and full_log.stat().st_size == 0) or (
                    compact_log.is_file() and compact_log.stat().st_size == 0
                )
                if cid in pb_conv_ids and cid not in db_conv_ids:
                    partial_reason = "binary_pb_only"
                    source_ref = str(conv_dir / f"{cid}.pb")
                    fs_hint = _mtime_iso(conv_dir / f"{cid}.pb")
                elif cid in db_conv_ids:
                    partial_reason = "empty_transcript_sqlite_steps_only" if has_empty_log else "sqlite_protobuf_steps_only"
                    source_ref = str(conv_dir / f"{cid}.db")
                    fs_hint = _mtime_iso(conv_dir / f"{cid}.db")
                elif has_empty_log:
                    partial_reason = "empty_transcript_no_fts"
                    source_ref = str(compact_log if compact_log.is_file() else full_log)
                    fs_hint = _mtime_iso(compact_log if compact_log.is_file() else full_log)
                elif cid in own_summary_ids:
                    partial_reason = "summary_metadata_only"
                    source_ref = str(root / "conversation_summaries.db")
                    fs_hint = normalize_timestamp((meta or {}).get("last_modified_time"))
                else:
                    partial_reason = "brain_dir_only"
                    source_ref = str(brain_dir / cid)
                    fs_hint = _mtime_iso(brain_dir / cid)

        msg_dates = [t["time"] for t in turns if t.get("time")]
        started_at = msg_dates[0] if msg_dates else None
        last_activity_at = msg_dates[-1] if msg_dates else None
        if not fs_hint and meta:
            fs_hint = normalize_timestamp(meta.get("last_modified_time"))

        first_user_text = next((t["text"] for t in turns if t["role"] == "user"), "")
        preview = ((meta or {}).get("preview") or "").strip()
        fallback_title = _short_fallback(first_user_text or preview or cid)
        title_source = "original" if source_title else "fallback"

        results.append(
            ExtractedSession(
                source=source,
                source_session_id=cid,
                session_key=f"{source}_{cid}",
                raw_project=proj.normalized_path or raw_project,
                project_id=proj.project_id,
                wing=proj.wing,
                project_status=proj.project_status,
                source_title=source_title,
                fallback_title=fallback_title,
                title_source=title_source,
                started_at=started_at,
                last_activity_at=last_activity_at,
                fs_mtime_hint=fs_hint,
                source_ref=source_ref,
                extraction_mode=extraction_mode,
                is_partial=is_partial,
                partial_reason=partial_reason,
                needs_export=needs_export,
                is_subagent=is_subagent,
                parent_session_id=parent_id,
                subagent_count=0,
                turns=turns,
                content_sha256=hash_turns(turns) if turns else "",
                extra_meta={
                    "nesting_depth": nesting_depth,
                    "cross_root_hint": used_cross_hint,
                    "db_last_modified": normalize_timestamp((meta or {}).get("last_modified_time")),
                    "db_step_count": (meta or {}).get("step_count"),
                    "cascade_status": (meta or {}).get("status") or "",
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Codex (sessions/, archived_sessions/, .jsonl & .jsonl.zst)
# ---------------------------------------------------------------------------

def _load_codex_metadata(root: Path) -> dict[str, dict[str, Any]]:
    """Load Codex titles & metadata read-only from session_index.jsonl, state_5.sqlite, sqlite/codex.db."""
    meta: dict[str, dict[str, Any]] = {}

    idx_file = root / "session_index.jsonl"
    if idx_file.is_file():
        for line in idx_file.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            sid = d.get("id")
            if sid:
                entry = meta.setdefault(sid, {})
                if d.get("thread_name"):
                    entry["index_title"] = str(d["thread_name"]).strip()

    state_db = root / "state_5.sqlite"
    if state_db.is_file():
        try:
            with connect_sqlite_ro(state_db) as conn:
                cols = {r[1] for r in conn.execute("PRAGMA table_info(threads)").fetchall()}
                if "id" in cols:
                    wanted = [c for c in ("id", "name", "title", "first_user_message", "cwd", "archived", "updated_at") if c in cols]
                    for row in conn.execute(f"SELECT {', '.join(wanted)} FROM threads"):
                        d = dict(row)
                        sid = d.get("id")
                        if not sid:
                            continue
                        entry = meta.setdefault(sid, {})
                        entry["state_name"] = (d.get("name") or "").strip()
                        entry["state_title"] = (d.get("title") or "").strip()
                        entry["first_user_message"] = (d.get("first_user_message") or "").strip()
                        if d.get("cwd"):
                            entry["cwd"] = str(d["cwd"])
                        entry["archived"] = bool(d.get("archived"))
        except (sqlite3.Error, OSError):
            pass

    catalog_db = root / "sqlite" / "codex.db"
    if catalog_db.is_file():
        try:
            with connect_sqlite_ro(catalog_db) as conn:
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
                if "local_thread_catalog" in tables:
                    for row in conn.execute(
                        "SELECT thread_id, display_title, cwd FROM local_thread_catalog"
                    ):
                        sid = row["thread_id"]
                        if not sid:
                            continue
                        entry = meta.setdefault(sid, {})
                        if row["display_title"]:
                            entry["catalog_title"] = str(row["display_title"]).strip()
                        if row["cwd"] and not entry.get("cwd"):
                            entry["cwd"] = str(row["cwd"])
        except (sqlite3.Error, OSError):
            pass

    return meta


def _extract_codex_content_blocks(blocks: Any) -> str:
    if isinstance(blocks, str):
        return blocks.strip()
    if not isinstance(blocks, list):
        return ""
    parts: list[str] = []
    for item in blocks:
        if not isinstance(item, dict):
            continue
        btype = str(item.get("type") or "")
        if btype in ("text", "Text", "input_text", "output_text"):
            txt = item.get("text")
            if isinstance(txt, str) and txt.strip():
                parts.append(txt.strip())
    return "\n".join(parts).strip()


def _peek_codex_session_id(path: Path) -> str | None:
    """Read session_meta[0].payload.id if present, else first UUID in filename."""
    try:
        with open_text_maybe_zst(path) as f:
            for _ in range(10):
                line = f.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if d.get("type") == "session_meta":
                    payload = d.get("payload")
                    if isinstance(payload, dict) and isinstance(payload.get("id"), str) and payload["id"]:
                        return payload["id"]
    except OSError:
        pass
    m = UUID_RE.search(path.name)
    return m.group(0) if m else None


def discover_codex_source(
    root: Path,
    resolver: ProjectResolver,
    *,
    project_filter: set[str] | None = None,
) -> list[ExtractedSession]:
    """Discover and normalize Codex sessions across sessions/ and archived_sessions/ (.jsonl & .zst)."""
    if not root.exists():
        return []

    meta_map = _load_codex_metadata(root)
    grouped_files: dict[str, list[tuple[bool, Path]]] = {}  # sid -> [(is_archived, path)]

    for sub, is_archived in (("sessions", False), ("archived_sessions", True)):
        base = root / sub
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            suf = p.suffix.lower()
            if suf not in (".jsonl", ".zst"):
                continue
            if suf == ".zst" and not p.name.lower().endswith(".jsonl.zst"):
                continue
            # Leading UUID in rollout filename matches session_meta[0].payload.id (avoids double zstd pass)
            m_uuid = UUID_RE.search(p.name)
            sid = m_uuid.group(0) if m_uuid else _peek_codex_session_id(p)
            if not sid:
                continue
            grouped_files.setdefault(sid, []).append((is_archived, p))

    results: list[ExtractedSession] = []
    for sid in sorted(grouped_files):
        m = meta_map.get(sid, {})
        if project_filter is not None and m.get("cwd"):
            pre_proj = resolver.resolve_path(str(m["cwd"]))
            if pre_proj.project_status == "mapped" and pre_proj.project_id not in project_filter and pre_proj.wing not in project_filter:
                continue
        file_entries = sorted(
            grouped_files[sid],
            key=lambda item: (item[1].name, 1 if item[0] else 0),
        )
        # If the same rollout stem exists in both sessions/ and archived_sessions/, keep active copy first
        seen_names: set[str] = set()
        paths: list[Path] = []
        any_archived = False
        any_zst = False
        for is_arch, p in file_entries:
            any_archived = any_archived or is_arch
            if p.suffix.lower() == ".zst":
                any_zst = True
            norm_stem = p.name.lower().removesuffix(".zst")
            if norm_stem in seen_names:
                continue
            seen_names.add(norm_stem)
            paths.append(p)

        turns: list[tuple[int, dict[str, Any]]] = []
        event_turns: list[tuple[int, dict[str, Any]]] = []
        raw_cwd = ""
        is_subagent = False
        parent_id = ""
        parse_errors = 0
        seen_resp_keys: set[tuple[Any, str, str]] = set()
        seen_ev_keys: set[tuple[Any, str, str]] = set()
        seq_counter = 0

        for p in paths:
            try:
                with open_text_maybe_zst(p) as f:
                    for line in f:
                        # Lossless pre-filter: skip tool dumps / token counts / reasoning before json.loads
                        if (
                            '"session_meta"' not in line
                            and '"turn_context"' not in line
                            and '"message"' not in line
                            and '"UserMessage"' not in line
                            and '"AgentMessage"' not in line
                        ):
                            continue
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            d = json.loads(line)
                        except json.JSONDecodeError:
                            parse_errors += 1
                            continue
                        if not isinstance(d, dict):
                            continue
                        seq_counter += 1
                        top_type = d.get("type")
                        payload = d.get("payload")
                        ts = normalize_timestamp(d.get("timestamp"))
                        ordinal = d.get("ordinal")
                        order_key = int(ordinal) if isinstance(ordinal, int) else seq_counter

                        if top_type == "session_meta" and isinstance(payload, dict):
                            if payload.get("cwd") and not raw_cwd:
                                raw_cwd = str(payload["cwd"])
                            src_val = payload.get("source")
                            if isinstance(src_val, dict) and "subagent" in src_val:
                                is_subagent = True
                            if payload.get("parent_thread_id") and not parent_id:
                                parent_id = str(payload["parent_thread_id"])
                            continue

                        if top_type == "turn_context" and isinstance(payload, dict):
                            if payload.get("cwd") and not raw_cwd:
                                raw_cwd = str(payload["cwd"])
                            continue

                        if top_type == "response_item" and isinstance(payload, dict):
                            if payload.get("type") == "message":
                                role = payload.get("role")
                                if role in ("user", "assistant"):
                                    text = _extract_codex_content_blocks(payload.get("content"))
                                    if text:
                                        dedup = (ordinal, role, text[:120])
                                        if dedup not in seen_resp_keys:
                                            seen_resp_keys.add(dedup)
                                            turns.append((order_key, {"role": role, "text": text, "time": ts}))
                            continue

                        if top_type == "event_msg" and isinstance(payload, dict):
                            if payload.get("type") == "item_completed":
                                item = payload.get("item")
                                if isinstance(item, dict):
                                    itype = item.get("type")
                                    if itype == "UserMessage":
                                        text = _extract_codex_content_blocks(item.get("content"))
                                        if text:
                                            dedup = (ordinal, "user", text[:120])
                                            if dedup not in seen_ev_keys:
                                                seen_ev_keys.add(dedup)
                                                event_turns.append((order_key, {"role": "user", "text": text, "time": ts}))
                                    elif itype == "AgentMessage":
                                        text = _extract_codex_content_blocks(item.get("content"))
                                        if text:
                                            dedup = (ordinal, "assistant", text[:120])
                                            if dedup not in seen_ev_keys:
                                                seen_ev_keys.add(dedup)
                                                event_turns.append((order_key, {"role": "assistant", "text": text, "time": ts}))
            except (OSError, RuntimeError):
                parse_errors += 1

        # Supplement any role missing from response_item using event_msg item_completed (recovers 24 Codex sessions)
        resp_roles = {t["role"] for _, t in turns}
        if len(resp_roles) < 2 and event_turns:
            missing_roles = {"user", "assistant"} - resp_roles
            supplemental = [(ok, t) for ok, t in event_turns if t["role"] in missing_roles]
            if supplemental:
                combined = sorted(turns + supplemental, key=lambda pair: pair[0])
                final_turns = [t for _, t in combined]
            else:
                final_turns = [t for _, t in turns]
        else:
            final_turns = [t for _, t in turns]
        turns = final_turns

        m = meta_map.get(sid, {})
        if not raw_cwd and m.get("cwd"):
            raw_cwd = str(m["cwd"])
        proj = resolver.resolve_path(raw_cwd)

        # Resolve title vs fallback cleanly
        first_msg = (m.get("first_user_message") or "").strip()
        source_title = ""
        if m.get("index_title"):
            source_title = m["index_title"]
        elif m.get("state_name"):
            source_title = m["state_name"]
        elif m.get("state_title") and m["state_title"] != first_msg:
            source_title = m["state_title"]
        elif m.get("catalog_title") and m["catalog_title"] != first_msg:
            source_title = m["catalog_title"]

        first_user_text = next((t["text"] for t in turns if t["role"] == "user"), "")
        fallback_title = _short_fallback(first_msg or m.get("state_title") or first_user_text or sid)
        title_source = "original" if source_title else "fallback"

        msg_dates = [t["time"] for t in turns if t.get("time")]
        started_at = msg_dates[0] if msg_dates else None
        last_activity_at = msg_dates[-1] if msg_dates else None
        fs_hint = _mtime_iso(paths[-1])

        needs_export = not bool(turns)
        is_partial = False
        partial_reason = ""
        if needs_export:
            partial_reason = "no_readable_messages"
            extraction_mode = "needs_export"
        else:
            extraction_mode = "zst" if any_zst else "jsonl"
            roles = {t["role"] for t in turns}
            if len(roles) < 2:
                is_partial = True
                partial_reason = "single_role_only"
            if parse_errors > 0:
                is_partial = True
                partial_reason = f"{partial_reason};jsonl_parse_errors" if partial_reason else "jsonl_parse_errors"

        results.append(
            ExtractedSession(
                source="codex",
                source_session_id=sid,
                session_key=f"codex_{sid}",
                raw_project=proj.normalized_path or raw_cwd,
                project_id=proj.project_id,
                wing=proj.wing,
                project_status=proj.project_status,
                source_title=source_title,
                fallback_title=fallback_title,
                title_source=title_source,
                started_at=started_at,
                last_activity_at=last_activity_at,
                fs_mtime_hint=fs_hint,
                source_ref=str(paths[-1]),
                extraction_mode=extraction_mode,
                is_partial=is_partial,
                partial_reason=partial_reason,
                needs_export=needs_export,
                is_subagent=is_subagent,
                parent_session_id=parent_id,
                subagent_count=0,
                turns=turns,
                content_sha256=hash_turns(turns) if turns else "",
                extra_meta={
                    "source_files": [str(p) for p in paths],
                    "archived": any_archived or bool(m.get("archived")),
                    "parse_errors": parse_errors,
                },
            )
        )

    return results


# ---------------------------------------------------------------------------
# Claude Code (projects/*/*.jsonl + history.jsonl)
# ---------------------------------------------------------------------------

def _load_claude_history(root: Path) -> dict[str, dict[str, Any]]:
    hist_path = root / "history.jsonl"
    out: dict[str, dict[str, Any]] = {}
    if not hist_path.is_file():
        return out
    for line in hist_path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        sid = d.get("sessionId")
        if not sid:
            continue
        entry = out.setdefault(sid, {"display": "", "project": "", "timestamp": None})
        if not entry["display"] and isinstance(d.get("display"), str) and d["display"].strip():
            entry["display"] = d["display"].strip()
        if not entry["project"] and isinstance(d.get("project"), str) and d["project"].strip():
            entry["project"] = d["project"].strip()
        if entry["timestamp"] is None and d.get("timestamp"):
            entry["timestamp"] = normalize_timestamp(d.get("timestamp"))
    return out


def _extract_claude_message_text(role: str, content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""
    parts: list[str] = []
    for block in content:
        if not isinstance(block, dict):
            continue
        btype = block.get("type")
        if btype == "text" and isinstance(block.get("text"), str) and block["text"].strip():
            parts.append(block["text"].strip())
    return "\n".join(parts).strip()


def discover_claude_source(
    root: Path,
    resolver: ProjectResolver,
    *,
    project_filter: set[str] | None = None,
) -> list[ExtractedSession]:
    """Discover and normalize top-level Claude Code JSONL sessions with subagent provenance."""
    projects_dir = root / "projects"
    if not projects_dir.is_dir():
        return []

    history = _load_claude_history(root)
    results: list[ExtractedSession] = []

    for proj_dir in sorted(projects_dir.iterdir()):
        if not proj_dir.is_dir():
            continue
        for p in sorted(proj_dir.glob("*.jsonl")):
            if not p.is_file():
                continue
            m = UUID_RE.search(p.stem)
            if not m:
                continue
            sid = m.group(0)

            turns: list[dict[str, Any]] = []
            source_title = ""
            raw_cwd = ""
            derived_from: list[str] = []
            parse_errors = 0

            try:
                with open(p, "r", encoding="utf-8-sig", errors="replace") as f:
                    for line in f:
                        # Lossless pre-filter: skip huge api-request-blob / data-flow-records / snapshots
                        if (
                            '"user"' not in line
                            and '"assistant"' not in line
                            and '"custom-title"' not in line
                            and '"derived-from"' not in line
                            and '"relocated"' not in line
                        ):
                            continue
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            d = json.loads(line)
                        except json.JSONDecodeError:
                            parse_errors += 1
                            continue
                        if not isinstance(d, dict):
                            continue
                        ev_type = d.get("type")
                        if ev_type == "custom-title":
                            ct = d.get("customTitle")
                            if isinstance(ct, str) and ct.strip():
                                source_title = ct.strip()
                            continue
                        if ev_type == "derived-from":
                            ancestors = d.get("sessions")
                            if isinstance(ancestors, list):
                                derived_from = [str(x) for x in ancestors if x]
                            continue
                        if ev_type == "relocated" and isinstance(d.get("relocatedCwd"), str):
                            raw_cwd = d["relocatedCwd"]
                            continue
                        if d.get("cwd") and not raw_cwd:
                            raw_cwd = str(d["cwd"])
                        if d.get("isSidechain") or d.get("isMeta"):
                            continue
                        if ev_type not in ("user", "assistant"):
                            continue
                        msg = d.get("message")
                        if not isinstance(msg, dict):
                            continue
                        role = msg.get("role")
                        if role not in ("user", "assistant"):
                            continue
                        # Skip pure tool_result user records (87% of Claude user rows)
                        if role == "user" and d.get("toolUseResult") is not None:
                            text = _extract_claude_message_text("user", msg.get("content"))
                            if not text:
                                continue
                        else:
                            text = _extract_claude_message_text(role, msg.get("content"))
                        if not text:
                            continue
                        ts = normalize_timestamp(d.get("timestamp"))
                        turns.append({"role": role, "text": text, "time": ts})
            except OSError:
                parse_errors += 1

            hist = history.get(sid, {})
            if not raw_cwd and hist.get("project"):
                raw_cwd = str(hist["project"])
            proj = resolver.resolve_path(raw_cwd)

            sub_dir = proj_dir / sid / "subagents"
            subagent_ids: list[str] = []
            if sub_dir.is_dir():
                subagent_ids = sorted(sp.stem for sp in sub_dir.glob("agent-*.jsonl"))

            first_user_text = next((t["text"] for t in turns if t["role"] == "user"), "")
            fallback_title = _short_fallback(hist.get("display") or first_user_text or sid)
            title_source = "original" if source_title else "fallback"

            msg_dates = [t["time"] for t in turns if t.get("time")]
            started_at = msg_dates[0] if msg_dates else None
            last_activity_at = msg_dates[-1] if msg_dates else None
            fs_hint = _mtime_iso(p)

            needs_export = not bool(turns)
            is_partial = False
            partial_reason = ""
            if needs_export:
                extraction_mode = "needs_export"
                partial_reason = "no_readable_messages"
            else:
                extraction_mode = "jsonl"
                roles = {t["role"] for t in turns}
                if len(roles) < 2:
                    is_partial = True
                    partial_reason = "single_role_only"
                if parse_errors > 0:
                    is_partial = True
                    partial_reason = f"{partial_reason};jsonl_parse_errors" if partial_reason else "jsonl_parse_errors"

            results.append(
                ExtractedSession(
                    source="claude",
                    source_session_id=sid,
                    session_key=f"claude_{sid}",
                    raw_project=proj.normalized_path or raw_cwd,
                    project_id=proj.project_id,
                    wing=proj.wing,
                    project_status=proj.project_status,
                    source_title=source_title,
                    fallback_title=fallback_title,
                    title_source=title_source,
                    started_at=started_at,
                    last_activity_at=last_activity_at,
                    fs_mtime_hint=fs_hint,
                    source_ref=str(p),
                    extraction_mode=extraction_mode,
                    is_partial=is_partial,
                    partial_reason=partial_reason,
                    needs_export=needs_export,
                    is_subagent=False,
                    parent_session_id=derived_from[-1] if derived_from else "",
                    subagent_count=len(subagent_ids),
                    turns=turns,
                    content_sha256=hash_turns(turns) if turns else "",
                    extra_meta={
                        "derived_from": derived_from,
                        "subagent_ids": subagent_ids[:50],
                        "parse_errors": parse_errors,
                    },
                )
            )

    return results


def discover_all_sources(
    roots: StoreRoots,
    resolver: ProjectResolver,
    sources: list[str],
    *,
    include_subagents: bool = True,
    project_filter: set[str] | None = None,
) -> list[ExtractedSession]:
    """Discover sessions from the requested sources in strict read-only mode."""
    collected: list[ExtractedSession] = []
    # Preload antigravity summary DB once if antigravity-ide needs cross-root metadata hints
    ag_summaries: dict[str, dict[str, Any]] | None = None
    ag_fts: dict[str, list[dict[str, Any]]] | None = None
    if "antigravity-ide" in sources and roots.antigravity.exists():
        ag_summaries, ag_fts = _load_antigravity_db_metadata(roots.antigravity)

    for src in sources:
        if src == "antigravity":
            collected.extend(
                discover_antigravity_source(
                    "antigravity",
                    roots.antigravity,
                    resolver,
                    include_subagents=include_subagents,
                    project_filter=project_filter,
                )
            )
        elif src == "antigravity-ide":
            collected.extend(
                discover_antigravity_source(
                    "antigravity-ide",
                    roots.antigravity_ide,
                    resolver,
                    cross_root_summaries=ag_summaries,
                    cross_root_fts=ag_fts,
                    include_subagents=include_subagents,
                    project_filter=project_filter,
                )
            )
        elif src == "antigravity-cli":
            collected.extend(
                discover_antigravity_source(
                    "antigravity-cli",
                    roots.antigravity_cli,
                    resolver,
                    include_subagents=include_subagents,
                    project_filter=project_filter,
                )
            )
        elif src == "codex":
            collected.extend(discover_codex_source(roots.codex, resolver, project_filter=project_filter))
        elif src == "claude":
            collected.extend(discover_claude_source(roots.claude, resolver, project_filter=project_filter))
        else:
            raise ValueError(f"Unsupported source: {src}")

    return collected
