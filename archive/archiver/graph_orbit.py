"""Memory Orbit: a self-contained, read-only orbital view of the memory graph.

Kept deliberately separate from ``graph_ui.py`` (the Explorer): its own template, state and
localStorage key, so changes here cannot collide with the Explorer's skins and layouts.

Projects orbit a small brain on tilted elliptical rings, each trailing its real sessions,
decisions and handoffs; concepts sit on the outer rings. Every dot drawn is a real node.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .graph_ui import _safe_embed_json

_ORBIT_KINDS = ("wing", "session", "decision", "handoff", "entity")
_DATA_MARKER = "__ORBIT_DATA__"
_BOOT_MARKER = "__ORBIT_BOOT__"

# Orbit's CSS and JavaScript live in static/orbit.css and static/orbit.js (edit them there, not here)
# so code tools such as GitNexus can index them. render_orbit_html inlines both into one page.
_STATIC_DIR = Path(__file__).resolve().parent / "static"
_CSS_MARKER = "/*__ORBIT_CSS__*/\n"
_JS_MARKER = "/*__ORBIT_JS__*/\n"


def _name_key(text: Any) -> str:
    """Compare names loosely: case, spaces, ``_`` and ``-`` are ignored ("Latest-Nzamy" == "latest_nzamy")."""
    s = str(text or "").casefold()
    s = re.sub("[\u064b-\u065f\u0670\u0640]", "", s)        # Arabic diacritics and tatweel
    s = re.sub("[\u0622\u0623\u0625\u0671]", "\u0627", s)  # alef forms -> bare alef
    s = s.replace("\u0629", "\u0647")                           # teh marbuta -> heh
    return re.sub(r"[\W_]+", "", s)


def build_orbit_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Trim a ``build_graph_payload`` result to the fields the Orbit view draws (no transcripts, no summaries).

    A knowledge-graph entity that has the same name as a project (for example the entity ``memory``
    next to the project ``memory``) would otherwise be drawn as a second, white copy of that project.
    It is folded into the project instead: its links move onto the project's node.
    """
    raw_nodes = payload.get("nodes") or []
    wing_by_key = {
        key: n["id"]
        for n in raw_nodes
        if n.get("kind") == "wing" and n.get("id") and (key := _name_key(n.get("wing") or n.get("label")))
    }
    folded: dict[str, str] = {}  # entity id -> project (wing) id it duplicates
    nodes: list[dict[str, Any]] = []
    kept: set[str] = set()
    for n in raw_nodes:
        kind = n.get("kind")
        if kind not in _ORBIT_KINDS or not n.get("id"):
            continue
        if kind == "entity":
            # title is the full name; label is cut to 40 characters, so a long name would never match
            same_name_wing = wing_by_key.get(_name_key(n.get("title") or n.get("label")))
            if same_name_wing:
                folded[n["id"]] = same_name_wing
                continue
        o: dict[str, Any] = {
            "id": n["id"],
            "kind": kind,
            "label": n.get("label") or n.get("title") or "",
            "wing": n.get("wing") or "",
        }
        if kind == "wing":
            stats = n.get("stats") or {}
            o["color"] = n.get("color") or ""
            o["stats"] = {"sessions": stats.get("sessions"), "decisions": stats.get("decisions")}
        elif kind == "session":
            o.update(
                title=n.get("title") or n.get("label") or "",
                source=n.get("source") or "",
                turns=int(n.get("turn_count") or 0),
                open=len(n.get("open_items") or []),
                last=n.get("last_activity_at") or n.get("date") or "",
            )
        else:
            o["date"] = n.get("date") or ""
            if kind == "handoff":
                o["title"] = n.get("title") or o["label"]
        nodes.append(o)
        kept.add(o["id"])
    edges: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for e in payload.get("edges") or []:
        s = folded.get(e.get("source"), e.get("source"))
        t = folded.get(e.get("target"), e.get("target"))
        r = e.get("relation") or ""
        if s == t or s not in kept or t not in kept or (s, t, r) in seen:
            continue  # a folded entity's link to its own project becomes a self-loop: drop it
        seen.add((s, t, r))
        edges.append({"s": s, "t": t, "r": r})
    return {"generated_at": payload.get("generated_at"), "nodes": nodes, "edges": edges}


def _orbit_page_template() -> str:
    """Return the Orbit page shell with static/orbit.css and static/orbit.js inlined.

    Read on every call, so edits to the static files show on the next page load. The assets are
    inlined before the boot and data placeholders are filled, so no user data can ever hit a marker.
    """
    css = (_STATIC_DIR / "orbit.css").read_text(encoding="utf-8")
    js = (_STATIC_DIR / "orbit.js").read_text(encoding="utf-8")
    for marker in (_CSS_MARKER, _JS_MARKER):
        if _ORBIT_TEMPLATE.count(marker) != 1:
            raise RuntimeError(f"Orbit template must contain {marker.strip()} exactly once")
        if marker in css or marker in js:
            raise RuntimeError(f"Orbit static assets must not contain {marker.strip()}")
    return _ORBIT_TEMPLATE.replace(_CSS_MARKER, css, 1).replace(_JS_MARKER, js, 1)


def render_orbit_html(payload: dict[str, Any], *, mode: str = "live", explorer_href: str = "/") -> str:
    """Render the Orbit page for a ``build_graph_payload`` result."""
    boot = {"mode": mode, "explorerHref": explorer_href or "/"}
    page = _orbit_page_template()
    for marker in (_DATA_MARKER, _BOOT_MARKER):
        if page.count(marker) != 1:
            raise RuntimeError(f"Orbit template must contain {marker} exactly once")
    return page.replace(_BOOT_MARKER, _safe_embed_json(boot)).replace(
        _DATA_MARKER, _safe_embed_json(build_orbit_payload(payload))
    )


_ORBIT_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Memory Orbit</title>
<style>
/*__ORBIT_CSS__*/
</style>
</head>
<body>
<canvas id="bg" aria-hidden="true"></canvas>
<canvas id="fg" role="img" aria-label="Orbital map of projects, sessions, decisions and concepts in shared agent memory"></canvas>

<section class="hero" id="hero">
  <div class="eyebrow"><i></i><span>Live vault · shared agent memory</span></div>
  <h1>One memory<br>for every<br>agent</h1>
  <p id="hero-sub"></p>
</section>

<nav class="hud" aria-label="View controls">
  <a id="b-explorer" href="/" title="Back to the Graph Explorer">← Explorer</a>
  <button id="b-brain" type="button" aria-pressed="true" title="Show or hide the brain at the centre (B)">Brain</button>
  <button id="b-hero" type="button" aria-pressed="true" title="Show or hide the headline (H)">Hero</button>
  <button id="b-labels" type="button" aria-pressed="false" title="Show names under badges (L)">Labels</button>
  <button id="b-accent" type="button" title="What the lime rings mark (A)">Accent: Recent</button>
  <button id="b-links" type="button" aria-pressed="false" title="Show every relationship as a faint hairline">Links</button>
  <button id="b-pause" type="button" aria-pressed="false" title="Pause or resume orbit motion (Space)">Pause</button>
  <button id="b-reset" type="button" title="Reset camera (Esc)">Reset</button>
</nav>

<div class="legend" aria-hidden="true">
  <span><i class="sw sw-p"></i>Project / concept</span>
  <span><i class="sw sw-s"></i>Session</span>
  <span><i class="sw sw-d"></i>Decision / handoff</span>
  <span><i class="sw sw-r"></i><span id="legend-accent">Recent activity</span></span>
</div>
<div class="hint">drag to spin · scroll to zoom · click to focus · double-click to open · B brain</div>
<div class="empty" id="empty" hidden>No projects in the archive yet. Run Sync from the Explorer, then reload this page.</div>
<div class="tip" id="tip" role="tooltip"><div class="k"></div><div class="t" dir="auto"></div><div class="m" dir="auto"></div></div>

<script id="orbit-boot" type="application/json">__ORBIT_BOOT__</script>
<script id="orbit-data" type="application/json">__ORBIT_DATA__</script>
<script>
/*__ORBIT_JS__*/
</script>
</body>
</html>
"""
