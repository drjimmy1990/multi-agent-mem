"""Idempotent on-demand synchronization workflow for CLI, Windows launchers, and live Graph Explorer."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from .db import ArchiveDB
from .graph_export import export_graph_html
from .kg_sync import sync_knowledge_graph
from .pipeline import (
    ArchiveConfig,
    _persist_summary,
    generate_report,
    run_import,
    run_publish,
)
from .summarizer import (
    DEFAULT_AGY_MODEL,
    DEFAULT_GEMINI_API_MODEL,
    VALID_SYNC_SUMMARIZERS,
    is_agy_prompt_too_long,
    is_agy_tool_attempt,
    load_schema,
    pack_agy_batches,
    summarize_batch_with_agy,
    summarize_with_auto,
    summarize_with_gemini_api,
)


def _list_tracked_projects(db_path: Path) -> list[str]:
    if not db_path.is_file():
        return []
    with ArchiveDB(db_path) as db:
        rows = db.query_sessions()
    seen: list[str] = []
    seen_set: set[str] = set()
    for r in rows:
        proj = str(r.get("project_id") or r.get("wing") or "").strip()
        if proj and proj not in seen_set:
            seen_set.add(proj)
            seen.append(proj)
    return seen


def _summarize_pending_sessions(
    config: ArchiveConfig,
    *,
    summarizer: str,
    agy_model: str,
    gemini_model: str,
    max_summarize: int,
    sources: list[str] | None,
    projects: list[str] | None,
    agy_bin: str | None = None,
    gemini_api_key: str | None = None,
    retry_failed: bool = False,
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Summarize pending sessions using Priority 1 `agy` (Hydrogen) -> Priority 2 `gemini-api`.

    Sessions whose summary already failed are only retried when ``retry_failed`` is set, so a
    session that always fails is not re-sent to a cloud model on every sync.
    """
    stats: dict[str, Any] = {
        "mode": summarizer,
        "agy_model": agy_model,
        "gemini_model": gemini_model,
        "pending_found": 0,
        "attempted": 0,
        "succeeded": 0,
        "via_agy": 0,
        "via_gemini_api": 0,
        "fallback_count": 0,
        "agy_tool_attempts": 0,
        "failed": 0,
        "skipped_cap": 0,
    }
    warnings: list[str] = []
    if summarizer == "none" or not config.db_path.is_file():
        return stats, warnings

    schema = load_schema(config.schema_path)
    with ArchiveDB(config.db_path) as db:
        rows = db.query_sessions(
            sources=sources,
            projects=projects,
            statuses=["normalized", "failed"] if retry_failed else ["normalized"],
            include_subagents=True,
        )
        eligible: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
        for row in rows:
            t_ref = row.get("transcript_ref")
            if not t_ref or not Path(t_ref).is_file():
                continue
            if row.get("summarized_content_sha256") == row.get("content_sha256") and row.get("summary_json_ref"):
                continue
            try:
                turns = json.loads(Path(t_ref).read_text(encoding="utf-8"))
            except Exception as exc:
                warnings.append(f"Skipping unreadable transcript {row['session_key']}: {exc}")
                continue
            if not isinstance(turns, list) or not turns:
                continue
            eligible.append((row, turns))

        stats["pending_found"] = len(eligible)
        if not eligible:
            return stats, warnings

        cap = int(max_summarize) if max_summarize and max_summarize > 0 else len(eligible)
        if len(eligible) > cap:
            stats["skipped_cap"] = len(eligible) - cap
            eligible = eligible[:cap]

        total = len(eligible)
        stats["attempted"] = total
        done = 0

        def _emit(msg: str, engine: str = "") -> None:
            if progress_cb:
                progress_cb(
                    {
                        "stage": "summarize",
                        "message": msg,
                        "done": done,
                        "total": total,
                        "engine": engine,
                    }
                )

        # Batch up to 5 sessions per `agy` call to amortize CLI bootstrap time (~6s/session vs ~25s/session),
        # packed by size (AGY_BATCH_PROMPT_BUDGET); a session too big to share a call is summarized on its own.
        if summarizer in ("auto", "agy"):
            chunks = pack_agy_batches(eligible, max_items=5)
        else:
            chunks = [eligible[i : i + 5] for i in range(0, total, 5)]
        agy_unavailable_reason: str | None = None

        for chunk in chunks:
            completed_keys: set[str] = set()

            if summarizer in ("auto", "agy") and len(chunk) > 1 and agy_unavailable_reason is None:
                _emit(
                    f"Summarizing batch {done + 1}-{min(total, done + len(chunk))}/{total} via agy ({agy_model})…",
                    engine="agy",
                )
                try:
                    batch_out = summarize_batch_with_agy(
                        chunk,
                        model=agy_model,
                        schema=schema,
                        agy_bin=agy_bin,
                    )
                    for row, _ in chunk:
                        skey = row["session_key"]
                        if skey not in batch_out:
                            continue
                        sobj, red_applied, red_notes = batch_out[skey]
                        _persist_summary(
                            db,
                            row,
                            sobj,
                            redacted=red_applied,
                            redaction_notes=red_notes,
                            summarizer_mode="agy",
                            summarizer_model=agy_model,
                        )
                        completed_keys.add(skey)
                        stats["succeeded"] += 1
                        stats["via_agy"] += 1
                        done += 1
                except Exception as exc:
                    # A failed batch is not proof agy is down: retry these sessions one by one, and only
                    # a failed single-session agy call (below) switches the rest of the run to Gemini.
                    warnings.append(f"agy batch failed ({agy_model}), retrying sessions one at a time: {exc}")

            for row, turns in chunk:
                skey = row["session_key"]
                if skey in completed_keys:
                    continue
                eff_mode = "gemini-api" if (summarizer == "auto" and agy_unavailable_reason is not None) else summarizer
                engine_lbl = f"agy ({agy_model})" if eff_mode in ("auto", "agy") else f"Gemini API ({gemini_model})"
                _emit(f"Summarizing {done + 1}/{total} via {engine_lbl}…", engine=eff_mode)
                try:
                    if eff_mode == "gemini-api" and summarizer == "auto" and agy_unavailable_reason is not None:
                        sobj, red_applied, red_notes = summarize_with_gemini_api(
                            row,
                            turns,
                            model=gemini_model,
                            schema=schema,
                            api_key=gemini_api_key,
                        )
                        used_engine, used_model, fb_reason = "gemini-api", gemini_model, agy_unavailable_reason
                    else:
                        sobj, red_applied, red_notes, used_engine, used_model, fb_reason = summarize_with_auto(
                            row,
                            turns,
                            summarizer=eff_mode,
                            agy_model=agy_model,
                            gemini_model=gemini_model,
                            schema=schema,
                            agy_bin=agy_bin,
                            gemini_api_key=gemini_api_key,
                        )
                        if fb_reason and is_agy_prompt_too_long(fb_reason):
                            # One oversized session is not proof agy is down: keep using agy for the rest.
                            warnings.append(f"{skey} too long for agy; summarized via Gemini API ({gemini_model})")
                        elif fb_reason and is_agy_tool_attempt(fb_reason):
                            # Something in this session's text made agy reach for a tool; it was stopped. Only this
                            # session goes to the Gemini API (plain REST, no tools); agy stays in use for the rest.
                            stats["agy_tool_attempts"] += 1
                            warnings.append(
                                f"{skey}: agy started a tool while summarizing and was stopped; "
                                f"summarized via Gemini API ({gemini_model}) instead"
                            )
                        elif fb_reason and agy_unavailable_reason is None:
                            agy_unavailable_reason = fb_reason
                            warnings.append(f"agy fallback to Gemini API ({gemini_model}): {fb_reason}")

                    _persist_summary(
                        db,
                        row,
                        sobj,
                        redacted=red_applied,
                        redaction_notes=red_notes,
                        summarizer_mode=used_engine,
                        summarizer_model=used_model,
                    )
                    stats["succeeded"] += 1
                    if used_engine == "agy":
                        stats["via_agy"] += 1
                    else:
                        stats["via_gemini_api"] += 1
                    if fb_reason:
                        stats["fallback_count"] += 1
                except Exception as exc:
                    if is_agy_tool_attempt(str(exc)):
                        stats["agy_tool_attempts"] += 1
                    db.update_fields(skey, status="failed", last_error=str(exc))
                    stats["failed"] += 1
                    warnings.append(f"Summarize failed for {skey}: {exc}")
                done += 1

    return stats, warnings


def run_sync(
    config: ArchiveConfig,
    *,
    projects: list[str] | None = None,
    all_mapped: bool = False,
    sources: list[str] | None = None,
    scan_stores: bool = False,
    limit: int | None = None,
    per_project: int | None = None,
    summarizer: str = "none",
    agy_model: str = DEFAULT_AGY_MODEL,
    gemini_model: str = DEFAULT_GEMINI_API_MODEL,
    max_summarize: int = 10,
    agy_bin: str | None = None,
    gemini_api_key: str | None = None,
    retry_failed: bool = False,
    publish: bool = True,
    sync_kg: bool = True,
    export_offline: bool = False,
    include_pilot: bool = False,
    palace_dir: Path | None = None,
    query_mempalace: bool = True,
    progress_cb: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Run an idempotent, crash-safe sync across SQLite, auto-summarizer, MemPalace drawers, Temporal KG & reports.

    When ``summarizer`` is ``"auto"`` (Priority 1: headless ``agy`` Hydrogen -> Priority 2: Gemini API fallback),
    ``"agy"``, or ``"gemini-api"``, any pending unsummarized sessions (capped by ``max_summarize``) are summarized
    and persisted atomically before publishing to MemPalace and syncing Temporal KG triples/tunnels.
    """
    sum_mode = (summarizer or "none").strip().lower()
    if sum_mode not in VALID_SYNC_SUMMARIZERS:
        raise ValueError(f"Unsupported sync summarizer: {summarizer!r}. Choose from {VALID_SYNC_SUMMARIZERS}")

    t0 = time.monotonic()
    warnings: list[str] = []
    target_projects: list[str] | None = list(projects) if projects else None

    def _emit_stage(stage: str, message: str, done: int = 0, total: int = 0) -> None:
        if progress_cb:
            progress_cb({"stage": stage, "message": message, "done": done, "total": total})

    import_res: dict[str, Any] | None = None
    if scan_stores:
        _emit_stage("scan", "Scanning Antigravity, Codex & Claude stores…")
        if not target_projects and not all_mapped:
            tracked = _list_tracked_projects(config.db_path)
            if tracked:
                target_projects = tracked
            else:
                warnings.append("No previously tracked projects in archive.sqlite; scanning all mapped projects.")
        import_res = run_import(
            config,
            sources=sources,
            projects=target_projects,
            include_needs_export=False,
            limit=limit,
            per_project=per_project,
            summarizer_mode="none",
            publish=False,
        )

    sum_res, sum_warnings = _summarize_pending_sessions(
        config,
        summarizer=sum_mode,
        agy_model=agy_model or DEFAULT_AGY_MODEL,
        gemini_model=gemini_model or DEFAULT_GEMINI_API_MODEL,
        max_summarize=max_summarize,
        sources=sources,
        projects=target_projects,
        agy_bin=agy_bin,
        gemini_api_key=gemini_api_key,
        retry_failed=retry_failed,
        progress_cb=progress_cb,
    )
    warnings.extend(sum_warnings)

    pub_res: dict[str, Any] = {
        "added": 0,
        "updated": 0,
        "unchanged": 0,
        "reconciled": 0,
        "failed": 0,
        "skipped": False,
    }
    if publish and query_mempalace:
        _emit_stage("publish", "Publishing ready summaries to MemPalace…")
        if config.db_path.is_file():
            try:
                pub_res = run_publish(config, sources=sources, projects=target_projects)
            except Exception as exc:  # pragma: no cover - network/daemon outage guard
                pub_res["failed"] = 1
                warnings.append(f"MemPalace publish skipped: {exc}")
        else:
            pub_res["skipped"] = True

    kg_res: dict[str, Any] = {
        "mempalace_available": False,
        "triples_added": 0,
        "triples_skipped_existing": 0,
        "tunnels_added": 0,
        "tunnels_skipped_existing": 0,
        "skipped": False,
    }
    if sync_kg and query_mempalace:
        _emit_stage("kg", "Syncing Temporal KG triples & cross-wing tunnels…")
        try:
            kg_res = sync_knowledge_graph(
                config,
                projects=target_projects,
                dry_run=not query_mempalace,
                palace_dir=palace_dir,
            )
            for w in kg_res.get("warnings") or []:
                warnings.append(str(w))
        except Exception as exc:  # pragma: no cover - defensive guard
            warnings.append(f"KG sync error: {exc}")

    report_res: dict[str, Any] | None = None
    awaiting_summary = 0
    indexed_total = 0
    total_sessions = 0
    if config.db_path.is_file():
        _emit_stage("report", "Rebuilding archive reports & index…")
        report_res = generate_report(config)
        counts_obj = report_res.get("counts") or {}
        by_st = counts_obj.get("by_status") or {}
        awaiting_summary = int(by_st.get("normalized", 0))
        indexed_total = int(by_st.get("indexed", 0))
        total_sessions = int(counts_obj.get("total", 0))

    export_res: dict[str, Any] | None = None
    if export_offline:
        _emit_stage("export", "Refreshing offline Graph Explorer & Docs HTML…")
        export_res = export_graph_html(
            config,
            include_pilot=include_pilot,
            palace_dir=palace_dir,
            query_mempalace=query_mempalace,
        )

    elapsed = round(time.monotonic() - t0, 2)
    imp_counts = (import_res or {}).get("counts") or {}
    result = {
        "ok": True,
        "scan_stores": bool(scan_stores),
        "projects_scope": target_projects if target_projects is not None else ("all_mapped" if all_mapped else "tracked"),
        "duration_sec": elapsed,
        "total_sessions": total_sessions,
        "indexed_sessions": indexed_total,
        "awaiting_summary": awaiting_summary,
        "import": {
            "normalized_new": int(imp_counts.get("normalized_new", 0)),
            "title_only_updated": int(imp_counts.get("title_only_updated", 0)),
            "content_changed": int(imp_counts.get("content_changed", 0)),
            "unchanged": int(imp_counts.get("unchanged", 0)),
        },
        "summarize": sum_res,
        "publish": {
            "added": int(pub_res.get("added", 0)),
            "updated": int(pub_res.get("updated", 0)),
            "reconciled": int(pub_res.get("reconciled", 0)),
            "unchanged": int(pub_res.get("unchanged", 0)),
            "failed": int(pub_res.get("failed", 0)),
        },
        "kg": {
            "mempalace_available": bool(kg_res.get("mempalace_available", False)),
            "triples_added": int(kg_res.get("triples_added", 0)),
            "triples_skipped_existing": int(kg_res.get("triples_skipped_existing", 0)),
            "tunnels_added": int(kg_res.get("tunnels_added", 0)),
            "tunnels_skipped_existing": int(kg_res.get("tunnels_skipped_existing", 0)),
        },
        "export": {
            "output": export_res["output"],
            "docs_output": export_res["docs_output"],
            "nodes": export_res["counts"]["nodes"],
            "edges": export_res["counts"]["edges"],
        } if export_res else None,
        "warnings": warnings,
    }
    _emit_stage("done", f"Synced ({elapsed}s)")
    return result
