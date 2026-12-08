"""Read-only graph data model, hybrid search, and path-safe transcript reader."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from . import DEFAULT_MCP_URL, PILOT_WING
from .mempalace_client import MemPalaceClient, MemPalaceError
from .pipeline import ArchiveConfig, _parse_turn_spec
from .projects import ProjectResolver
from .redact import redact_searchable_output
from .utils import connect_sqlite_ro, normalize_timestamp, normalize_wing_name, utc_now_iso

WING_PALETTE = [
    {"hue": "#38bdf8", "gold": "#f5d08a", "neon": "#00f5ff"},
    {"hue": "#a855f7", "gold": "#e8c27a", "neon": "#ff2bd6"},
    {"hue": "#34d399", "gold": "#d8b46c", "neon": "#39ff14"},
    {"hue": "#f59e0b", "gold": "#f0d8a8", "neon": "#ffb800"},
    {"hue": "#fb7185", "gold": "#eab88f", "neon": "#ff3864"},
    {"hue": "#2dd4bf", "gold": "#d6cfa2", "neon": "#00ffa3"},
    {"hue": "#818cf8", "gold": "#dfd0a0", "neon": "#7c4dff"},
    {"hue": "#f472b6", "gold": "#e6bc93", "neon": "#ff5ef2"},
]

SESSION_KEY_SAFE_RE = re.compile(r"^[A-Za-z0-9._-]{4,140}$")


def _short_label(text: str, max_len: int = 56) -> str:
    clean = " ".join((text or "").split()).strip()
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip() + "…"


def _date_day(iso: str | None) -> str | None:
    if not iso:
        return None
    norm = normalize_timestamp(iso)
    if norm:
        return norm[:10]
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", str(iso).strip())
    return m.group(1) if m else None


def _load_archive_sessions_ro(
    db_path: Path,
    *,
    projects_filter: set[str] | None = None,
    sources_filter: set[str] | None = None,
) -> list[dict[str, Any]]:
    if not db_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with connect_sqlite_ro(db_path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "sessions" not in tables:
            return []
        for row in conn.execute(
            """
            SELECT * FROM sessions
            WHERE is_subagent = 0
            ORDER BY COALESCE(last_activity_at, started_at, fs_mtime_hint, '') DESC, session_key ASC
            """
        ):
            d = dict(row)
            wing = normalize_wing_name(d.get("wing") or d.get("project_id") or "") or "unmapped"
            if projects_filter and wing not in projects_filter and (d.get("project_id") or "") not in projects_filter:
                continue
            if sources_filter and d.get("source") not in sources_filter:
                continue
            d["_wing"] = wing
            d["_is_pilot"] = False
            rows.append(d)
    return rows


def _load_pilot_sessions_ro(
    archive_root: Path,
    *,
    projects_filter: set[str] | None = None,
    sources_filter: set[str] | None = None,
) -> list[dict[str, Any]]:
    pilot_db = archive_root / "pilot.sqlite"
    if not pilot_db.is_file():
        return []
    if projects_filter and PILOT_WING not in projects_filter and "archive-pilot" not in projects_filter:
        return []

    rows: list[dict[str, Any]] = []
    with connect_sqlite_ro(pilot_db) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "sessions" not in tables:
            return []
        for row in conn.execute("SELECT * FROM sessions ORDER BY started_at DESC, session_key ASC"):
            d = dict(row)
            if sources_filter and d.get("source") not in sources_filter:
                continue
            t_ref = str(d.get("transcript") or "")
            s_dir = Path(t_ref).parent if t_ref else None
            summary_json_ref = str(s_dir / "summary.json") if s_dir and (s_dir / "summary.json").is_file() else ""
            summary_md_ref = str(s_dir / "summary.md") if s_dir and (s_dir / "summary.md").is_file() else ""
            origin_raw = str(d.get("title_source") or "")
            origin = "original" if origin_raw in ("original", "أصلي") else ("generated" if origin_raw in ("generated", "مولّد") else "fallback")
            rows.append(
                {
                    "session_key": d["session_key"],
                    "source": d["source"],
                    "source_session_id": d["session_key"].split("_", 1)[-1],
                    "project_id": PILOT_WING,
                    "wing": PILOT_WING,
                    "project_status": "mapped",
                    "raw_project": d.get("project") or "",
                    "title": d.get("title") or d["session_key"],
                    "title_source": origin,
                    "started_at": normalize_timestamp(d.get("started_at")),
                    "last_activity_at": normalize_timestamp(d.get("last_activity")),
                    "fs_mtime_hint": None,
                    "transcript_ref": t_ref,
                    "summary_json_ref": summary_json_ref,
                    "summary_md_ref": summary_md_ref,
                    "extraction_mode": "pilot",
                    "is_partial": 0,
                    "partial_reason": "",
                    "turn_count": 0,
                    "user_turns": 0,
                    "assistant_turns": 0,
                    "status": "indexed",
                    "drawer_id": d.get("drawer_id") or "",
                    "summary_text": d.get("summary") or "",
                    "_wing": PILOT_WING,
                    "_is_pilot": True,
                }
            )
    return rows


def _load_kg_ro(kg_db_path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Read entities and temporal triples from palace/knowledge_graph.sqlite3 strictly read-only."""
    if not kg_db_path.is_file():
        return [], []
    entities: list[dict[str, Any]] = []
    triples: list[dict[str, Any]] = []
    try:
        with connect_sqlite_ro(kg_db_path) as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "entities" in tables:
                for row in conn.execute("SELECT id, name, type, properties, created_at FROM entities ORDER BY id"):
                    d = dict(row)
                    try:
                        props = json.loads(d.get("properties") or "{}")
                    except json.JSONDecodeError:
                        props = {}
                    entities.append(
                        {
                            "id": str(d["id"]),
                            "name": str(d["name"] or d["id"]),
                            "type": str(d.get("type") or "unknown"),
                            "properties": props if isinstance(props, dict) else {},
                            "created_at": normalize_timestamp(d.get("created_at")),
                        }
                    )
            if "triples" in tables:
                for row in conn.execute(
                    """
                    SELECT id, subject, predicate, object, valid_from, valid_to, confidence,
                           source_closet, source_file, source_drawer_id, adapter_name, extracted_at
                    FROM triples
                    ORDER BY COALESCE(valid_from, extracted_at, ''), id
                    """
                ):
                    d = dict(row)
                    v_from = _date_day(d.get("valid_from")) or _date_day(d.get("extracted_at"))
                    v_to = _date_day(d.get("valid_to"))
                    triples.append(
                        {
                            "id": str(d["id"]),
                            "subject": str(d["subject"]),
                            "predicate": str(d["predicate"]),
                            "object": str(d["object"]),
                            "valid_from": v_from,
                            "valid_to": v_to,
                            "active": not bool(v_to),
                            "confidence": float(d.get("confidence") if d.get("confidence") is not None else 1.0),
                            "source_closet": d.get("source_closet") or "",
                            "source_file": d.get("source_file") or "",
                            "source_drawer_id": d.get("source_drawer_id") or "",
                            "extracted_at": normalize_timestamp(d.get("extracted_at")),
                        }
                    )
    except (sqlite3.Error, OSError):
        return [], []
    return entities, triples


def _fetch_mempalace_enrichment(
    mcp_url: str,
    *,
    timeout: int = 8,
) -> dict[str, Any]:
    """Query live MemPalace for decisions, handoffs, tunnels, and graph stats with graceful fallback."""
    out: dict[str, Any] = {
        "available": False,
        "error": "",
        "decisions": [],
        "handoffs": [],
        "tunnels": [],
        "explicit_tunnels": [],
        "graph_stats": {},
    }
    mp = MemPalaceClient(url=mcp_url, timeout=timeout)
    try:
        mp.status()
        out["available"] = True
    except MemPalaceError as exc:
        out["error"] = str(exc)
        return out

    def _fetch_room_drawers(room: str) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        offset = 0
        while True:
            page = mp.list_drawers(room=room, limit=100, offset=offset)
            drawers = page.get("drawers") or []
            for d in drawers:
                did = str(d.get("drawer_id") or "")
                content = d.get("content_preview") or ""
                if did:
                    try:
                        full = mp.get_drawer(did)
                        if full.get("content"):
                            content = str(full["content"])
                    except MemPalaceError:
                        pass
                meta = d.get("metadata") or {}
                collected.append(
                    {
                        "drawer_id": did,
                        "wing": normalize_wing_name(str(d.get("wing") or meta.get("wing") or "memory")) or "memory",
                        "room": room,
                        "content": redact_searchable_output(content),
                        "filed_at": normalize_timestamp(meta.get("filed_at") or meta.get("last_modified")),
                        "source_file": str(meta.get("source_file") or ""),
                        "added_by": str(meta.get("added_by") or ""),
                    }
                )
            total = int(page.get("total") or 0)
            offset += len(drawers)
            if not drawers or offset >= total:
                break
        return collected

    try:
        out["decisions"] = _fetch_room_drawers("decisions")
    except MemPalaceError:
        pass
    try:
        out["handoffs"] = _fetch_room_drawers("handoff")
    except MemPalaceError:
        pass
    try:
        out["tunnels"] = mp.find_tunnels()
    except MemPalaceError:
        pass
    try:
        out["explicit_tunnels"] = mp.list_tunnels()
    except MemPalaceError:
        pass
    try:
        out["graph_stats"] = mp.graph_stats()
    except MemPalaceError:
        pass

    return out


def _read_summary_json(path_str: str | None) -> dict[str, Any] | None:
    if not path_str:
        return None
    p = Path(path_str)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _infer_entity_wing(
    entity: dict[str, Any],
    triples: list[dict[str, Any]],
    wing_ids: set[str],
    resolver: ProjectResolver,
) -> str:
    eid_norm = normalize_wing_name(entity["id"])
    name_norm = normalize_wing_name(entity["name"])
    for cand in (eid_norm, name_norm):
        if cand in wing_ids:
            return cand
    for tr in triples:
        if tr["subject"] == entity["id"] or tr["object"] == entity["id"]:
            sf = tr.get("source_file") or ""
            if sf:
                m = resolver.resolve_path(sf)
                if m.wing and m.wing in wing_ids:
                    return m.wing
    if "memory" in wing_ids:
        return "memory"
    return sorted(wing_ids)[0] if wing_ids else "memory"


def build_graph_payload(
    config: ArchiveConfig,
    *,
    projects: list[str] | None = None,
    sources: list[str] | None = None,
    include_pilot: bool = False,
    palace_dir: Path | None = None,
    query_mempalace: bool = True,
) -> dict[str, Any]:
    """Build the complete truthful graph payload (nodes, 4 edge layers, metadata, date range).

    Strictly read-only across all SQLite databases; never embeds raw transcript turns.
    """
    resolver = ProjectResolver(config.projects_map_path)
    proj_filter = {resolver.resolve_filter(p) for p in projects} if projects else None
    if proj_filter and include_pilot and any(p in ("archive_pilot", "archive-pilot", "pilot") for p in projects or []):
        proj_filter.add(PILOT_WING)
    src_filter = set(sources) if sources else None

    ws_root = config.archive_root.parent
    p_dir = palace_dir or (ws_root / "palace")
    kg_db = p_dir / "knowledge_graph.sqlite3"
    python_exe = ws_root / ".venv" / "Scripts" / "python.exe"
    cli_script = config.archive_root / "session_archive.py"
    open_prefix = f"{python_exe} {cli_script} open"

    session_rows = _load_archive_sessions_ro(
        config.db_path, projects_filter=proj_filter, sources_filter=src_filter
    )
    if include_pilot:
        session_rows.extend(
            _load_pilot_sessions_ro(
                config.archive_root, projects_filter=proj_filter, sources_filter=src_filter
            )
        )

    kg_entities, kg_triples = _load_kg_ro(kg_db)
    mp_data = (
        _fetch_mempalace_enrichment(config.mcp_url)
        if query_mempalace
        else {
            "available": False,
            "error": "disabled",
            "decisions": [],
            "handoffs": [],
            "tunnels": [],
            "explicit_tunnels": [],
            "graph_stats": {},
        }
    )

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    node_ids: set[str] = set()
    edge_keys: set[tuple[str, str, str, str]] = set()

    def add_node(node: dict[str, Any]) -> None:
        if node["id"] not in node_ids:
            node_ids.add(node["id"])
            nodes.append(node)

    def add_edge(edge: dict[str, Any]) -> None:
        ek = (edge["source"], edge["target"], edge["layer"], edge.get("relation") or "")
        if edge["source"] in node_ids and edge["target"] in node_ids and ek not in edge_keys:
            edge_keys.add(ek)
            edges.append(edge)

    # Collect all canonical wings present
    wing_names: set[str] = {r["_wing"] for r in session_rows}
    for d in mp_data["decisions"]:
        if not proj_filter or d["wing"] in proj_filter:
            wing_names.add(d["wing"])
    for h in mp_data["handoffs"]:
        if not proj_filter or h["wing"] in proj_filter:
            wing_names.add(h["wing"])
    if not wing_names and kg_entities:
        wing_names.add("memory")

    sorted_wings = sorted(wing_names)
    wing_index = {w: idx for idx, w in enumerate(sorted_wings)}

    # Pre-tally wing statistics
    wing_stats: dict[str, dict[str, Any]] = {
        w: {
            "sessions": 0,
            "indexed": 0,
            "partial": 0,
            "needs_export": 0,
            "decisions": 0,
            "handoffs": 0,
            "earliest": None,
            "latest": None,
            "sources": set(),
        }
        for w in sorted_wings
    }

    # 1. Create Wing nodes first (updated with stats after sessions/decisions/handoffs are added)
    wing_node_map: dict[str, dict[str, Any]] = {}
    for w in sorted_wings:
        pal = WING_PALETTE[wing_index[w] % len(WING_PALETTE)]
        wnode = {
            "id": f"wing:{w}",
            "kind": "wing",
            "label": w,
            "title": w,
            "wing": w,
            "wing_idx": wing_index[w],
            "color": pal["hue"],
            "gold": pal["gold"],
            "neon": pal["neon"],
            "status": "mapped" if w != "unmapped" else "unmapped",
            "date": None,
            "started_at": None,
            "last_activity_at": None,
            "summary": "",
            "stats": {},
        }
        wing_node_map[w] = wnode
        add_node(wnode)

    # 2. Session nodes + Summary Decisions
    sessions_by_source_sid: dict[str, list[dict[str, Any]]] = {}
    session_search_blobs: list[tuple[str, str, str]] = []  # (node_id, wing, lower_text)

    for r in session_rows:
        w = r["_wing"]
        skey = r["session_key"]
        s_node_id = f"session:{skey}"
        sobj = _read_summary_json(r.get("summary_json_ref"))

        summary_text = redact_searchable_output(
            (sobj.get("summary") if sobj else "") or r.get("summary_text") or ""
        )
        outcomes = [redact_searchable_output(str(x)) for x in ((sobj or {}).get("outcomes") or [])]
        open_items = [redact_searchable_output(str(x)) for x in ((sobj or {}).get("open_items") or [])]
        source_turns = [str(x) for x in ((sobj or {}).get("source_turns") or [])]
        raw_decisions = (sobj or {}).get("decisions") or []
        clean_decisions: list[dict[str, Any]] = []
        for dec in raw_decisions:
            if not isinstance(dec, dict) or not str(dec.get("decision") or "").strip():
                continue
            clean_decisions.append(
                {
                    "decision": redact_searchable_output(str(dec["decision"]).strip()),
                    "reason": redact_searchable_output(str(dec["reason"]).strip())
                    if dec.get("reason")
                    else None,
                    "source_turns": [str(t) for t in (dec.get("source_turns") or [])],
                }
            )

        started_at = r.get("started_at")
        last_activity_at = r.get("last_activity_at")
        primary_date = _date_day(started_at) or _date_day(last_activity_at) or _date_day(r.get("fs_mtime_hint"))
        title = redact_searchable_output(r.get("title") or skey)

        # Normalize UI status bucket
        raw_status = str(r.get("status") or "discovered")
        ui_status = "awaiting_summary" if raw_status in ("normalized", "discovered", "summary_ready", "publish_pending") else raw_status

        snode = {
            "id": s_node_id,
            "kind": "session",
            "session_key": skey,
            "source_session_id": r.get("source_session_id") or "",
            "label": _short_label(title, 44),
            "title": title,
            "title_source": r.get("title_source") or "fallback",
            "source": r.get("source") or "unknown",
            "wing": w,
            "wing_idx": wing_index[w],
            "project_id": r.get("project_id") or w,
            "started_at": started_at,
            "last_activity_at": last_activity_at,
            "date": primary_date,
            "status": raw_status,
            "ui_status": ui_status,
            "is_partial": bool(r.get("is_partial")),
            "partial_reason": r.get("partial_reason") or "",
            "extraction_mode": r.get("extraction_mode") or "",
            "turn_count": int(r.get("turn_count") or 0),
            "user_turns": int(r.get("user_turns") or 0),
            "assistant_turns": int(r.get("assistant_turns") or 0),
            "drawer_id": r.get("drawer_id") or "",
            "summary": summary_text,
            "outcomes": outcomes,
            "decisions": clean_decisions,
            "open_items": open_items,
            "source_turns": source_turns,
            "summary_md_ref": r.get("summary_md_ref") or "",
            "summary_json_ref": r.get("summary_json_ref") or "",
            "transcript_ref": r.get("transcript_ref") or "",
            "has_transcript": bool(r.get("transcript_ref") and Path(r["transcript_ref"]).is_file()),
            "open_cmd": f"{open_prefix} {skey}",
            "is_pilot": bool(r.get("_is_pilot")),
        }
        add_node(snode)
        add_edge(
            {
                "id": f"e:struct:{w}:{skey}",
                "source": f"wing:{w}",
                "target": s_node_id,
                "layer": "structure",
                "relation": "contains_session",
                "label": r.get("source") or "",
            }
        )

        # Track stats & cross-surface links
        ws = wing_stats[w]
        ws["sessions"] += 1
        ws["sources"].add(r.get("source") or "unknown")
        if raw_status == "indexed":
            ws["indexed"] += 1
        if r.get("is_partial"):
            ws["partial"] += 1
        if raw_status == "needs_export":
            ws["needs_export"] += 1
        if primary_date:
            if not ws["earliest"] or primary_date < ws["earliest"]:
                ws["earliest"] = primary_date
            if not ws["latest"] or primary_date > ws["latest"]:
                ws["latest"] = primary_date

        ssid = r.get("source_session_id") or ""
        if ssid:
            sessions_by_source_sid.setdefault(ssid, []).append(snode)
        session_search_blobs.append((s_node_id, w, f"{title} {summary_text} {' '.join(outcomes)}".lower()))

        # Extract Decision nodes from summary.json
        for d_idx, dec in enumerate(clean_decisions, start=1):
            dec_id = f"decision:s:{skey}:{d_idx}"
            dnode = {
                "id": dec_id,
                "kind": "decision",
                "origin": "summary",
                "label": _short_label(dec["decision"], 40),
                "title": dec["decision"],
                "decision": dec["decision"],
                "reason": dec["reason"],
                "source_turns": dec["source_turns"],
                "session_key": skey,
                "session_title": title,
                "source": r.get("source") or "unknown",
                "wing": w,
                "wing_idx": wing_index[w],
                "date": primary_date,
                "started_at": started_at,
                "last_activity_at": last_activity_at,
                "status": raw_status,
                "ui_status": ui_status,
                "is_partial": bool(r.get("is_partial")),
                "summary": dec["decision"] + (f"\n\nالسبب: {dec['reason']}" if dec["reason"] else ""),
                "summary_md_ref": r.get("summary_md_ref") or "",
                "transcript_ref": r.get("transcript_ref") or "",
                "open_cmd": f"{open_prefix} {skey}" + (f" --turns {','.join(dec['source_turns'])}" if dec["source_turns"] else ""),
                "is_pilot": bool(r.get("_is_pilot")),
            }
            add_node(dnode)
            add_edge(
                {
                    "id": f"e:dec:{skey}:{d_idx}",
                    "source": s_node_id,
                    "target": dec_id,
                    "layer": "decisions",
                    "relation": "decided",
                    "label": f"turns {','.join(dec['source_turns'])}" if dec["source_turns"] else "decision",
                    "reason": dec["reason"],
                    "source_turns": dec["source_turns"],
                }
            )
            ws["decisions"] += 1

    # 3. MemPalace Durable Decisions & Handoffs
    for d in mp_data["decisions"]:
        w = d["wing"]
        if proj_filter and w not in proj_filter:
            continue
        if w not in wing_node_map:
            continue
        did = d["drawer_id"]
        node_id = f"decision:mp:{did}"
        first_line = (d["content"].splitlines()[0] if d["content"] else did).strip()
        d_day = _date_day(d.get("filed_at"))
        add_node(
            {
                "id": node_id,
                "kind": "decision",
                "origin": "mempalace",
                "label": _short_label(first_line, 42),
                "title": _short_label(first_line, 120),
                "decision": d["content"],
                "reason": None,
                "wing": w,
                "wing_idx": wing_index[w],
                "source": d.get("added_by") or "mempalace",
                "drawer_id": did,
                "date": d_day,
                "started_at": d.get("filed_at"),
                "last_activity_at": d.get("filed_at"),
                "status": "indexed",
                "ui_status": "indexed",
                "is_partial": False,
                "summary": d["content"],
                "source_file": d.get("source_file") or "",
            }
        )
        add_edge(
            {
                "id": f"e:struct:dec:{w}:{did}",
                "source": f"wing:{w}",
                "target": node_id,
                "layer": "structure",
                "relation": "wing_decision",
                "label": "decisions",
            }
        )
        wing_stats[w]["decisions"] += 1
        if d_day:
            if not wing_stats[w]["earliest"] or d_day < wing_stats[w]["earliest"]:
                wing_stats[w]["earliest"] = d_day
            if not wing_stats[w]["latest"] or d_day > wing_stats[w]["latest"]:
                wing_stats[w]["latest"] = d_day

    for h in mp_data["handoffs"]:
        w = h["wing"]
        if proj_filter and w not in proj_filter:
            continue
        if w not in wing_node_map:
            continue
        did = h["drawer_id"]
        node_id = f"handoff:mp:{did}"
        first_line = (h["content"].splitlines()[0] if h["content"] else did).strip()
        h_day = _date_day(h.get("filed_at"))
        add_node(
            {
                "id": node_id,
                "kind": "handoff",
                "origin": "mempalace",
                "label": _short_label(first_line, 42),
                "title": _short_label(first_line, 120),
                "wing": w,
                "wing_idx": wing_index[w],
                "source": h.get("added_by") or "mempalace",
                "drawer_id": did,
                "date": h_day,
                "started_at": h.get("filed_at"),
                "last_activity_at": h.get("filed_at"),
                "status": "indexed",
                "ui_status": "indexed",
                "is_partial": False,
                "summary": h["content"],
                "source_file": h.get("source_file") or "",
            }
        )
        add_edge(
            {
                "id": f"e:struct:ho:{w}:{did}",
                "source": f"wing:{w}",
                "target": node_id,
                "layer": "structure",
                "relation": "wing_handoff",
                "label": "handoff",
            }
        )
        wing_stats[w]["handoffs"] += 1
        if h_day:
            if not wing_stats[w]["earliest"] or h_day < wing_stats[w]["earliest"]:
                wing_stats[w]["earliest"] = h_day
            if not wing_stats[w]["latest"] or h_day > wing_stats[w]["latest"]:
                wing_stats[w]["latest"] = h_day

    # 4. Temporal Knowledge Graph Entities & Triples
    entity_wings: dict[str, str] = {}
    for ent in kg_entities:
        ew = _infer_entity_wing(ent, kg_triples, set(wing_node_map.keys()), resolver)
        if proj_filter and ew not in proj_filter:
            continue
        entity_wings[ent["id"]] = ew
        e_day = _date_day(ent.get("created_at"))
        ent_triples = [
            tr for tr in kg_triples if tr["subject"] == ent["id"] or tr["object"] == ent["id"]
        ]
        add_node(
            {
                "id": f"entity:{ent['id']}",
                "kind": "entity",
                "entity_id": ent["id"],
                "entity_type": ent["type"],
                "label": _short_label(ent["name"], 40),
                "title": ent["name"],
                "wing": ew,
                "wing_idx": wing_index.get(ew, 0),
                "source": "knowledge_graph",
                "date": e_day,
                "started_at": ent.get("created_at"),
                "last_activity_at": ent.get("created_at"),
                "status": "indexed",
                "ui_status": "indexed",
                "is_partial": False,
                "properties": ent["properties"],
                "triples": ent_triples,
                "summary": f"KG Entity ({ent['type']}): {ent['name']} — {len(ent_triples)} temporal triple(s).",
            }
        )
        if f"wing:{ew}" in node_ids:
            add_edge(
                {
                    "id": f"e:struct:ent:{ew}:{ent['id']}",
                    "source": f"wing:{ew}",
                    "target": f"entity:{ent['id']}",
                    "layer": "structure",
                    "relation": "wing_entity",
                    "label": "kg",
                }
            )

    for tr in kg_triples:
        s_id = f"entity:{tr['subject']}"
        o_id = f"entity:{tr['object']}"
        if s_id in node_ids and o_id in node_ids:
            add_edge(
                {
                    "id": f"e:kg:{tr['id']}",
                    "source": s_id,
                    "target": o_id,
                    "layer": "kg",
                    "relation": tr["predicate"],
                    "predicate": tr["predicate"],
                    "label": tr["predicate"],
                    "valid_from": tr["valid_from"],
                    "valid_to": tr["valid_to"],
                    "active": tr["active"],
                    "confidence": tr["confidence"],
                    "source_file": tr["source_file"],
                    "source_drawer_id": tr["source_drawer_id"],
                }
            )

    # 5. Tunnels / Cross-Wing & Cross-Surface Bridges
    # 5a) Explicit MemPalace tunnels
    for idx, tun in enumerate(mp_data["explicit_tunnels"]):
        wa = normalize_wing_name(str(tun.get("wing_a") or tun.get("source_wing") or ""))
        wb = normalize_wing_name(str(tun.get("wing_b") or tun.get("target_wing") or ""))
        if wa and wb and wa != wb:
            add_edge(
                {
                    "id": f"e:tun:explicit:{idx}:{wa}:{wb}",
                    "source": f"wing:{wa}",
                    "target": f"wing:{wb}",
                    "layer": "tunnels",
                    "relation": "explicit_tunnel",
                    "label": str(tun.get("room") or tun.get("label") or "tunnel"),
                }
            )

    # 5b) Passive MemPalace room tunnels (connect wings sharing a tunnel room, anchored through hub wing to avoid O(N^2) clutter)
    for tun in mp_data["tunnels"]:
        room_name = str(tun.get("room") or "shared")
        twings = [normalize_wing_name(str(w)) for w in (tun.get("wings") or [])]
        present = [w for w in twings if f"wing:{w}" in node_ids]
        if len(present) >= 2:
            hub = "memory" if "memory" in present else present[0]
            for other in present:
                if other == hub:
                    continue
                add_edge(
                    {
                        "id": f"e:tun:room:{room_name}:{hub}:{other}",
                        "source": f"wing:{hub}",
                        "target": f"wing:{other}",
                        "layer": "tunnels",
                        "relation": f"room_tunnel:{room_name}",
                        "label": f"tunnel:{room_name}",
                    }
                )

    # 5c) Cross-surface identical source_session_id links (e.g., antigravity FTS + antigravity-ide full)
    for ssid, group in sessions_by_source_sid.items():
        if len(group) >= 2:
            base = group[0]
            for other in group[1:]:
                add_edge(
                    {
                        "id": f"e:tun:surface:{ssid}:{base['source']}:{other['source']}",
                        "source": base["id"],
                        "target": other["id"],
                        "layer": "tunnels",
                        "relation": "cross_surface_session",
                        "label": "same session ID",
                    }
                )

    # 5d) Shared-entity bridges: link KG entities to sessions mentioning them across wings
    for ent in kg_entities:
        ent_node_id = f"entity:{ent['id']}"
        if ent_node_id not in node_ids:
            continue
        needle = ent["name"].strip().lower()
        if len(needle) < 4:
            continue
        pat = re.compile(r"\b" + re.escape(needle) + r"\b", re.I)
        for s_node_id, _sw, blob in session_search_blobs:
            if pat.search(blob):
                add_edge(
                    {
                        "id": f"e:tun:entbridge:{ent['id']}:{s_node_id}",
                        "source": s_node_id,
                        "target": ent_node_id,
                        "layer": "tunnels",
                        "relation": "mentions_entity",
                        "label": ent["name"],
                    }
                )

    # Finalize wing node summaries & date bounds
    for w, wnode in wing_node_map.items():
        ws = wing_stats[w]
        wnode["started_at"] = ws["earliest"]
        wnode["last_activity_at"] = ws["latest"]
        wnode["date"] = ws["earliest"] or ws["latest"]
        wnode["stats"] = {
            "sessions": ws["sessions"],
            "indexed": ws["indexed"],
            "partial": ws["partial"],
            "needs_export": ws["needs_export"],
            "decisions": ws["decisions"],
            "handoffs": ws["handoffs"],
            "sources": sorted(ws["sources"]),
        }
        wnode["summary"] = (
            f"Wing `{w}` — {ws['sessions']} session(s) ({ws['indexed']} indexed, "
            f"{ws['partial']} partial, {ws['needs_export']} needs_export), "
            f"{ws['decisions']} decision(s), {ws['handoffs']} handoff(s)."
        )

    # Compute global date span for the Timeline Scrubber
    all_dates: list[str] = []
    for n in nodes:
        if n.get("date"):
            all_dates.append(n["date"])
    for e in edges:
        if e.get("valid_from"):
            all_dates.append(e["valid_from"])
        if e.get("valid_to"):
            all_dates.append(e["valid_to"])
    all_dates = sorted(set(all_dates))

    # Counts summary
    nodes_by_kind: dict[str, int] = {}
    for n in nodes:
        nodes_by_kind[n["kind"]] = nodes_by_kind.get(n["kind"], 0) + 1
    edges_by_layer: dict[str, int] = {}
    for e in edges:
        edges_by_layer[e["layer"]] = edges_by_layer.get(e["layer"], 0) + 1

    return {
        "schema_version": 1,
        "generated_at": utc_now_iso(),
        "include_pilot": include_pilot,
        "mempalace_available": mp_data["available"],
        "mempalace_error": mp_data["error"],
        "graph_stats": mp_data["graph_stats"],
        "date_range": {
            "min": all_dates[0] if all_dates else None,
            "max": all_dates[-1] if all_dates else None,
            "dates": all_dates,
        },
        "counts": {
            "nodes": len(nodes),
            "edges": len(edges),
            "nodes_by_kind": nodes_by_kind,
            "edges_by_layer": edges_by_layer,
        },
        "wings": [
            {
                "wing": w,
                "idx": wing_index[w],
                "color": wing_node_map[w]["color"],
                "gold": wing_node_map[w]["gold"],
                "neon": wing_node_map[w]["neon"],
                "stats": wing_node_map[w]["stats"],
            }
            for w in sorted_wings
        ],
        "sources": sorted({n["source"] for n in nodes if n["kind"] == "session" and n.get("source")}),
        "nodes": nodes,
        "edges": edges,
    }


def search_graph(
    config: ArchiveConfig,
    *,
    query: str,
    wing: str | None = None,
    mode: str = "hybrid",
    include_pilot: bool = False,
    limit: int = 15,
    palace_dir: Path | None = None,
) -> dict[str, Any]:
    """Run local SQLite, MemPalace semantic, or hybrid search and return matched graph node IDs + scores."""
    q = (query or "").strip()
    if not q:
        return {"query": "", "mode": mode, "mempalace_available": True, "matches": []}

    norm_wing = normalize_wing_name(wing) if wing else None
    payload = build_graph_payload(
        config,
        projects=[norm_wing] if norm_wing else None,
        include_pilot=include_pilot,
        palace_dir=palace_dir,
        query_mempalace=(mode in ("hybrid", "semantic")),
    )

    scores: dict[str, dict[str, Any]] = {}
    drawer_to_node: dict[str, str] = {}
    key_to_node: dict[str, str] = {}
    for n in payload["nodes"]:
        if n.get("drawer_id"):
            drawer_to_node[n["drawer_id"]] = n["id"]
        if n.get("session_key") and n["kind"] == "session":
            key_to_node[n["session_key"]] = n["id"]

    # Local lexical match across all graph nodes (Arabic + English case-insensitive)
    if mode in ("hybrid", "local"):
        q_low = q.lower()
        tokens = [tok for tok in re.split(r"\s+", q_low) if len(tok) >= 2]
        for n in payload["nodes"]:
            fields = [
                (str(n.get("title") or ""), 3.0),
                (str(n.get("label") or ""), 2.5),
                (str(n.get("summary") or ""), 1.8),
                (str(n.get("decision") or ""), 2.0),
                (str(n.get("reason") or ""), 1.2),
                (" ".join(n.get("outcomes") or []), 1.4),
                (" ".join(n.get("open_items") or []), 1.0),
                (str(n.get("session_key") or ""), 2.5),
                (str(n.get("wing") or ""), 1.0),
                (str(n.get("source") or ""), 0.8),
            ]
            score = 0.0
            for text, weight in fields:
                tl = text.lower()
                if not tl:
                    continue
                if q_low in tl:
                    score += weight * 1.5
                elif tokens:
                    hits = sum(1 for tok in tokens if tok in tl)
                    if hits:
                        score += weight * (hits / len(tokens))
            if score > 0.35:
                norm_s = round(min(0.99, 0.35 + score / 8.0), 4)
                exact_hit = q_low in str(n.get("title") or "").lower() or q_low in str(n.get("label") or "").lower()
                scores[n["id"]] = {
                    "node_id": n["id"],
                    "kind": n["kind"],
                    "title": n.get("title") or n.get("label") or n["id"],
                    "wing": n.get("wing") or "",
                    "score": norm_s,
                    "local_score": norm_s,
                    "semantic_score": None,
                    "exact": exact_hit,
                    "via": ["local"],
                }

    # Semantic + BM25 union match via live MemPalace MCP (with adaptive template-baseline pruning)
    mp_ok = False
    mp_err = ""
    if mode in ("hybrid", "semantic"):
        mp = MemPalaceClient(url=config.mcp_url, timeout=15)
        try:
            res = mp.search(
                query=q,
                wing=norm_wing,
                limit=max(limit, 14),
                candidate_strategy="union",
            )
            mp_ok = True
            raw_hits: list[tuple[str, float, dict[str, Any]]] = []
            for hit in res.get("results") or []:
                did = str(hit.get("drawer_id") or "")
                text = str(hit.get("text") or "")
                nid = drawer_to_node.get(did)
                if not nid:
                    m = re.search(r"session_key:\s*([A-Za-z0-9._-]+)", text)
                    if m:
                        nid = key_to_node.get(m.group(1))
                if not nid:
                    continue
                sim = float(hit.get("similarity") or 0.0)
                if sim > 0:
                    raw_hits.append((nid, sim, hit))

            top_sem = max((sim for _, sim, _ in raw_hits), default=0.0)
            has_local_hits = bool(scores)
            # EmbeddingGemma Arabic session cards share template headers (~0.57-0.59 baseline);
            # prune flat background noise so only genuine semantic matches surface.
            if mode == "hybrid":
                sem_cutoff = max(0.605, top_sem - 0.032) if has_local_hits else max(0.598, top_sem - 0.036)
                max_pure_sem = 4 if has_local_hits else 5
            else:
                sem_cutoff = max(0.575, top_sem - 0.055)
                max_pure_sem = limit

            pure_sem_added = 0
            for nid, sim, hit in sorted(raw_hits, key=lambda x: x[1], reverse=True):
                sim_round = round(sim, 4)
                if nid in scores:
                    prev_sem = scores[nid].get("semantic_score")
                    if prev_sem is None or sim_round > prev_sem:
                        scores[nid]["semantic_score"] = sim_round
                    scores[nid]["score"] = round(min(0.99, max(scores[nid]["score"], sim_round) + 0.08), 4)
                    if "semantic" not in scores[nid]["via"]:
                        scores[nid]["via"].append("semantic")
                else:
                    if sim < sem_cutoff or pure_sem_added >= max_pure_sem:
                        continue
                    node = next((x for x in payload["nodes"] if x["id"] == nid), None)
                    scores[nid] = {
                        "node_id": nid,
                        "kind": node["kind"] if node else "session",
                        "title": (node.get("title") or node.get("label")) if node else nid,
                        "wing": node.get("wing", "") if node else (hit.get("wing") or ""),
                        "score": sim_round,
                        "local_score": None,
                        "semantic_score": sim_round,
                        "exact": False,
                        "via": ["semantic"],
                    }
                    pure_sem_added += 1
        except MemPalaceError as exc:
            mp_err = str(exc)

    ranked = sorted(scores.values(), key=lambda x: x["score"], reverse=True)[:limit]
    return {
        "query": q,
        "wing": norm_wing,
        "mode": mode,
        "mempalace_available": mp_ok,
        "mempalace_error": mp_err,
        "count": len(ranked),
        "matches": ranked,
    }


def read_transcript_safe(
    config: ArchiveConfig,
    *,
    session_key: str,
    turns_spec: str | None = None,
    include_pilot: bool = True,
    max_turns: int = 200,
) -> tuple[int, dict[str, Any]]:
    """Strictly read-only on-demand transcript reader enforcing archive.sqlite lookup & root containment.

    Returns ``(http_status_code, json_payload)``.
    """
    key = (session_key or "").strip()
    if not key or ".." in key or "/" in key or "\\" in key or not SESSION_KEY_SAFE_RE.fullmatch(key):
        return 400, {"error": "Invalid session_key format"}

    transcript_ref = ""
    title = key
    source = ""
    wing = ""

    # Lookup strictly in archive.sqlite (read-only), then pilot.sqlite if allowed
    if config.db_path.is_file():
        with connect_sqlite_ro(config.db_path) as conn:
            row = conn.execute(
                "SELECT session_key, title, source, wing, transcript_ref FROM sessions WHERE session_key = ?",
                (key,),
            ).fetchone()
            if row:
                transcript_ref = str(row["transcript_ref"] or "")
                title = str(row["title"] or key)
                source = str(row["source"] or "")
                wing = str(row["wing"] or "")

    if not transcript_ref and include_pilot:
        pilot_db = config.archive_root / "pilot.sqlite"
        if pilot_db.is_file():
            with connect_sqlite_ro(pilot_db) as conn:
                row = conn.execute(
                    "SELECT session_key, title, source, transcript FROM sessions WHERE session_key = ?",
                    (key,),
                ).fetchone()
                if row:
                    transcript_ref = str(row["transcript"] or "")
                    title = str(row["title"] or key)
                    source = str(row["source"] or "")
                    wing = PILOT_WING

    if not transcript_ref:
        return 404, {"error": f"Unknown session_key or missing transcript reference: {key}"}

    resolved_root = config.archive_root.resolve()
    resolved_file = Path(transcript_ref).resolve()
    try:
        resolved_file.relative_to(resolved_root)
    except ValueError:
        return 403, {"error": "Transcript path is outside the archive root"}

    if not resolved_file.is_file():
        return 404, {"error": "Transcript file not found on disk"}

    try:
        all_turns = json.loads(resolved_file.read_text(encoding="utf-8-sig"))
        if not isinstance(all_turns, list):
            return 500, {"error": "Invalid transcript format"}
    except (OSError, json.JSONDecodeError) as exc:
        return 500, {"error": f"Failed to read transcript: {exc}"}

    total = len(all_turns)
    truncated = False
    if turns_spec:
        try:
            indices = _parse_turn_spec(turns_spec, total)
        except ValueError:
            return 400, {"error": f"Invalid turns range: {turns_spec}"}
        selected = [{"turn": n, **all_turns[n - 1]} for n in indices[:max_turns]]
        truncated = len(indices) > max_turns
    else:
        selected = [{"turn": i + 1, **t} for i, t in enumerate(all_turns[:max_turns])]
        truncated = total > max_turns

    return 200, {
        "session_key": key,
        "title": title,
        "source": source,
        "wing": wing,
        "total_turns": total,
        "returned_turns": len(selected),
        "truncated": truncated,
        "turns": selected,
    }
