#!/usr/bin/env python3
"""Repeatable CLI for local session archiving backed by SQLite and MemPalace.

Examples:
  python archive/session_archive.py inventory
  python archive/session_archive.py dry-run --project memory web_platform --per-project 3
  python archive/session_archive.py import --project memory --limit 5 --prepare-batches archive/batches/b1
  python archive/session_archive.py apply-summaries archive/batches/b1/result-*.json --publish
  python archive/session_archive.py search --project memory --query "ذاكرة" --semantic
  python archive/session_archive.py open codex_00000000-0000-4000-8000-000000000001 --turns 1-5
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ARCHIVE_DIR = Path(__file__).resolve().parent
if str(ARCHIVE_DIR) not in sys.path:
    sys.path.insert(0, str(ARCHIVE_DIR))

from archiver import ALL_SOURCES, DEFAULT_MCP_URL, DEFAULT_ROOM  # noqa: E402
from archiver.adapters import StoreRoots  # noqa: E402
from archiver.graph_server import export_graph_html, serve_graph  # noqa: E402
from archiver.graph_ui import VALID_LAYOUTS, VALID_SKINS  # noqa: E402
from archiver.kg_sync import sync_knowledge_graph  # noqa: E402
from archiver.summarizer import (  # noqa: E402
    DEFAULT_AGY_MODEL,
    DEFAULT_GEMINI_API_MODEL,
    VALID_SYNC_SUMMARIZERS,
)
from archiver.sync_ops import run_sync  # noqa: E402
from archiver.pipeline import (  # noqa: E402
    ArchiveConfig,
    apply_summaries,
    generate_report,
    open_record,
    prepare_batches,
    run_dry_run,
    run_import,
    run_inventory,
    run_publish,
    run_search,
)


def _build_config(args: argparse.Namespace) -> ArchiveConfig:
    ws = ARCHIVE_DIR.parent
    archive_root = Path(args.archive_root).resolve() if args.archive_root else (ws / "archive")
    db_path = Path(args.db).resolve() if args.db else (archive_root / "archive.sqlite")
    projects_map = Path(args.projects_map).resolve() if args.projects_map else (ARCHIVE_DIR / "projects.json")
    schema_path = Path(args.schema).resolve() if args.schema else (ws / "memory-kit" / "session-summary.schema.json")
    roots = StoreRoots.default(Path(args.home).resolve() if args.home else None)
    return ArchiveConfig(
        archive_root=archive_root,
        db_path=db_path,
        projects_map_path=projects_map,
        schema_path=schema_path,
        store_roots=roots,
        mcp_url=args.mcp_url,
        room=args.room,
        active_grace_seconds=args.active_grace_seconds,
    )


def _add_common_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--archive-root", help="Override private archive directory (default: D:\\DEV\\memory\\archive)")
    parser.add_argument("--db", help="Override SQLite state DB path (default: <archive-root>/archive.sqlite)")
    parser.add_argument("--projects-map", help="Override projects.json path")
    parser.add_argument("--schema", help="Override session-summary.schema.json path")
    parser.add_argument("--home", help="Override user home directory for source stores (useful for isolated tests)")
    parser.add_argument("--mcp-url", default=DEFAULT_MCP_URL, help=f"MemPalace Streamable HTTP URL (default: {DEFAULT_MCP_URL})")
    parser.add_argument("--room", default=DEFAULT_ROOM, help=f"MemPalace room name (default: {DEFAULT_ROOM})")
    parser.add_argument("--active-grace-seconds", type=int, default=120, help="Skip transcripts modified within last N seconds (default: 120; 0 disables)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON output")


def _add_filter_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--source",
        nargs="+",
        choices=list(ALL_SOURCES),
        help="Filter to one or more sources",
    )
    parser.add_argument(
        "--project",
        nargs="+",
        help="Filter to one or more canonical projects / wings / aliases",
    )
    parser.add_argument("--include-subagents", action="store_true", help="Include nested subagent conversations")
    parser.add_argument("--include-unmapped", action="store_true", help="Include sessions with unmapped projects")
    parser.add_argument("--exclude-partial", action="store_true", help="Exclude partial/FTS-only sessions")
    parser.add_argument("--exclude-needs-export", action="store_true", help="Exclude needs_export sessions")
    parser.add_argument("--limit", type=int, help="Maximum total sessions in this batch")
    parser.add_argument("--per-project", type=int, help="Maximum readable sessions per project")
    parser.add_argument("--per-source", type=int, help="Maximum readable sessions per source")
    parser.add_argument("--per-project-source", type=int, help="Maximum readable sessions per (project, source) pair")


def _print_inventory(res: dict) -> None:
    print(f"Sources scanned: {', '.join(res['sources_scanned'])}")
    print(f"Total matched top-level records: {res['total_matched']}\n")
    print("By Source:")
    print(f"{'Source':<18} {'Discovered':>10} {'TopLevel':>9} {'SubSkipped':>10} {'Full':>7} {'Partial':>8} {'NeedsExp':>9} {'Mapped':>7} {'Unmapped':>9}")
    for src, s in sorted(res["by_source"].items()):
        print(
            f"{src:<18} {s['discovered']:>10} {s['top_level']:>9} {s['subagents_skipped']:>10} "
            f"{s['readable_full']:>7} {s['partial']:>8} {s['needs_export']:>9} {s['mapped']:>7} {s['unmapped']:>9}"
        )
    print("\nTop Projects:")
    print(f"{'Project':<26} {'Status':<9} {'Total':>6} {'Full':>6} {'Partial':>8} {'NeedsExp':>9} {'Latest':<20} Sources")
    for p in res["by_project"][:25]:
        print(
            f"{p['project_id']:<26} {p['project_status']:<9} {p['total']:>6} {p['readable_full']:>6} "
            f"{p['partial']:>8} {p['needs_export']:>9} {p['latest_activity'][:19]:<20} {','.join(p['sources'])}"
        )
    if res["partial_reasons"]:
        print("\nPartial reasons:", res["partial_reasons"])
    if res["needs_export_reasons"]:
        print("Needs-export reasons:", res["needs_export_reasons"])


def _print_dry_run(res: dict) -> None:
    print(f"Dry-run selected: {res['selected_count']} sessions (no writes performed)")
    print("Planned actions:", res["plan_counts"])
    for it in res["items"][:40]:
        flag = f" [PARTIAL:{it['partial_reason']}]" if it["is_partial"] else ""
        if it["action"] == "needs_export":
            flag = f" [NEEDS_EXPORT:{it['partial_reason']}]"
        print(
            f"  - {it['action']:<27} | {it['project_id'] or 'unmapped':<20} | {it['source']:<15} | "
            f"{str(it['started_at'] or '—')[:10]} | {it['title'][:55]}{flag}"
        )
    if len(res["items"]) > 40:
        print(f"  ... ({len(res['items']) - 40} more)")


def _print_search(res: dict) -> None:
    print(f"Local SQLite matches: {res['local_count']}")
    for r in res["local_results"]:
        print(
            f"  - {r['session_key']} | wing={r.get('wing') or 'unmapped'} | {r['status']} | "
            f"{str(r.get('started_at') or '—')[:10]} | [{r.get('title_source')}] {r.get('title')}"
        )
        if r.get("summary_md_ref"):
            print(f"      summary: {r['summary_md_ref']}")
        if r.get("transcript_ref"):
            print(f"      transcript: {r['transcript_ref']}")
        if r.get("drawer_id"):
            print(f"      drawer_id: {r['drawer_id']}")
    if res["semantic_count"]:
        print(f"\nMemPalace semantic matches: {res['semantic_count']}")
        for hit in res["semantic_results"]:
            first_line = (hit.get("text") or "").splitlines()[0] if hit.get("text") else ""
            print(
                f"  - {hit.get('drawer_id')} | wing={hit.get('wing')} | sim={hit.get('similarity')} | {first_line}"
            )
            if hit.get("source_path"):
                print(f"      source_path: {hit['source_path']}")


def _print_open(res: dict) -> None:
    if not res["found"]:
        print(f"No session found matching: {res['identifier']}")
        return
    r = res["record"]
    print(f"Session Key : {r['session_key']}")
    print(f"Source      : {r['source']} ({r['source_session_id']})")
    print(f"Project/Wing: {r.get('project_id') or 'unmapped'} (wing={r.get('wing') or '-'}, {r.get('project_status')})")
    print(f"Title       : {r.get('title')} [{r.get('title_source')}]")
    print(f"Dates       : {r.get('started_at')} -> {r.get('last_activity_at')} (fs hint: {r.get('fs_mtime_hint')})")
    print(f"Status      : {r.get('status')} | extraction={r.get('extraction_mode')} | partial={bool(r.get('is_partial'))} ({r.get('partial_reason')})")
    print(f"Turns       : {r.get('turn_count')} (user={r.get('user_turns')}, assistant={r.get('assistant_turns')})")
    print(f"Drawer ID   : {r.get('drawer_id') or '-'}")
    print(f"Summary MD  : {r.get('summary_md_ref') or '-'}")
    print(f"Transcript  : {r.get('transcript_ref') or '-'} (exists={res['transcript_exists']})")
    print(f"Source Ref  : {r.get('source_ref') or '-'}")
    if res.get("summary"):
        s = res["summary"]
        print("\n--- Summary ---")
        print(s["summary"])
        if s.get("outcomes"):
            print("Outcomes:", "; ".join(s["outcomes"]))
        if s.get("decisions"):
            print("Decisions:", json.dumps(s["decisions"], ensure_ascii=False))
        if s.get("open_items"):
            print("Open items:", "; ".join(s["open_items"]))
        print("Source turns:", ", ".join(s.get("source_turns") or []))
    if res.get("turns"):
        print(f"\n--- Transcript Turns ({len(res['turns'])}) ---")
        for t in res["turns"]:
            print(f"[Turn {t['turn']} | {t['role']} | {t.get('time') or ''}]\n{t['text'][:800]}\n")


def _print_sync_kg(res: dict) -> None:
    mode = "DRY-RUN (no writes)" if res.get("dry_run") else "LIVE SYNC"
    print(f"Temporal KG & Tunnel Sync [{mode}] | MemPalace reachable: {res.get('mempalace_available')}")
    print(
        f"  Scanned : {res.get('sessions_scanned')} session(s), "
        f"{res.get('decisions_drawers_scanned', 0)} decision drawer(s) across {res.get('wings_scanned')} wing(s)"
    )
    print(
        f"  Triples : planned={res.get('triples_planned')} | "
        f"added={res.get('triples_added')} | skipped_existing={res.get('triples_skipped_existing')}"
    )
    print(
        f"  Tunnels : planned={res.get('tunnels_planned')} | "
        f"added={res.get('tunnels_added')} | skipped_existing={res.get('tunnels_skipped_existing')}"
        + (
            f" | skipped_unpublished={res.get('tunnels_skipped_unpublished')}"
            if res.get("tunnels_skipped_unpublished")
            else ""
        )
    )
    entities = res.get("entities_discovered") or []
    print(f"  Entities ({len(entities)}): {', '.join(entities)}")
    if res.get("sample_triples"):
        print("\nSample Triples:")
        for tr in res["sample_triples"][:20]:
            vf = tr.get("valid_from") or "—"
            print(
                f"  - [{tr['status']}] {tr['subject']} --[{tr['predicate']}]--> {tr['object']} "
                f"(valid_from={vf}, evidence={tr.get('evidence_count')})"
            )
    if res.get("sample_tunnels"):
        print("\nPlanned/Synced Cross-Wing Tunnels:")
        for tun in res["sample_tunnels"][:20]:
            print(
                f"  - [{tun['status']}] {tun['source_wing']} <--> {tun['target_wing']} "
                f"| {tun['label']} (score={tun.get('score')})"
            )
    if res.get("warnings"):
        print("\nWarnings:")
        for w in res["warnings"]:
            print(f"  ! {w}")


def _print_sync(res: dict) -> None:
    imp = res.get("import") or {}
    sm = res.get("summarize") or {}
    pub = res.get("publish") or {}
    kg = res.get("kg") or {}
    print(
        f"Memory Sync Complete ({res.get('duration_sec')}s) | "
        f"MemPalace: {'ONLINE' if kg.get('mempalace_available') else 'OFFLINE'}"
    )
    if res.get("scan_stores"):
        print(
            f"  Store Scan : +{imp.get('normalized_new', 0)} new | "
            f"{imp.get('title_only_updated', 0)} title updated | "
            f"{imp.get('content_changed', 0)} content changed | "
            f"{imp.get('unchanged', 0)} unchanged"
        )
    if sm.get("mode") and sm.get("mode") != "none":
        fb_note = f" | fallback={sm.get('fallback_count')}" if sm.get("fallback_count") else ""
        cap_note = f" | capped={sm.get('skipped_cap')}" if sm.get("skipped_cap") else ""
        print(
            f"  Summarize  : mode={sm.get('mode')} | +{sm.get('succeeded', 0)}/{sm.get('attempted', 0)} "
            f"(agy={sm.get('via_agy', 0)}, gemini-api={sm.get('via_gemini_api', 0)}, failed={sm.get('failed', 0)})"
            f"{fb_note}{cap_note}"
        )
    print(
        f"  Publish    : +{pub.get('added', 0)} added | {pub.get('updated', 0)} updated | "
        f"{pub.get('reconciled', 0)} reconciled | {pub.get('failed', 0)} failed"
    )
    print(
        f"  Temporal KG: +{kg.get('triples_added', 0)} triples ({kg.get('triples_skipped_existing', 0)} existing) | "
        f"+{kg.get('tunnels_added', 0)} tunnels ({kg.get('tunnels_skipped_existing', 0)} existing)"
    )
    print(
        f"  Archive    : {res.get('indexed_sessions', 0)}/{res.get('total_sessions', 0)} indexed"
        + (f" | {res.get('awaiting_summary')} awaiting summary" if res.get("awaiting_summary") else "")
    )
    if res.get("export"):
        ex = res["export"]
        print(f"  Offline UI : {ex['output']} ({ex['nodes']} nodes, {ex['edges']} edges)")
    if res.get("warnings"):
        print("\nWarnings:")
        for w in res["warnings"]:
            print(f"  ! {w}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Repeatable local session archive CLI backed by SQLite + MemPalace.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inv = sub.add_parser("inventory", help="Read-only discovery and inventory counts across stores")
    _add_common_flags(p_inv)
    p_inv.add_argument("--source", nargs="+", choices=list(ALL_SOURCES))
    p_inv.add_argument("--project", nargs="+")
    p_inv.add_argument("--include-subagents", action="store_true")
    p_inv.add_argument("--save-state", action="store_true", help="Record discovered rows in SQLite without writing transcripts")

    p_dry = sub.add_parser("dry-run", help="Plan import actions without writing files or calling any model")
    _add_common_flags(p_dry)
    _add_filter_flags(p_dry)

    p_imp = sub.add_parser("import", help="Normalize sessions into archive + SQLite; optionally batch, summarize, publish")
    _add_common_flags(p_imp)
    _add_filter_flags(p_imp)
    p_imp.add_argument("--summarizer", choices=["none", "ollama", "test-mock"], default="none")
    p_imp.add_argument("--model", default="", help="Local Ollama model name (when --summarizer ollama)")
    p_imp.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    p_imp.add_argument("--prepare-batches", help="Directory to export redacted worker excerpt batches for pending sessions")
    p_imp.add_argument("--batch-size", type=int, default=5, help="Sessions per worker batch file")
    p_imp.add_argument("--publish", action="store_true", help="Publish ready/updated summaries to MemPalace")

    p_prep = sub.add_parser("prepare-batches", help="Export redacted excerpt patches for pending (unsummarized) sessions")
    _add_common_flags(p_prep)
    p_prep.add_argument("--out-dir", required=True, help="Output directory for worker-batch-*.json files")
    p_prep.add_argument("--source", nargs="+", choices=list(ALL_SOURCES))
    p_prep.add_argument("--project", nargs="+")
    p_prep.add_argument("--batch-size", type=int, default=5)
    p_prep.add_argument("--limit", type=int)

    p_apply = sub.add_parser("apply-summaries", help="Validate & apply worker summary JSON file(s) atomically")
    _add_common_flags(p_apply)
    p_apply.add_argument("files", nargs="+", help="One or more worker result JSON files")
    p_apply.add_argument("--summarizer-mode", default="subagent")
    p_apply.add_argument("--summarizer-model", default="antigravity-subagent")
    p_apply.add_argument("--publish", action="store_true")

    p_pub = sub.add_parser("publish", help="Publish summary_ready / publish_pending sessions to MemPalace (resumable)")
    _add_common_flags(p_pub)
    p_pub.add_argument("--source", nargs="+", choices=list(ALL_SOURCES))
    p_pub.add_argument("--project", nargs="+")

    p_search = sub.add_parser("search", help="Search local SQLite archive index (and optionally MemPalace semantic search)")
    _add_common_flags(p_search)
    p_search.add_argument("--query", help="Text query across title/summary/project/session_key (and semantic query)")
    p_search.add_argument("--title", help="Filter by title substring")
    p_search.add_argument("--project", nargs="+")
    p_search.add_argument("--source", nargs="+", choices=list(ALL_SOURCES))
    p_search.add_argument("--status", nargs="+")
    p_search.add_argument("--since", help="ISO date/datetime lower bound (inclusive)")
    p_search.add_argument("--before", help="ISO date/datetime upper bound (exclusive)")
    p_search.add_argument("--partial-only", action="store_true")
    p_search.add_argument("--needs-export", action="store_true")
    p_search.add_argument("--semantic", action="store_true", help="Also query MemPalace MCP search")
    p_search.add_argument("--limit", type=int, default=20)

    p_open = sub.add_parser("open", help="Open an archived session record by session_key, source UUID, or drawer_id")
    _add_common_flags(p_open)
    p_open.add_argument("identifier", help="session_key, source UUID, or MemPalace drawer_id")
    p_open.add_argument("--turns", help="Turn numbers/ranges to display, e.g. 1-5,12")
    p_open.add_argument("--full", action="store_true", help="Print all extracted turns")

    p_rep = sub.add_parser("report", help="Generate latest Markdown + JSON report and rebuild INDEX.md")
    _add_common_flags(p_rep)

    p_exp = sub.add_parser("export-graph", help="Export a 100% self-contained offline interactive Memory Graph Explorer HTML")
    _add_common_flags(p_exp)
    p_exp.add_argument("--output", help="Output HTML path (default: <archive-root>/graph.html)")
    p_exp.add_argument("--project", nargs="+", help="Filter to one or more canonical projects / wings / aliases")
    p_exp.add_argument("--source", nargs="+", choices=list(ALL_SOURCES), help="Filter to one or more client sources")
    p_exp.add_argument("--include-pilot", action="store_true", help="Include the 25-session archive_pilot reference wing")
    p_exp.add_argument("--default-skin", choices=list(VALID_SKINS), default="nebula", help="Initial visual skin (default: nebula)")
    p_exp.add_argument("--default-layout", choices=list(VALID_LAYOUTS), default="force3d", help="Initial layout (default: force3d)")

    p_srv = sub.add_parser("serve-graph", help="Run read-only local HTTP server with live graph, hybrid search, and transcript APIs")
    _add_common_flags(p_srv)
    p_srv.add_argument("--host", default="127.0.0.1", help="Loopback bind host (default: 127.0.0.1)")
    p_srv.add_argument("--port", type=int, default=8766, help="Port to listen on (default: 8766)")
    p_srv.add_argument("--include-pilot", action="store_true", help="Include the 25-session archive_pilot reference wing")
    p_srv.add_argument("--default-skin", choices=list(VALID_SKINS), default="nebula", help="Initial visual skin (default: nebula)")
    p_srv.add_argument("--default-layout", choices=list(VALID_LAYOUTS), default="force3d", help="Initial layout (default: force3d)")
    p_srv.add_argument("--open", action=argparse.BooleanOptionalAction, default=False, help="Open the explorer in the default browser (--open / --no-open)")
    p_srv.add_argument("--allow-sync", action=argparse.BooleanOptionalAction, default=True, help="Enable CSRF-protected POST /api/sync button in live UI (--allow-sync / --no-allow-sync)")

    p_sync = sub.add_parser("sync", help="Run idempotent sync: publish ready drawers, sync Temporal KG/tunnels, rebuild reports & optional store scan/offline export")
    _add_common_flags(p_sync)
    p_sync.add_argument("--source", nargs="+", choices=list(ALL_SOURCES), help="Filter store scan/publish to specific sources")
    p_sync.add_argument("--project", nargs="+", help="Filter sync to specific project(s) / wing(s)")
    p_sync.add_argument("--all-mapped", action="store_true", help="When --scan-stores is enabled, scan all mapped projects in projects.json")
    p_sync.add_argument("--scan-stores", action="store_true", help="Also scan Antigravity/Codex/Claude stores to normalize new or updated sessions")
    p_sync.add_argument("--limit", type=int, help="Max sessions to normalize when --scan-stores is set")
    p_sync.add_argument("--per-project", type=int, help="Max sessions per project when --scan-stores is set")
    p_sync.add_argument(
        "--summarizer",
        choices=list(VALID_SYNC_SUMMARIZERS),
        default="none",
        help="Auto-summarize pending sessions: auto (Priority 1: agy Hydrogen -> Priority 2: Gemini API), agy, gemini-api, or none (default: none)",
    )
    p_sync.add_argument("--agy-model", default=DEFAULT_AGY_MODEL, help=f"Antigravity CLI model for agy/auto (default: {DEFAULT_AGY_MODEL})")
    p_sync.add_argument("--gemini-model", default=DEFAULT_GEMINI_API_MODEL, help=f"Gemini API fallback model (default: {DEFAULT_GEMINI_API_MODEL})")
    p_sync.add_argument("--max-summarize", type=int, default=10, help="Max pending sessions to summarize in one sync run (default: 10)")
    p_sync.add_argument("--retry-failed", action="store_true", help="Also retry sessions whose earlier summary attempt failed (off by default, so failures are not re-sent to a cloud model on every sync)")
    p_sync.add_argument("--export-graph", action="store_true", help="Also refresh offline archive/graph.html + graph-docs.html")
    p_sync.add_argument("--include-pilot", action="store_true", help="Include archive_pilot wing when exporting offline graph")
    p_sync.add_argument("--palace-dir", help="Override MemPalace directory (default: <workspace>/palace)")

    p_kg = sub.add_parser("sync-kg", help="Synchronize canonical tech/platform/decision triples and cross-wing tunnels into MemPalace KG")
    _add_common_flags(p_kg)
    p_kg.add_argument("--project", nargs="+", help="Filter to one or more canonical projects / wings / aliases")
    p_kg.add_argument("--dry-run", action="store_true", help="Plan KG triples and cross-wing tunnels without writing to MemPalace")
    p_kg.add_argument("--palace-dir", help="Override MemPalace directory (default: <workspace>/palace)")

    args = parser.parse_args(argv)
    config = _build_config(args)

    if args.cmd == "inventory":
        res = run_inventory(
            config,
            sources=args.source,
            projects=args.project,
            include_subagents=args.include_subagents,
            save_state=args.save_state,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_inventory(res)
        return 0

    if args.cmd == "dry-run":
        res = run_dry_run(
            config,
            sources=args.source,
            projects=args.project,
            include_subagents=args.include_subagents,
            include_unmapped=args.include_unmapped,
            include_partial=not args.exclude_partial,
            include_needs_export=not args.exclude_needs_export,
            limit=args.limit,
            per_project=args.per_project,
            per_source=args.per_source,
            per_project_source=args.per_project_source,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_dry_run(res)
        return 0

    if args.cmd == "import":
        res = run_import(
            config,
            sources=args.source,
            projects=args.project,
            include_subagents=args.include_subagents,
            include_unmapped=args.include_unmapped,
            include_partial=not args.exclude_partial,
            include_needs_export=not args.exclude_needs_export,
            limit=args.limit,
            per_project=args.per_project,
            per_source=args.per_source,
            per_project_source=args.per_project_source,
            summarizer_mode=args.summarizer,
            summarizer_model=args.model,
            ollama_url=args.ollama_url,
            publish=args.publish,
            prepare_batch_dir=Path(args.prepare_batches).resolve() if args.prepare_batches else None,
            batch_size=args.batch_size,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "prepare-batches":
        res = prepare_batches(
            config,
            out_dir=Path(args.out_dir).resolve(),
            sources=args.source,
            projects=args.project,
            batch_size=args.batch_size,
            limit=args.limit,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "apply-summaries":
        res = apply_summaries(
            config,
            result_files=[Path(f).resolve() for f in args.files],
            summarizer_mode=args.summarizer_mode,
            summarizer_model=args.summarizer_model,
            publish=args.publish,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["error_count"] == 0 else 2

    if args.cmd == "publish":
        res = run_publish(config, sources=args.source, projects=args.project)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["failed"] == 0 else 2

    if args.cmd == "search":
        res = run_search(
            config,
            query=args.query,
            title=args.title,
            projects=args.project,
            sources=args.source,
            statuses=args.status,
            since=args.since,
            before=args.before,
            partial_only=args.partial_only,
            needs_export_only=args.needs_export,
            semantic=args.semantic,
            limit=args.limit,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_search(res)
        return 0

    if args.cmd == "open":
        res = open_record(
            config,
            identifier=args.identifier,
            show_turns=args.turns,
            full_transcript=args.full,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_open(res)
        return 0 if res["found"] else 1

    if args.cmd == "report":
        res = generate_report(config)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "export-graph":
        res = export_graph_html(
            config,
            output_path=Path(args.output).resolve() if args.output else None,
            projects=args.project,
            sources=args.source,
            include_pilot=args.include_pilot,
            default_skin=args.default_skin,
            default_layout=args.default_layout,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"Exported self-contained Memory Graph Explorer -> {res['output']} ({res['bytes']:,} bytes)")
            print(f"  Nodes: {res['counts']['nodes']} {res['counts']['nodes_by_kind']}")
            print(f"  Edges: {res['counts']['edges']} {res['counts']['edges_by_layer']}")
            print(f"  Skin: {res['default_skin']} | Layout: {res['default_layout']} | MemPalace: {res['mempalace_available']}")
        return 0

    if args.cmd == "serve-graph":
        return serve_graph(
            config,
            host=args.host,
            port=args.port,
            include_pilot=args.include_pilot,
            default_skin=args.default_skin,
            default_layout=args.default_layout,
            open_browser=args.open,
            allow_sync=args.allow_sync,
        )

    if args.cmd == "sync":
        res = run_sync(
            config,
            projects=args.project,
            all_mapped=args.all_mapped,
            sources=args.source,
            scan_stores=args.scan_stores,
            limit=args.limit,
            per_project=args.per_project,
            summarizer=args.summarizer,
            agy_model=args.agy_model,
            gemini_model=args.gemini_model,
            max_summarize=args.max_summarize,
            retry_failed=args.retry_failed,
            publish=True,
            sync_kg=True,
            export_offline=args.export_graph,
            include_pilot=args.include_pilot,
            palace_dir=Path(args.palace_dir).resolve() if args.palace_dir else None,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_sync(res)
        return 0 if (res.get("publish") or {}).get("failed", 0) == 0 else 2

    if args.cmd == "sync-kg":
        res = sync_knowledge_graph(
            config,
            projects=args.project,
            dry_run=args.dry_run,
            palace_dir=Path(args.palace_dir).resolve() if args.palace_dir else None,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            _print_sync_kg(res)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
