"""Idempotent on-demand synchronization workflow for CLI, Windows launchers, and live Graph Explorer."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from .db import ArchiveDB
from .kg_sync import sync_knowledge_graph
from .pipeline import (
    ArchiveConfig,
    generate_report,
    run_import,
    run_publish,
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


def run_sync(
    config: ArchiveConfig,
    *,
    projects: list[str] | None = None,
    all_mapped: bool = False,
    sources: list[str] | None = None,
    scan_stores: bool = False,
    limit: int | None = None,
    per_project: int | None = None,
    publish: bool = True,
    sync_kg: bool = True,
    export_offline: bool = False,
    include_pilot: bool = False,
    palace_dir: Path | None = None,
    query_mempalace: bool = True,
) -> dict[str, Any]:
    """Run an idempotent, crash-safe sync across local SQLite, MemPalace drawers, Temporal KG, and reports.

    By default (``scan_stores=False``) this executes in ~1-2 seconds:
      1. Publishes any ``summary_ready`` / ``publish_pending`` / title-updated drawers to MemPalace.
      2. Extracts new Temporal KG triples & cross-wing tunnels via ``sync_knowledge_graph``.
      3. Rebuilds ``INDEX.md`` and ``reports/latest-report.{md,json}``.
      4. Optionally re-exports offline ``archive/graph.html`` + ``archive/graph-docs.html``.

    Pass ``scan_stores=True`` (e.g. ``Sync-Memory.ps1 -ScanStores -Projects ...``) to also scan
    Antigravity/Codex/Claude stores and normalize newly added or updated sessions.
    """
    t0 = time.monotonic()
    warnings: list[str] = []
    target_projects: list[str] | None = list(projects) if projects else None

    import_res: dict[str, Any] | None = None
    if scan_stores:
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
            limit=limit,
            per_project=per_project,
            summarizer_mode="none",
            publish=False,
        )

    pub_res: dict[str, Any] = {
        "added": 0,
        "updated": 0,
        "unchanged": 0,
        "reconciled": 0,
        "failed": 0,
        "skipped": False,
    }
    if publish and query_mempalace:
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
    if sync_kg:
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
        report_res = generate_report(config)
        counts_obj = report_res.get("counts") or {}
        by_st = counts_obj.get("by_status") or {}
        awaiting_summary = int(by_st.get("normalized", 0))
        indexed_total = int(by_st.get("indexed", 0))
        total_sessions = int(counts_obj.get("total", 0))

    export_res: dict[str, Any] | None = None
    if export_offline:
        from .graph_server import export_graph_html

        export_res = export_graph_html(
            config,
            include_pilot=include_pilot,
            palace_dir=palace_dir,
            query_mempalace=query_mempalace,
        )

    elapsed = round(time.monotonic() - t0, 2)
    imp_counts = (import_res or {}).get("counts") or {}
    return {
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
