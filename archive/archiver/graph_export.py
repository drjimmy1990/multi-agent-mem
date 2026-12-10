"""Offline export: write the self-contained Graph Explorer and Docs HTML files.

Kept apart from graph_server so sync_ops can import it at module level without an
import cycle (graph_server imports sync_ops to serve /api/sync).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .graph import build_graph_payload
from .graph_docs import render_docs_html
from .graph_ui import VALID_LAYOUTS, VALID_SKINS, render_graph_html
from .pipeline import ArchiveConfig
from .utils import write_text_atomic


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
