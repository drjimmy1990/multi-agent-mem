"""End-to-end resumable archive pipeline: inventory, dry-run, import, batch summarize, publish, search, open."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import (
    ALL_SOURCES,
    DEFAULT_MCP_URL,
    DEFAULT_ROOM,
    PARSER_VERSION,
    SUMMARY_SCHEMA_VERSION,
)
from .adapters import ExtractedSession, StoreRoots, discover_all_sources
from .db import ArchiveDB
from .mempalace_client import MemPalaceClient, MemPalaceError
from .projects import ProjectResolver
from .redact import build_redacted_excerpts
from .renderer import (
    build_mempalace_drawer_content,
    render_summary_markdown,
    write_batch_index_markdown,
    write_report_files,
)
from .summarizer import (
    build_deterministic_test_summary,
    build_worker_item,
    load_schema,
    normalize_and_validate_summary,
    summarize_with_ollama,
    write_worker_batches,
)
from .utils import (
    hash_title_state,
    sanitize_filename,
    sha256_text,
    utc_now_iso,
    write_json_atomic,
    write_text_atomic,
)


@dataclass
class ArchiveConfig:
    archive_root: Path
    db_path: Path
    projects_map_path: Path
    schema_path: Path
    store_roots: StoreRoots
    mcp_url: str = DEFAULT_MCP_URL
    room: str = DEFAULT_ROOM
    active_grace_seconds: int = 120

    @classmethod
    def default(cls, workspace_root: Path | None = None) -> "ArchiveConfig":
        ws = workspace_root or Path(__file__).resolve().parents[2]
        archive_root = ws / "archive"
        return cls(
            archive_root=archive_root,
            db_path=archive_root / "archive.sqlite",
            projects_map_path=archive_root / "projects.json",
            schema_path=ws / "memory-kit" / "session-summary.schema.json",
            store_roots=StoreRoots.default(),
            mcp_url=DEFAULT_MCP_URL,
            room=DEFAULT_ROOM,
        )


def _sort_key_recent(s: ExtractedSession) -> tuple[str, str]:
    ts = s.last_activity_at or s.started_at or s.fs_mtime_hint or ""
    return (ts, s.session_key)


def _is_active_in_progress(s: ExtractedSession, grace_seconds: int) -> bool:
    """Return True if the session transcript is actively running or modified within ``grace_seconds``."""
    if grace_seconds <= 0 or s.needs_export:
        return False
    if s.extra_meta.get("cascade_status") == "CASCADE_RUN_STATUS_RUNNING":
        return True
    hint = s.fs_mtime_hint or s.last_activity_at
    if not hint:
        return False
    try:
        iso = hint[:-1] + "+00:00" if hint.endswith("Z") else hint
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - dt).total_seconds()
        return age < grace_seconds
    except ValueError:
        return False


def filter_and_select_sessions(
    extracted: list[ExtractedSession],
    resolver: ProjectResolver,
    *,
    projects: list[str] | None = None,
    include_subagents: bool = False,
    include_unmapped: bool = False,
    include_partial: bool = True,
    include_needs_export: bool = True,
    limit: int | None = None,
    per_project: int | None = None,
    per_source: int | None = None,
    per_project_source: int | None = None,
    active_grace_seconds: int = 120,
) -> list[ExtractedSession]:
    canon_projects = {resolver.resolve_filter(p) for p in projects} if projects else None

    filtered: list[ExtractedSession] = []
    for s in extracted:
        if s.is_subagent and not include_subagents:
            continue
        if s.needs_export and not include_needs_export:
            continue
        if s.is_partial and not include_partial:
            continue
        if _is_active_in_progress(s, active_grace_seconds):
            continue
        if canon_projects is not None:
            if s.project_id not in canon_projects and s.wing not in canon_projects:
                continue
        elif not include_unmapped and s.project_status != "mapped":
            continue
        filtered.append(s)

    # Sort readable first (needs_export=False), and within each group newest first:
    filtered.sort(key=lambda s: (not s.needs_export, _sort_key_recent(s)), reverse=True)

    selected: list[ExtractedSession] = []
    proj_counts: dict[str, int] = {}
    src_counts: dict[str, int] = {}
    ps_counts: dict[tuple[str, str], int] = {}

    for s in filtered:
        pkey = s.project_id or "<unmapped>"
        if not s.needs_export:
            if per_project is not None and proj_counts.get(pkey, 0) >= per_project:
                continue
            if per_source is not None and src_counts.get(s.source, 0) >= per_source:
                continue
            if per_project_source is not None and ps_counts.get((pkey, s.source), 0) >= per_project_source:
                continue
            proj_counts[pkey] = proj_counts.get(pkey, 0) + 1
            src_counts[s.source] = src_counts.get(s.source, 0) + 1
            ps_counts[(pkey, s.source)] = ps_counts.get((pkey, s.source), 0) + 1
        selected.append(s)
        if limit is not None and len(selected) >= limit:
            break

    return selected


def run_inventory(
    config: ArchiveConfig,
    *,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    include_subagents: bool = False,
    save_state: bool = False,
) -> dict[str, Any]:
    """Read-only inventory across selected sources/projects (zero writes unless save_state=True)."""
    resolver = ProjectResolver(config.projects_map_path)
    src_list = sources or list(ALL_SOURCES)
    canon_projects = {resolver.resolve_filter(p) for p in projects} if projects else None
    all_sessions = discover_all_sources(
        config.store_roots,
        resolver,
        src_list,
        include_subagents=include_subagents,
        project_filter=canon_projects,
    )

    by_source: dict[str, dict[str, int]] = {}
    by_project: dict[str, dict[str, Any]] = {}
    partial_reasons: dict[str, int] = {}
    export_reasons: dict[str, int] = {}

    matched_sessions: list[ExtractedSession] = []
    for s in all_sessions:
        if canon_projects is not None and s.project_id not in canon_projects and s.wing not in canon_projects:
            continue
        if s.is_subagent and not include_subagents:
            # Still track subagent count in source summary
            st = by_source.setdefault(
                s.source,
                {
                    "discovered": 0,
                    "top_level": 0,
                    "subagents_skipped": 0,
                    "readable_full": 0,
                    "partial": 0,
                    "needs_export": 0,
                    "mapped": 0,
                    "unmapped": 0,
                },
            )
            st["discovered"] += 1
            st["subagents_skipped"] += 1
            continue

        matched_sessions.append(s)
        st = by_source.setdefault(
            s.source,
            {
                "discovered": 0,
                "top_level": 0,
                "subagents_skipped": 0,
                "readable_full": 0,
                "partial": 0,
                "needs_export": 0,
                "mapped": 0,
                "unmapped": 0,
            },
        )
        st["discovered"] += 1
        if not s.is_subagent:
            st["top_level"] += 1
        if s.needs_export:
            st["needs_export"] += 1
            export_reasons[s.partial_reason] = export_reasons.get(s.partial_reason, 0) + 1
        elif s.is_partial:
            st["partial"] += 1
            partial_reasons[s.partial_reason] = partial_reasons.get(s.partial_reason, 0) + 1
        else:
            st["readable_full"] += 1
        if s.project_status == "mapped":
            st["mapped"] += 1
        else:
            st["unmapped"] += 1

        pkey = s.project_id or "<unmapped>"
        ps = by_project.setdefault(
            pkey,
            {
                "project_id": pkey,
                "wing": s.wing or "",
                "project_status": s.project_status,
                "total": 0,
                "readable_full": 0,
                "partial": 0,
                "needs_export": 0,
                "sources": set(),
                "latest_activity": "",
            },
        )
        ps["total"] += 1
        if s.needs_export:
            ps["needs_export"] += 1
        elif s.is_partial:
            ps["partial"] += 1
        else:
            ps["readable_full"] += 1
        ps["sources"].add(s.source)
        act = s.last_activity_at or s.started_at or s.fs_mtime_hint or ""
        if act > ps["latest_activity"]:
            ps["latest_activity"] = act

    if save_state:
        with ArchiveDB(config.db_path) as db:
            for s in matched_sessions:
                if db.is_excluded(s.session_key):
                    continue
                existing = db.get_session(s.session_key)
                if existing is None:
                    db.upsert_session(_build_discovered_row(s))

    proj_list = sorted(
        (
            {**v, "sources": sorted(v["sources"])}
            for v in by_project.values()
        ),
        key=lambda x: (x["project_status"] == "mapped", x["latest_activity"], x["total"]),
        reverse=True,
    )

    return {
        "sources_scanned": src_list,
        "total_matched": len(matched_sessions),
        "by_source": by_source,
        "by_project": proj_list,
        "partial_reasons": partial_reasons,
        "needs_export_reasons": export_reasons,
    }


def _classify_action(s: ExtractedSession, existing: dict[str, Any] | None, excluded: bool) -> str:
    if excluded:
        return "excluded"
    if s.needs_export:
        return "needs_export"
    if existing is None or existing["status"] in ("discovered", "needs_export", "failed"):
        return "new"
    if existing["content_sha256"] != s.content_sha256:
        return "content_changed_resummarize"
    title_changed = (existing.get("source_title") or "") != s.source_title
    wing_changed = (existing.get("wing") or "") != (s.wing or "")
    if title_changed or wing_changed:
        return "title_or_project_only_update"
    if existing["status"] == "normalized":
        return "awaiting_summary"
    if existing["status"] in ("summary_ready", "publish_pending"):
        return "pending_publish"
    return "unchanged"


def run_dry_run(
    config: ArchiveConfig,
    *,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    include_subagents: bool = False,
    include_unmapped: bool = False,
    include_partial: bool = True,
    include_needs_export: bool = True,
    limit: int | None = None,
    per_project: int | None = None,
    per_source: int | None = None,
    per_project_source: int | None = None,
) -> dict[str, Any]:
    """Plan exact import actions WITHOUT writing files, calling models, or touching MemPalace."""
    resolver = ProjectResolver(config.projects_map_path)
    src_list = sources or list(ALL_SOURCES)
    canon_projects = {resolver.resolve_filter(p) for p in projects} if projects else None
    all_sessions = discover_all_sources(
        config.store_roots,
        resolver,
        src_list,
        include_subagents=include_subagents,
        project_filter=canon_projects,
    )
    selected = filter_and_select_sessions(
        all_sessions,
        resolver,
        projects=projects,
        include_subagents=include_subagents,
        include_unmapped=include_unmapped,
        include_partial=include_partial,
        include_needs_export=include_needs_export,
        limit=limit,
        per_project=per_project,
        per_source=per_source,
        per_project_source=per_project_source,
        active_grace_seconds=config.active_grace_seconds,
    )

    plan_counts: dict[str, int] = {}
    planned_items: list[dict[str, Any]] = []

    db = ArchiveDB(config.db_path) if config.db_path.is_file() else None
    try:
        for s in selected:
            excluded = db.is_excluded(s.session_key) if db else False
            existing = db.get_session(s.session_key) if db else None
            action = _classify_action(s, existing, excluded)
            plan_counts[action] = plan_counts.get(action, 0) + 1
            planned_items.append(
                {
                    "session_key": s.session_key,
                    "source": s.source,
                    "project_id": s.project_id,
                    "wing": s.wing,
                    "action": action,
                    "title": s.source_title or s.fallback_title,
                    "title_source": s.title_source,
                    "started_at": s.started_at,
                    "last_activity_at": s.last_activity_at,
                    "extraction_mode": s.extraction_mode,
                    "is_partial": s.is_partial,
                    "partial_reason": s.partial_reason,
                    "turn_count": len(s.turns),
                }
            )
    finally:
        if db:
            db.close()

    return {
        "dry_run": True,
        "selected_count": len(selected),
        "plan_counts": plan_counts,
        "items": planned_items,
    }


def _session_dir(archive_root: Path, s: ExtractedSession) -> Path:
    wing_part = sanitize_filename(s.wing or "unmapped")
    src_part = sanitize_filename(s.source)
    sid_part = sanitize_filename(s.source_session_id)
    return archive_root / "sessions" / wing_part / src_part / sid_part


def _build_discovered_row(s: ExtractedSession) -> dict[str, Any]:
    title = s.source_title or s.fallback_title
    user_turns = sum(1 for t in s.turns if t.get("role") == "user")
    assistant_turns = sum(1 for t in s.turns if t.get("role") == "assistant")
    return {
        "session_key": s.session_key,
        "source": s.source,
        "source_session_id": s.source_session_id,
        "project_id": s.project_id,
        "wing": s.wing,
        "project_status": s.project_status,
        "raw_project": s.raw_project,
        "title": title,
        "title_source": s.title_source,
        "source_title": s.source_title,
        "title_sha256": hash_title_state(s.source_title, s.title_source),
        "content_sha256": s.content_sha256,
        "started_at": s.started_at,
        "last_activity_at": s.last_activity_at,
        "fs_mtime_hint": s.fs_mtime_hint,
        "source_ref": s.source_ref,
        "extraction_mode": s.extraction_mode,
        "is_partial": 1 if s.is_partial else 0,
        "partial_reason": s.partial_reason,
        "is_subagent": 1 if s.is_subagent else 0,
        "parent_session_id": s.parent_session_id,
        "subagent_count": s.subagent_count,
        "turn_count": len(s.turns),
        "user_turns": user_turns,
        "assistant_turns": assistant_turns,
        "status": "needs_export" if s.needs_export else "discovered",
        "parser_version": PARSER_VERSION,
        "summary_schema_version": SUMMARY_SCHEMA_VERSION,
        "last_error": "",
    }


def _write_normalized_artifacts(config: ArchiveConfig, s: ExtractedSession) -> tuple[Path, Path]:
    folder = _session_dir(config.archive_root, s)
    transcript_path = folder / "transcript.json"
    meta_path = folder / "meta.json"
    write_json_atomic(transcript_path, s.turns)
    meta_payload = {
        "session_key": s.session_key,
        "source": s.source,
        "source_session_id": s.source_session_id,
        "project_id": s.project_id,
        "wing": s.wing,
        "project_status": s.project_status,
        "raw_project": s.raw_project,
        "source_title": s.source_title,
        "fallback_title": s.fallback_title,
        "title_source": s.title_source,
        "started_at": s.started_at,
        "last_activity_at": s.last_activity_at,
        "fs_mtime_hint": s.fs_mtime_hint,
        "source_ref": s.source_ref,
        "extraction_mode": s.extraction_mode,
        "is_partial": s.is_partial,
        "partial_reason": s.partial_reason,
        "is_subagent": s.is_subagent,
        "parent_session_id": s.parent_session_id,
        "subagent_count": s.subagent_count,
        "turn_count": len(s.turns),
        "content_sha256": s.content_sha256,
        "parser_version": PARSER_VERSION,
        "extra_meta": s.extra_meta,
    }
    write_json_atomic(meta_path, meta_payload)
    return transcript_path, meta_path


def run_import(
    config: ArchiveConfig,
    *,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    include_subagents: bool = False,
    include_unmapped: bool = False,
    include_partial: bool = True,
    include_needs_export: bool = True,
    limit: int | None = None,
    per_project: int | None = None,
    per_source: int | None = None,
    per_project_source: int | None = None,
    summarizer_mode: str = "none",  # none | ollama | test-mock
    summarizer_model: str = "",
    ollama_url: str = "http://127.0.0.1:11434",
    publish: bool = False,
    prepare_batch_dir: Path | None = None,
    batch_size: int = 5,
    on_before_session_step: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    """Normalize selected sessions into SQLite + private dirs, optionally summarize and publish."""
    resolver = ProjectResolver(config.projects_map_path)
    schema = load_schema(config.schema_path)
    src_list = sources or list(ALL_SOURCES)
    canon_projects = {resolver.resolve_filter(p) for p in projects} if projects else None
    all_sessions = discover_all_sources(
        config.store_roots,
        resolver,
        src_list,
        include_subagents=include_subagents,
        project_filter=canon_projects,
    )
    selected = filter_and_select_sessions(
        all_sessions,
        resolver,
        projects=projects,
        include_subagents=include_subagents,
        include_unmapped=include_unmapped,
        include_partial=include_partial,
        include_needs_export=include_needs_export,
        limit=limit,
        per_project=per_project,
        per_source=per_source,
        per_project_source=per_project_source,
        active_grace_seconds=config.active_grace_seconds,
    )

    counts = {
        "discovered": len(selected),
        "normalized_new": 0,
        "title_only_updated": 0,
        "content_changed": 0,
        "unchanged": 0,
        "needs_export": 0,
        "partial": 0,
        "excluded": 0,
        "summarized": 0,
        "published_added": 0,
        "published_updated": 0,
        "published_unchanged": 0,
        "failed": 0,
    }

    selected_keys: list[str] = []

    with ArchiveDB(config.db_path) as db:
        run_id = db.start_run(
            "import",
            {
                "sources": src_list,
                "projects": projects,
                "limit": limit,
                "per_project": per_project,
                "per_source": per_source,
                "summarizer_mode": summarizer_mode,
                "publish": publish,
            },
        )
        try:
            for s in selected:
                if on_before_session_step:
                    on_before_session_step("normalize", s.session_key)
                if db.is_excluded(s.session_key):
                    counts["excluded"] += 1
                    continue

                selected_keys.append(s.session_key)
                if s.is_partial:
                    counts["partial"] += 1

                existing = db.get_session(s.session_key)
                action = _classify_action(s, existing, excluded=False)

                if action == "needs_export":
                    row = _build_discovered_row(s)
                    row["status"] = "needs_export"
                    db.upsert_session(row)
                    counts["needs_export"] += 1
                    continue

                if action == "new":
                    t_path, _ = _write_normalized_artifacts(config, s)
                    _, red_applied, red_notes = build_redacted_excerpts(s.turns)
                    row = _build_discovered_row(s)
                    row["transcript_ref"] = str(t_path)
                    row["redaction_applied"] = 1 if red_applied else 0
                    row["redaction_notes"] = json.dumps(red_notes, ensure_ascii=False)
                    row["status"] = "normalized"
                    db.upsert_session(row)
                    counts["normalized_new"] += 1

                elif action == "title_or_project_only_update":
                    assert existing is not None
                    # Preserve existing summary without re-summarizing!
                    summary_json_path = Path(existing["summary_json_ref"]) if existing.get("summary_json_ref") else None
                    new_title = s.source_title
                    new_title_source = "original"
                    if not new_title:
                        if summary_json_path and summary_json_path.is_file():
                            sobj = json.loads(summary_json_path.read_text(encoding="utf-8"))
                            if sobj.get("suggested_title"):
                                new_title = sobj["suggested_title"]
                                new_title_source = "generated"
                        if not new_title:
                            new_title = s.fallback_title
                            new_title_source = "fallback"

                    # Update meta.json alongside existing transcript
                    t_path = Path(existing["transcript_ref"]) if existing.get("transcript_ref") else None
                    if not t_path or not t_path.is_file():
                        t_path, _ = _write_normalized_artifacts(config, s)
                    else:
                        meta_path = t_path.with_name("meta.json")
                        write_json_atomic(
                            meta_path,
                            {
                                "session_key": s.session_key,
                                "source": s.source,
                                "source_session_id": s.source_session_id,
                                "project_id": s.project_id,
                                "wing": s.wing,
                                "project_status": s.project_status,
                                "raw_project": s.raw_project,
                                "source_title": s.source_title,
                                "title": new_title,
                                "title_source": new_title_source,
                                "started_at": s.started_at,
                                "last_activity_at": s.last_activity_at,
                                "content_sha256": s.content_sha256,
                                "parser_version": PARSER_VERSION,
                            },
                        )

                    next_status = existing["status"]
                    if (
                        summary_json_path
                        and summary_json_path.is_file()
                        and existing.get("summarized_content_sha256") == s.content_sha256
                    ):
                        next_status = "summary_ready"

                    db.update_fields(
                        s.session_key,
                        project_id=s.project_id,
                        wing=s.wing,
                        project_status=s.project_status,
                        raw_project=s.raw_project,
                        source_title=s.source_title,
                        title=new_title,
                        title_source=new_title_source,
                        title_sha256=hash_title_state(s.source_title, new_title_source),
                        source_ref=s.source_ref,
                        transcript_ref=str(t_path),
                        status=next_status,
                    )
                    if next_status == "summary_ready" and summary_json_path and summary_json_path.is_file():
                        updated_row = db.get_session(s.session_key)
                        assert updated_row is not None
                        sobj = json.loads(summary_json_path.read_text(encoding="utf-8"))
                        md_path = Path(updated_row["summary_md_ref"]) if updated_row.get("summary_md_ref") else t_path.with_name("summary.md")
                        write_text_atomic(md_path, render_summary_markdown(updated_row, sobj))
                        db.update_fields(s.session_key, summary_md_ref=str(md_path))
                    counts["title_only_updated"] += 1

                elif action == "content_changed_resummarize":
                    assert existing is not None
                    t_path, _ = _write_normalized_artifacts(config, s)
                    _, red_applied, red_notes = build_redacted_excerpts(s.turns)
                    new_title = s.source_title or existing.get("title") or s.fallback_title
                    new_title_source = "original" if s.source_title else (existing.get("title_source") or "fallback")
                    user_turns = sum(1 for t in s.turns if t.get("role") == "user")
                    assistant_turns = sum(1 for t in s.turns if t.get("role") == "assistant")
                    # Preserve existing drawer_id so re-publish updates the SAME drawer!
                    db.update_fields(
                        s.session_key,
                        project_id=s.project_id,
                        wing=s.wing,
                        project_status=s.project_status,
                        raw_project=s.raw_project,
                        source_title=s.source_title,
                        title=new_title,
                        title_source=new_title_source,
                        title_sha256=hash_title_state(s.source_title, new_title_source),
                        content_sha256=s.content_sha256,
                        started_at=s.started_at,
                        last_activity_at=s.last_activity_at,
                        fs_mtime_hint=s.fs_mtime_hint,
                        source_ref=s.source_ref,
                        transcript_ref=str(t_path),
                        extraction_mode=s.extraction_mode,
                        is_partial=1 if s.is_partial else 0,
                        partial_reason=s.partial_reason,
                        turn_count=len(s.turns),
                        user_turns=user_turns,
                        assistant_turns=assistant_turns,
                        redaction_applied=1 if red_applied else 0,
                        redaction_notes=json.dumps(red_notes, ensure_ascii=False),
                        status="normalized",
                        parser_version=PARSER_VERSION,
                        last_error="",
                    )
                    counts["content_changed"] += 1

                else:
                    counts["unchanged"] += 1

            # Optional inline summarization (local Ollama or test-mock)
            if summarizer_mode in ("ollama", "test-mock"):
                for skey in selected_keys:
                    row = db.get_session(skey)
                    if not row or row["status"] != "normalized":
                        continue
                    if row.get("summarized_content_sha256") == row.get("content_sha256") and row.get("summary_json_ref"):
                        continue
                    if on_before_session_step:
                        on_before_session_step("summarize", skey)
                    try:
                        turns = json.loads(Path(row["transcript_ref"]).read_text(encoding="utf-8"))
                        if summarizer_mode == "ollama":
                            if not summarizer_model:
                                raise ValueError("--model is required when --summarizer ollama is used")
                            sobj, red_applied, red_notes = summarize_with_ollama(
                                row,
                                turns,
                                model=summarizer_model,
                                schema=schema,
                                ollama_url=ollama_url,
                            )
                        else:
                            sobj, red_applied, red_notes = build_deterministic_test_summary(row, turns, schema)
                        _persist_summary(
                            db,
                            row,
                            sobj,
                            redacted=red_applied,
                            redaction_notes=red_notes,
                            summarizer_mode=summarizer_mode,
                            summarizer_model=summarizer_model or summarizer_mode,
                        )
                        counts["summarized"] += 1
                    except Exception as exc:
                        db.update_fields(skey, status="failed", last_error=str(exc))
                        counts["failed"] += 1

            # Optional redacted batch preparation for external/subagent summarization
            batch_files: list[str] = []
            if prepare_batch_dir is not None:
                batch_info = _prepare_batches_internal(
                    db,
                    selected_keys=selected_keys,
                    out_dir=prepare_batch_dir,
                    batch_size=batch_size,
                )
                batch_files = batch_info["batch_files"]

            # Optional MemPalace publication
            if publish:
                pub_res = _publish_internal(
                    db,
                    config=config,
                    session_keys=selected_keys,
                    on_before_step=on_before_session_step,
                )
                counts["published_added"] += pub_res["added"]
                counts["published_updated"] += pub_res["updated"]
                counts["published_unchanged"] += pub_res["unchanged"]
                counts["failed"] += pub_res["failed"]

            # Write batch index & report
            all_tracked = db.query_sessions(include_subagents=include_subagents)
            index_path = write_batch_index_markdown(
                all_tracked,
                config.archive_root / "INDEX.md",
                config.archive_root,
            )
            summary_counts = db.get_summary_counts()
            report_md, report_json = write_report_files(
                summary_counts,
                config.archive_root / "reports",
                index_path=index_path,
                extra={"run_id": run_id, "run_counts": counts, "batch_files": batch_files},
            )
            db.finish_run(run_id, "completed", counts, str(report_md))
        except Exception as exc:
            db.finish_run(run_id, f"interrupted: {exc}", counts)
            raise

    return {
        "run_id": run_id,
        "counts": counts,
        "batch_files": batch_files,
        "index_path": str(index_path),
        "report_md": str(report_md),
        "report_json": str(report_json),
    }


def _persist_summary(
    db: ArchiveDB,
    row: dict[str, Any],
    summary_obj: dict[str, Any],
    *,
    redacted: bool,
    redaction_notes: list[str],
    summarizer_mode: str,
    summarizer_model: str,
) -> dict[str, Any]:
    t_path = Path(row["transcript_ref"])
    summary_json_path = t_path.with_name("summary.json")
    summary_md_path = t_path.with_name("summary.md")

    has_source_title = bool((row.get("source_title") or "").strip())
    if has_source_title:
        final_title = row["source_title"]
        final_title_source = "original"
    elif summary_obj.get("suggested_title"):
        final_title = summary_obj["suggested_title"]
        final_title_source = "generated"
    else:
        final_title = row.get("title") or row["session_key"]
        final_title_source = row.get("title_source") or "fallback"

    write_json_atomic(summary_json_path, summary_obj)
    updated_view = {
        **row,
        "title": final_title,
        "title_source": final_title_source,
        "summary_json_ref": str(summary_json_path),
        "summary_md_ref": str(summary_md_path),
        "redaction_applied": 1 if (redacted or row.get("redaction_applied")) else 0,
        "redaction_notes": json.dumps(redaction_notes, ensure_ascii=False)
        if redaction_notes
        else (row.get("redaction_notes") or "[]"),
    }
    write_text_atomic(summary_md_path, render_summary_markdown(updated_view, summary_obj))

    db.update_fields(
        row["session_key"],
        title=final_title,
        title_source=final_title_source,
        title_sha256=hash_title_state(row.get("source_title"), final_title_source),
        summarized_content_sha256=row["content_sha256"],
        summary_json_ref=str(summary_json_path),
        summary_md_ref=str(summary_md_path),
        summary_text=summary_obj["summary"],
        redaction_applied=updated_view["redaction_applied"],
        redaction_notes=updated_view["redaction_notes"],
        summary_schema_version=SUMMARY_SCHEMA_VERSION,
        summarizer_mode=summarizer_mode,
        summarizer_model=summarizer_model,
        status="summary_ready",
        last_error="",
    )
    return db.get_session(row["session_key"]) or updated_view


def _prepare_batches_internal(
    db: ArchiveDB,
    *,
    selected_keys: list[str] | None,
    out_dir: Path,
    batch_size: int = 5,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    if selected_keys is not None:
        rows = [r for k in selected_keys if (r := db.get_session(k)) is not None]
    else:
        rows = db.query_sessions(
            sources=sources,
            projects=projects,
            statuses=["normalized", "failed"],
            include_subagents=True,
            limit=limit,
        )

    pending_items: list[dict[str, Any]] = []
    for row in rows:
        if row["status"] not in ("normalized", "failed"):
            continue
        if not row.get("transcript_ref") or not Path(row["transcript_ref"]).is_file():
            continue
        if row.get("summarized_content_sha256") == row.get("content_sha256") and row.get("summary_json_ref"):
            continue
        turns = json.loads(Path(row["transcript_ref"]).read_text(encoding="utf-8"))
        item, redacted, reasons = build_worker_item(row, turns)
        if not item["excerpts"]:
            continue
        db.update_fields(
            row["session_key"],
            redaction_applied=1 if redacted else 0,
            redaction_notes=json.dumps(reasons, ensure_ascii=False),
        )
        pending_items.append(item)

    batch_paths = write_worker_batches(pending_items, out_dir, batch_size=batch_size)
    manifest = {
        "generated_at": utc_now_iso(),
        "pending_sessions": len(pending_items),
        "batch_size": batch_size,
        "batch_files": [str(p) for p in batch_paths],
        "session_keys": [it["session_key"] for it in pending_items],
    }
    write_json_atomic(out_dir / "batch-manifest.json", manifest)
    return manifest


def prepare_batches(
    config: ArchiveConfig,
    *,
    out_dir: Path,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    batch_size: int = 5,
    limit: int | None = None,
) -> dict[str, Any]:
    resolver = ProjectResolver(config.projects_map_path)
    canon_projects = [resolver.resolve_filter(p) for p in projects] if projects else None
    with ArchiveDB(config.db_path) as db:
        return _prepare_batches_internal(
            db,
            selected_keys=None,
            out_dir=out_dir,
            batch_size=batch_size,
            sources=sources,
            projects=canon_projects,
            limit=limit,
        )


def apply_summaries(
    config: ArchiveConfig,
    *,
    result_files: list[Path],
    summarizer_mode: str = "subagent",
    summarizer_model: str = "antigravity-subagent",
    publish: bool = False,
) -> dict[str, Any]:
    """Validate and apply one or more worker JSON summary files atomically per session."""
    schema = load_schema(config.schema_path)
    applied: list[str] = []
    errors: list[dict[str, str]] = []

    raw_records: list[dict[str, Any]] = []
    for rf in result_files:
        loaded = json.loads(rf.read_text(encoding="utf-8-sig"))
        if isinstance(loaded, list):
            raw_records.extend(loaded)
        elif isinstance(loaded, dict):
            raw_records.append(loaded)
        else:
            raise ValueError(f"Unexpected JSON structure in {rf}")

    with ArchiveDB(config.db_path) as db:
        for raw in raw_records:
            skey = str(raw.get("session_key") or raw.get("key") or "")
            if not skey:
                errors.append({"session_key": "<missing>", "error": "Missing session_key"})
                continue
            row = db.get_session(skey)
            if not row:
                errors.append({"session_key": skey, "error": "Session key not found in SQLite index"})
                continue
            t_ref = row.get("transcript_ref")
            if not t_ref or not Path(t_ref).is_file():
                errors.append({"session_key": skey, "error": "Local transcript.json missing"})
                continue
            try:
                turns = json.loads(Path(t_ref).read_text(encoding="utf-8"))
                valid_turns = set(range(1, len(turns) + 1))
                normalized = normalize_and_validate_summary(
                    raw,
                    expected_session_key=skey,
                    has_source_title=bool((row.get("source_title") or "").strip()),
                    valid_turn_numbers=valid_turns,
                    schema=schema,
                )
                red_notes = json.loads(row.get("redaction_notes") or "[]")
                _persist_summary(
                    db,
                    row,
                    normalized,
                    redacted=bool(row.get("redaction_applied")),
                    redaction_notes=red_notes,
                    summarizer_mode=summarizer_mode,
                    summarizer_model=summarizer_model,
                )
                applied.append(skey)
            except Exception as exc:
                db.update_fields(skey, status="failed", last_error=str(exc))
                errors.append({"session_key": skey, "error": str(exc)})

        pub_res = None
        if publish and applied:
            pub_res = _publish_internal(db, config=config, session_keys=applied)

        all_tracked = db.query_sessions(include_subagents=False)
        index_path = write_batch_index_markdown(all_tracked, config.archive_root / "INDEX.md", config.archive_root)
        summary_counts = db.get_summary_counts()
        report_md, report_json = write_report_files(
            summary_counts,
            config.archive_root / "reports",
            index_path=index_path,
            extra={"applied": len(applied), "errors": errors, "publish": pub_res},
        )

    return {
        "applied_count": len(applied),
        "applied_keys": applied,
        "error_count": len(errors),
        "errors": errors,
        "publish": pub_res,
        "index_path": str(index_path),
        "report_md": str(report_md),
        "report_json": str(report_json),
    }


def _publish_internal(
    db: ArchiveDB,
    *,
    config: ArchiveConfig,
    session_keys: list[str] | None = None,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    client: MemPalaceClient | None = None,
    on_before_step: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    mp = client or MemPalaceClient(url=config.mcp_url)
    if session_keys is not None:
        rows = [r for k in session_keys if (r := db.get_session(k)) is not None]
    else:
        rows = db.query_sessions(
            sources=sources,
            projects=projects,
            statuses=["summary_ready", "publish_pending", "indexed"],
            include_subagents=True,
        )

    added = 0
    updated = 0
    unchanged = 0
    skipped_unmapped = 0
    reconciled = 0
    failed = 0
    details: list[dict[str, Any]] = []

    for row in rows:
        if row["status"] not in ("summary_ready", "publish_pending", "indexed"):
            continue
        if not row.get("summary_json_ref") or not Path(row["summary_json_ref"]).is_file():
            continue
        wing = (row.get("wing") or "").strip()
        if not wing or row.get("project_status") != "mapped":
            skipped_unmapped += 1
            details.append({"session_key": row["session_key"], "action": "skipped_unmapped"})
            continue

        if on_before_step:
            on_before_step("publish", row["session_key"])

        summary_obj = json.loads(Path(row["summary_json_ref"]).read_text(encoding="utf-8"))
        content = build_mempalace_drawer_content(row, summary_obj)
        payload_sha = sha256_text(content)
        existing_drawer_id = (row.get("drawer_id") or "").strip()

        if (
            existing_drawer_id
            and row["status"] == "indexed"
            and row.get("published_payload_sha256") == payload_sha
            and row.get("published_wing") == wing
        ):
            unchanged += 1
            continue

        try:
            if existing_drawer_id:
                try:
                    mp.update_drawer(
                        drawer_id=existing_drawer_id,
                        wing=wing,
                        room=config.room,
                        content=content,
                    )
                    drawer_id = existing_drawer_id
                    updated += 1
                    action = "updated"
                except MemPalaceError:
                    # Remote drawer missing or uncertain — reconcile by session_key before adding
                    found_id = mp.find_drawer_by_session_key(
                        session_key=row["session_key"], wing=wing, room=config.room
                    )
                    if found_id:
                        mp.update_drawer(drawer_id=found_id, wing=wing, room=config.room, content=content)
                        drawer_id = found_id
                        reconciled += 1
                        updated += 1
                        action = "reconciled_updated"
                    else:
                        db.update_fields(row["session_key"], status="publish_pending")
                        reply = mp.add_drawer(
                            wing=wing,
                            room=config.room,
                            content=content,
                            source_file=row.get("summary_md_ref") or "",
                            added_by="session-archive",
                        )
                        drawer_id = str(reply["drawer_id"])
                        added += 1
                        action = "recreated"
            else:
                # Reconcile BEFORE adding (essential for crash recovery when status=='publish_pending')
                found_id = mp.find_drawer_by_session_key(
                    session_key=row["session_key"], wing=wing, room=config.room
                )
                if found_id:
                    mp.update_drawer(drawer_id=found_id, wing=wing, room=config.room, content=content)
                    drawer_id = found_id
                    reconciled += 1
                    updated += 1
                    action = "reconciled_existing"
                else:
                    db.update_fields(row["session_key"], status="publish_pending")
                    if on_before_step:
                        on_before_step("publish_add_call", row["session_key"])
                    reply = mp.add_drawer(
                        wing=wing,
                        room=config.room,
                        content=content,
                        source_file=row.get("summary_md_ref") or "",
                        added_by="session-archive",
                    )
                    drawer_id = str(reply["drawer_id"])
                    if on_before_step:
                        on_before_step("publish_after_remote_add", row["session_key"])
                    added += 1
                    action = "added"

            archived_at = row.get("archived_at") or utc_now_iso()
            db.update_fields(
                row["session_key"],
                drawer_id=drawer_id,
                published_payload_sha256=payload_sha,
                published_wing=wing,
                archived_at=archived_at,
                status="indexed",
                last_error="",
            )
            details.append({"session_key": row["session_key"], "drawer_id": drawer_id, "wing": wing, "action": action})
        except (MemPalaceError, OSError, ValueError, json.JSONDecodeError) as exc:
            # Keep publish_pending if we failed mid-add so next run reconciles by session_key!
            db.update_fields(row["session_key"], last_error=str(exc))
            failed += 1
            details.append({"session_key": row["session_key"], "action": "failed", "error": str(exc)})

    return {
        "added": added,
        "updated": updated,
        "unchanged": unchanged,
        "reconciled": reconciled,
        "skipped_unmapped": skipped_unmapped,
        "failed": failed,
        "details": details,
    }


def run_publish(
    config: ArchiveConfig,
    *,
    sources: list[str] | None = None,
    projects: list[str] | None = None,
    client: MemPalaceClient | None = None,
    on_before_step: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    resolver = ProjectResolver(config.projects_map_path)
    canon_projects = [resolver.resolve_filter(p) for p in projects] if projects else None
    with ArchiveDB(config.db_path) as db:
        res = _publish_internal(
            db,
            config=config,
            sources=sources,
            projects=canon_projects,
            client=client,
            on_before_step=on_before_step,
        )
        all_tracked = db.query_sessions(include_subagents=False)
        index_path = write_batch_index_markdown(all_tracked, config.archive_root / "INDEX.md", config.archive_root)
        summary_counts = db.get_summary_counts()
        report_md, report_json = write_report_files(
            summary_counts,
            config.archive_root / "reports",
            index_path=index_path,
            extra={"publish": res},
        )
    return {
        **res,
        "index_path": str(index_path),
        "report_md": str(report_md),
        "report_json": str(report_json),
    }


def run_search(
    config: ArchiveConfig,
    *,
    query: str | None = None,
    title: str | None = None,
    projects: list[str] | None = None,
    sources: list[str] | None = None,
    statuses: list[str] | None = None,
    since: str | None = None,
    before: str | None = None,
    partial_only: bool = False,
    needs_export_only: bool = False,
    semantic: bool = False,
    limit: int = 20,
) -> dict[str, Any]:
    resolver = ProjectResolver(config.projects_map_path)
    canon_projects = [resolver.resolve_filter(p) for p in projects] if projects else None

    with ArchiveDB(config.db_path) as db:
        local_hits = db.query_sessions(
            sources=sources,
            projects=canon_projects,
            statuses=statuses,
            title_contains=title,
            text_query=query,
            since=since,
            before=before,
            partial_only=partial_only,
            needs_export_only=needs_export_only,
            include_subagents=False,
            limit=limit,
        )

    semantic_hits: list[dict[str, Any]] = []
    if semantic and (query or title):
        mp = MemPalaceClient(url=config.mcp_url)
        q_text = query or title or ""
        wings = canon_projects or [None]
        for w in wings:
            res = mp.search(
                query=q_text,
                wing=w,
                room=config.room,
                limit=limit,
                candidate_strategy="union",
            )
            semantic_hits.extend(res.get("results") or [])

    return {
        "local_count": len(local_hits),
        "local_results": local_hits,
        "semantic_count": len(semantic_hits),
        "semantic_results": semantic_hits,
    }


def open_record(
    config: ArchiveConfig,
    *,
    identifier: str,
    show_turns: str | None = None,
    full_transcript: bool = False,
) -> dict[str, Any]:
    with ArchiveDB(config.db_path) as db:
        matches = db.find_by_id(identifier)
    if not matches:
        return {"found": False, "identifier": identifier}

    row = matches[0]
    summary_obj = None
    if row.get("summary_json_ref") and Path(row["summary_json_ref"]).is_file():
        summary_obj = json.loads(Path(row["summary_json_ref"]).read_text(encoding="utf-8"))

    turns_out: list[dict[str, Any]] = []
    transcript_exists = bool(row.get("transcript_ref") and Path(row["transcript_ref"]).is_file())
    if transcript_exists and (show_turns or full_transcript):
        all_turns = json.loads(Path(row["transcript_ref"]).read_text(encoding="utf-8"))
        if full_transcript:
            turns_out = [{"turn": i + 1, **t} for i, t in enumerate(all_turns)]
        elif show_turns:
            wanted = _parse_turn_spec(show_turns, len(all_turns))
            turns_out = [{"turn": n, **all_turns[n - 1]} for n in wanted]

    return {
        "found": True,
        "matches_count": len(matches),
        "record": row,
        "summary": summary_obj,
        "transcript_exists": transcript_exists,
        "turns": turns_out,
    }


def _parse_turn_spec(spec: str, total: int) -> list[int]:
    out: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start = max(1, int(a))
            end = min(total, int(b))
            out.extend(range(start, end + 1))
        else:
            n = int(part)
            if 1 <= n <= total:
                out.append(n)
    return sorted(set(out))


def generate_report(config: ArchiveConfig) -> dict[str, Any]:
    with ArchiveDB(config.db_path) as db:
        counts = db.get_summary_counts()
        all_tracked = db.query_sessions(include_subagents=False)
        index_path = write_batch_index_markdown(all_tracked, config.archive_root / "INDEX.md", config.archive_root)
        report_md, report_json = write_report_files(
            counts,
            config.archive_root / "reports",
            index_path=index_path,
        )
    return {
        "counts": counts,
        "index_path": str(index_path),
        "report_md": str(report_md),
        "report_json": str(report_json),
    }
