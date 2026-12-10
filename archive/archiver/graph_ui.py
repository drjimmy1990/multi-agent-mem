"""100% self-contained, zero-CDN HTML/CSS/Canvas2D renderer for the Memory & Session Graph Explorer.

Supports 8 live-switchable visual aesthetics (skins) × 8 independent spatial layouts = 64 combinations,
5 edge layers (including client-side bilingual TF-IDF semantic similarity), command-palette search
with radial retrieval pulses, collapsible filters & dock, open-items backlog filter, localStorage &
URL hash persistence, cursor-anchored zoom, cluster dive, and an RTL-friendly slide-over inspector.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# The Explorer's CSS and JavaScript live in static/explorer.css and static/explorer.js (edit them there,
# not here) so code tools such as GitNexus can index them. render_graph_html inlines both into the page,
# so the served and exported HTML stays one self-contained file with no external requests.
_STATIC_DIR = Path(__file__).resolve().parent / "static"
_CSS_MARKER = "/*__EXPLORER_CSS__*/\n"
_JS_MARKER = "/*__EXPLORER_JS__*/\n"

VALID_SKINS =("nebula", "supermemory", "blueprint", "brain", "astrolabe", "cyber", "dendrites", "obsidian")
VALID_LAYOUTS = ("force3d", "orbital", "dendrites", "dandelion", "tree", "timeline", "radial", "kg")


def _safe_embed_json(obj: Any) -> str:
    """Serialize JSON safely for embedding inside an HTML <script> block.

    Escaping every ``<``, ``>`` and ``&`` (not just ``</``) also covers ``<!--`` + ``<script``, which
    would otherwise switch the HTML parser into its "double-escaped" state and swallow the rest of the
    page. The escapes decode to the same characters in both JSON and JavaScript.
    """
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _explorer_page_template() -> str:
    """Return the Explorer page shell with static/explorer.css and static/explorer.js inlined.

    Read on every call (about 370 KB), so edits to the static files show on the next page load.
    The assets are inlined before any placeholder is filled, so no user data can ever hit a marker.
    """
    css = (_STATIC_DIR / "explorer.css").read_text(encoding="utf-8")
    js = (_STATIC_DIR / "explorer.js").read_text(encoding="utf-8")
    for marker in (_CSS_MARKER, _JS_MARKER):
        if _HTML_TEMPLATE.count(marker) != 1:
            raise RuntimeError(f"Explorer template must contain {marker.strip()} exactly once")
        if marker in css or marker in js:
            raise RuntimeError(f"Explorer static assets must not contain {marker.strip()}")
    return _HTML_TEMPLATE.replace(_CSS_MARKER, css, 1).replace(_JS_MARKER, js, 1)


def render_graph_html(
    payload: dict[str, Any],
    *,
    mode: str = "offline",  # "offline" | "live"
    default_skin: str = "nebula",
    default_layout: str = "force3d",
    title: str = "Memory & Session Graph Explorer",
    showcase_available: bool = False,
    docs_href: str = "/docs",
    sync_enabled: bool = False,
    sync_token: str = "",
) -> str:
    del showcase_available  # Kept in signature for caller backwards compatibility
    norm_skin = "obsidian" if default_skin == "obsidian_classic" else default_skin
    skin = norm_skin if norm_skin in VALID_SKINS else "nebula"
    layout = default_layout if default_layout in VALID_LAYOUTS else "force3d"
    boot_cfg = {
        "mode": mode,
        "defaultSkin": skin,
        "defaultLayout": layout,
        "docsHref": docs_href,
        "syncEnabled": bool(sync_enabled and mode == "live"),
        "syncToken": sync_token if (sync_enabled and mode == "live") else "",
    }
    return _explorer_page_template().replace("__TITLE__", title).replace(
        "__BOOT_CONFIG__", _safe_embed_json(boot_cfg)
    ).replace("__GRAPH_DATA__", _safe_embed_json(payload))


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__</title>
<style>
/*__EXPLORER_CSS__*/
</style>
</head>
<body data-skin="nebula">
<canvas id="stage"></canvas>

<!-- Top Floating HUD (Single Clean Row + Optional Pin-able Pill Strip) -->
<div class="top-hud">
  <div class="hud-row hud-row-main">
    <div class="hud-bar top-bar glass">
      <div class="hud-left">
        <div class="brand">
          <span class="brand-dot"></span>
          <span class="brand-title">Memory Graph</span>
          <span id="mode-pill" class="mode-pill">OFFLINE</span>
          <button id="btn-sync" type="button" class="btn btn-sm btn-sync" style="display:none;" title="Sync pending drawers to MemPalace, update Temporal KG &amp; tunnels, and refresh live graph">⟳ Sync</button>
        </div>

        <!-- Compact Skin Dropdown -->
        <div id="skin-menu-wrap" class="hud-menu-wrap">
          <button id="btn-skin-menu" type="button" class="btn" title="Choose visual theme (Skin)">🎨 <span id="lbl-skin-cur">Nebula 3D</span> ▾</button>
          <div id="pop-skin" class="hud-pop" role="menu" aria-label="Choose Visual Skin"></div>
        </div>

        <!-- Compact Layout Dropdown -->
        <div id="layout-menu-wrap" class="hud-menu-wrap">
          <button id="btn-layout-menu" type="button" class="btn" title="Choose spatial geometry (Layout)">📐 <span id="lbl-layout-cur">3D Force</span> ▾</button>
          <div id="pop-layout" class="hud-pop" role="menu" aria-label="Choose Spatial Layout"></div>
        </div>

        <!-- Compact Project Dropdown -->
        <div id="proj-menu-wrap" class="hud-menu-wrap">
          <button id="btn-proj-menu" type="button" class="btn" title="Filter or solo projects">📁 <span id="lbl-proj-cur">All Projects</span> ▾</button>
          <div id="pop-proj" class="hud-pop" role="menu" aria-label="Filter Projects"></div>
        </div>

        <button id="btn-dock-toggle" type="button" class="btn btn-sm" title="Pin or hide quick 1-click Skin, Layout &amp; Project pill bar below header">⊞ Bar</button>
      </div>

      <div id="search-wrap" class="search-wrap">
        <input id="search-input" type="search" dir="auto" placeholder="ابحث بالعربية أو الإنجليزية... (/ or Ctrl+K)" autocomplete="off" />
        <select id="search-mode" class="search-mode" title="Search mode">
          <option value="hybrid">Hybrid</option>
          <option value="local">Local</option>
          <option value="semantic">Semantic</option>
        </select>
        <span id="search-count" class="search-count"></span>
      </div>

      <div class="hud-right">
        <button id="btn-entities" type="button" class="btn btn-sm" title="1-click hide or show KG Entity nodes (shortcut: E)">Entities: On</button>
        <button id="btn-tasks" type="button" class="btn btn-sm" title="1-click show or hide Open Task badges on sessions &amp; task dots in Second Brain (shortcut: O)">Open: On</button>
        <button id="btn-tags" type="button" class="btn btn-sm is-muted-toggle" style="display:none;" title="Optional auto-extracted Concept Tags &amp; halo stubs in Second Brain — Off = 100% real vault data only, On = dense Second Brain (shortcut: G)">Tags: Off</button>

        <!-- Unified Visibility & Layers Menu -->
        <div id="view-menu-wrap" class="hud-menu-wrap">
          <button id="btn-view-menu" type="button" class="btn" title="Labels (L), Hop focus, Retrieval Pulse &amp; Edge Layers">👁 View <span class="view-dot"></span> ▾</button>
          <div id="pop-view" class="hud-pop hud-pop-right" role="menu" aria-label="Visibility and layer controls">
            <div class="pop-sec-lbl">Labels &amp; Focus</div>
            <div class="view-quick-grid">
              <button id="btn-labels" type="button" class="btn btn-sm" style="justify-content:center" title="Cycle canvas text labels: Auto → Minimal → Off → All (shortcut: L)">Labels: Auto</button>
              <button id="btn-hop" type="button" class="btn btn-sm" style="justify-content:center" title="Isolate 1-hop or 2-hop neighborhood">Hop: Off</button>
            </div>
            <div style="padding:2px 2px 4px;display:flex;">
              <button id="btn-pulse" type="button" class="btn btn-sm" style="width:100%;justify-content:center" title="Fire retrieval pulse wave">⚡ Fire Retrieval Pulse</button>
            </div>
            <div class="pop-sec-lbl">Edge Layers</div>
            <div id="quick-layers" class="flt-list" style="padding:2px 6px 4px;"></div>
            <div style="border-top:1px solid var(--glass-border);padding-top:5px;margin-top:2px;display:flex;">
              <button id="btn-filters" type="button" class="btn btn-sm" style="width:100%;justify-content:center;" title="Open full filters drawer (Node Types, Clients, Statuses)">All Filters &amp; Types…</button>
            </div>
          </div>
        </div>

        <button id="btn-open-items" type="button" class="btn" title="Solo sessions with unfinished open tasks &amp; open readable task backlog list">📋 Backlog <span id="open-items-count" class="open-cnt-badge">0</span></button>
        <button id="btn-recent" type="button" class="btn" title="Latest sessions &amp; pinned Project Handoffs (shortcut: R)">🕒 Recent</button>
        <button id="btn-tune" type="button" class="btn" title="Studio Controls: speed, spread, arrangement &amp; physics (shortcut: T)">⚙ Studio <span class="tune-dot"></span></button>
        <a id="btn-orbit" class="btn btn-docs" href="/orbit" style="display:none" title="Open Memory Orbit: projects orbiting a shared brain">🪐 Orbit</a>
        <a id="btn-docs" class="btn btn-docs" href="/docs" title="Open bilingual (English + العربية) Visual Guide &amp; Reference">📖 Docs</a>
      </div>
    </div>
  </div>

  <div class="hud-row hud-row-dock">
    <div id="pill-dock" class="pill-dock glass dock-collapsed" style="width:100%">
      <div id="skin-pills" class="pill-group" role="tablist" aria-label="Visual Skins">
        <span class="pill-lbl">Skin</span>
        <button class="pill" data-skin="nebula">1. Neural Nebula 3D</button>
        <button class="pill" data-skin="supermemory">2. Supermemory Hex</button>
        <button class="pill" data-skin="blueprint">3. 3D Palace Blueprint</button>
        <button class="pill" data-skin="brain">4. Synaptic Brain</button>
        <button class="pill" data-skin="astrolabe">5. Luxury Astrolabe</button>
        <button class="pill" data-skin="cyber">6. Cyber Telemetry</button>
        <button class="pill" data-skin="dendrites">7. Neural Dendrites</button>
        <button class="pill" data-skin="obsidian">8. Obsidian Graph</button>
      </div>
      <div id="layout-pills" class="pill-group" role="tablist" aria-label="Graph Layouts">
        <span class="pill-lbl">Layout</span>
        <button class="pill" data-layout="force3d">3D Force</button>
        <button class="pill" data-layout="orbital">Solar Rings</button>
        <button class="pill" data-layout="dendrites">Dendrite Web</button>
        <button class="pill" data-layout="dandelion">Second Brain</button>
        <button class="pill" data-layout="tree">Palace Tree</button>
        <button class="pill" data-layout="timeline">Timeline</button>
        <button class="pill" data-layout="radial">Radial Ego</button>
        <button class="pill" data-layout="kg">KG Triples</button>
      </div>
      <div id="project-pills" class="pill-group" role="group" aria-label="Quick Project Filter" style="width:100%;padding-top:4px;border-top:1px solid var(--glass-border);">
        <span class="pill-lbl">Project</span>
      </div>
    </div>
  </div>
</div>

<!-- Left Collapsible Filters Panel -->
<aside id="filters-panel" class="filters-panel glass collapsed" aria-label="Graph filters">
  <div style="display:flex;align-items:center;justify-content:space-between;">
    <strong style="font-family:var(--font-display);font-size:13px;">Filters &amp; Layers</strong>
    <button id="btn-reset-filters" class="btn btn-sm">Reset All</button>
  </div>
  <div>
    <div class="flt-section-title"><span>Edge Layers</span></div>
    <div id="flt-layers" class="flt-list"></div>
  </div>
  <div>
    <div class="flt-section-title"><span>Node Types</span></div>
    <div id="flt-kinds" class="flt-list"></div>
  </div>
  <div>
    <div class="flt-section-title"><span>Project Wings</span></div>
    <div id="flt-wings" class="flt-list"></div>
  </div>
  <div>
    <div class="flt-section-title"><span>Client Sources</span></div>
    <div id="flt-sources" class="flt-list"></div>
  </div>
  <div>
    <div class="flt-section-title"><span>Archive Status</span></div>
    <div id="flt-statuses" class="flt-list"></div>
  </div>
</aside>

<!-- Left Collapsible Chronological Recent Sessions Panel -->
<aside id="recent-panel" class="recent-panel glass collapsed" aria-label="Recent sessions by date">
  <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;flex-wrap:wrap;">
    <div style="display:flex;align-items:center;gap:6px;">
      <strong id="recent-panel-title" style="font-family:var(--font-display);font-size:13px;">🕒 Latest Sessions</strong>
      <span id="recent-count" class="flt-cnt">0</span>
    </div>
    <div style="display:flex;align-items:center;gap:4px;">
      <button id="btn-jump-latest" class="btn btn-sm" title="Focus and inspect the #1 newest visible session">⚡ Latest</button>
      <button id="btn-recent-sort" class="btn btn-sm" title="Toggle Newest-first vs Oldest-first">Newest ↓</button>
      <button id="btn-recent-close" class="btn btn-sm" title="Close recent sessions panel">✕</button>
    </div>
  </div>
  <div id="recent-scope-note" style="font-family:var(--font-mono);font-size:10.5px;color:var(--text-muted);"></div>
  <div id="recent-list" class="rec-list"></div>
</aside>

<!-- Right Tucked-Away Studio Tuning Popover -->
<aside id="tune-panel" class="tune-panel glass collapsed" aria-label="Visual and arrangement studio controls">
  <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;">
    <div style="display:flex;align-items:center;gap:7px;">
      <strong style="font-family:var(--font-display);font-size:13.5px;">⚙ Studio Tuning</strong>
      <span id="tune-seed-badge" class="badge badge-accent">Seed #0</span>
    </div>
    <button id="btn-tune-close" class="btn btn-sm" title="Close studio popover (Esc / T)">✕</button>
  </div>

  <div style="display:flex;gap:6px;">
    <button id="btn-rearrange" class="btn" style="flex:1;justify-content:center;font-weight:600;border-color:var(--glass-border-hi);" title="Re-arrange cluster slots & orbital angles on the exact same theme & layout (shortcut: Shift+R)">🎲 Rearrange</button>
    <button id="btn-tune-reset" class="btn" title="Restore default speed, spread, order & seed">↺ Defaults</button>
  </div>

  <div class="tune-sec">
    <div class="tune-row">
      <div class="tune-row-head"><span>Arrangement Order</span></div>
      <select id="tune-order" class="tune-select" title="How nodes are ordered within the active layout">
        <option value="chrono">Chronological (Oldest → Newest)</option>
        <option value="latest">Latest Activity First (Newest → Oldest)</option>
        <option value="weight">Activity &amp; Open-Items Weight</option>
        <option value="source">Grouped by Client (Antigravity / Codex / Claude)</option>
        <option value="kind">Grouped by Memory Type</option>
        <option value="shuffle">Seeded Organic Shuffle</option>
      </select>
    </div>
    <div class="tune-row">
      <div class="tune-row-head"><span>Shape &amp; Ring Pattern</span></div>
      <select id="tune-geometry" class="tune-select" title="Geometric spacing style on the active layout">
        <option value="balanced">Evenly Balanced (Uniform 360° / Grid)</option>
        <option value="spiral">Golden Staggered Wave (Breathing Rings)</option>
        <option value="compact">Tight Project Islands (Compact Cores)</option>
      </select>
    </div>
  </div>

  <div class="tune-sec">
    <div class="tune-row">
      <div class="tune-row-head"><span>Motion Speed</span><span id="tune-speed-val" class="tune-val">1.00×</span></div>
      <input id="tune-speed" class="tune-slider" type="range" min="0" max="2.5" step="0.05" value="1" />
    </div>
    <div class="tune-row">
      <div class="tune-row-head"><span>Layout Spread / Spacing</span><span id="tune-spread-val" class="tune-val">1.00×</span></div>
      <input id="tune-spread" class="tune-slider" type="range" min="0.55" max="1.85" step="0.05" value="1" />
    </div>
    <div class="tune-row">
      <div class="tune-row-head"><span>Node Size</span><span id="tune-size-val" class="tune-val">1.00×</span></div>
      <input id="tune-size" class="tune-slider" type="range" min="0.6" max="1.75" step="0.05" value="1" />
    </div>
    <div id="tune-glow-row" class="tune-row">
      <div class="tune-row-head"><span>Glow Intensity</span><span id="tune-glow-val" class="tune-val">1.00×</span></div>
      <input id="tune-glow" class="tune-slider" type="range" min="0.2" max="1.85" step="0.05" value="1" />
    </div>
    <div class="tune-row">
      <div class="tune-row-head"><span>Link Opacity</span><span id="tune-edges-val" class="tune-val">1.00×</span></div>
      <input id="tune-edges" class="tune-slider" type="range" min="0.2" max="1.9" step="0.05" value="1" />
    </div>
  </div>

  <div id="tune-obsidian-sec" class="tune-sec" style="display:none;">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;">
      <strong id="tune-obs-sec-title" style="font-family:var(--font-display);font-size:12px;color:var(--accent-text);">🕸 Second-Brain Force Physics</strong>
      <span id="tune-obs-badge" class="badge">Classic</span>
    </div>
    <div id="tune-obs-physics-wrap" style="display:flex;flex-direction:column;gap:7px;">
      <div class="tune-row">
        <div class="tune-row-head"><span>Center Force</span><span id="tune-obs-center-val" class="tune-val">1.00×</span></div>
        <input id="tune-obs-center" class="tune-slider" type="range" min="0.25" max="2.2" step="0.05" value="1" />
      </div>
      <div class="tune-row">
        <div class="tune-row-head"><span>Repel Force</span><span id="tune-obs-repel-val" class="tune-val">1.00×</span></div>
        <input id="tune-obs-repel" class="tune-slider" type="range" min="0.35" max="2.2" step="0.05" value="1" />
      </div>
      <div class="tune-row">
        <div class="tune-row-head"><span>Link Distance</span><span id="tune-obs-dist-val" class="tune-val">1.00×</span></div>
        <input id="tune-obs-dist" class="tune-slider" type="range" min="0.5" max="1.9" step="0.05" value="1" />
      </div>
      <label class="tune-check" title="Show genuinely unlinked notes (sessions that still need export) as a 360° outer halo">
        <span>Orphan Perimeter Halo</span>
        <input id="tune-obs-orphans" type="checkbox" />
      </label>
      <button id="btn-obs-timelapse" type="button" class="btn" style="width:100%;justify-content:center;font-weight:600;border-color:var(--glass-border-hi);" title="Play live chronological Second-Brain growth timelapse">🪄 Timelapse Growth</button>
    </div>
  </div>

  <div id="tune-sync-sec" class="tune-sec" style="display:none;">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:6px;">
      <strong style="font-family:var(--font-display);font-size:12px;color:var(--accent-text);">🔄 Sync &amp; Auto-Summarizer</strong>
      <span id="sync-engine-badge" class="badge badge-accent">agy Hydrogen</span>
    </div>
    <div class="tune-row">
      <div class="tune-row-head"><span>Summarizer Priority</span></div>
      <select id="sync-engine" class="tune-select" title="Choose how new or pending sessions are summarized when clicking Sync">
        <option value="auto">Auto: agy (Hydrogen) → Gemini API</option>
        <option value="agy">Antigravity CLI Only (agy Hydrogen)</option>
        <option value="gemini-api">Gemini API Only (Flash-Lite Latest)</option>
        <option value="none">Fast Publish &amp; KG Only (No LLM)</option>
      </select>
    </div>
    <div id="sync-agy-model-row" class="tune-row">
      <div class="tune-row-head"><span>Antigravity Hydrogen Model</span></div>
      <select id="sync-agy-model" class="tune-select" title="Hydrogen effort level for agy CLI">
        <option value="gemini-4-hydrogen-medium">gemini-4-hydrogen-medium (Default)</option>
        <option value="gemini-4-hydrogen-low">gemini-4-hydrogen-low (Fastest)</option>
        <option value="gemini-4-hydrogen-high">gemini-4-hydrogen-high (Deep)</option>
      </select>
    </div>
    <div class="tune-row">
      <div class="tune-row-head"><span>Max New Chats Per Sync</span></div>
      <select id="sync-max-sum" class="tune-select" title="Caps how many unsummarized chats one Sync click processes">
        <option value="3">Up to 3 chats</option>
        <option value="5">Up to 5 chats (Default)</option>
        <option value="10">Up to 10 chats</option>
        <option value="20">Up to 20 chats</option>
      </select>
    </div>
    <label class="tune-check" title="Also check the latest 2 chats per tracked project across Antigravity, Codex, and Claude">
      <span>Scan latest chats on Sync</span>
      <input id="sync-scan-stores" type="checkbox" checked />
    </label>
    <label class="tune-check" title="One-shot: the next Sync also re-sends chats whose summary failed before, using the summarizer above. Turns itself off once that Sync starts; never saved.">
      <span>Retry failed summaries (next Sync only)</span>
      <input id="sync-retry-failed" type="checkbox" />
    </label>
  </div>

  <div class="tune-sec" style="display:flex;flex-direction:row;gap:6px;">
    <button id="btn-export-png" type="button" class="btn" style="flex:1;justify-content:center;" title="Download current canvas snapshot as PNG">📷 Save PNG</button>
    <button id="btn-refresh" type="button" class="btn" style="display:none;flex:1;justify-content:center;" title="Reload live data from SQLite &amp; MemPalace">↻ Refresh</button>
  </div>
</aside>

<!-- Subtle Obsidian Top-Right Corner Trigger (Shown ONLY in 8. Obsidian Graph) -->
<div id="obs-corner-bar" class="obs-corner-bar glass" aria-label="Obsidian graph quick presets">
  <button class="obs-corner-btn" data-obs-preset="charcoal" title="Classic Charcoal — authentic #1e1e1e Obsidian dark charcoal + Semantic Memory Roles + 360° Outer Halo">🌗 Classic</button>
  <button class="obs-corner-btn" data-obs-preset="midnight" title="Midnight Cosmos — deep dark obsidian + colored Project MOC Dandelion Bouquets">🌌 Midnight</button>
  <button class="obs-corner-btn" data-obs-preset="project" title="Slate Wings — dark graphite slate + canonical Project Wing colors">🎨 Slate</button>
  <button id="btn-obs-timelapse-hud" class="obs-corner-btn" title="Play chronological graph timelapse">🪄</button>
  <button id="btn-obs-gear-hud" class="obs-corner-btn" title="Open Obsidian force &amp; physics sliders (T)">⚙</button>
</div>

<!-- Obsidian Semantic Color Groups Legend (Interactive Group-By + Spotlight + Visibility) -->
<aside id="obs-legend" class="obs-legend glass" aria-label="Obsidian color groups legend">
  <div class="obs-legend-head">
    <span class="obs-legend-title">Group</span>
    <select id="obs-group-by" class="obs-group-select" title="Choose what node colors represent">
      <option value="role">By Role</option>
      <option value="project">By Project</option>
      <option value="source">By AI Client</option>
      <option value="status">By Status</option>
    </select>
    <div style="display:flex;align-items:center;gap:3px;margin-left:auto;">
      <button id="btn-obs-leg-clear" class="btn btn-sm" style="display:none;padding:1px 5px;font-size:10px;" title="Clear active group spotlight">All</button>
      <button id="btn-obs-leg-toggle" class="btn btn-sm" style="padding:1px 5px;font-size:10px;" title="Collapse or expand color groups">▾</button>
    </div>
  </div>
  <div id="obs-legend-list" class="obs-legend-list"></div>
  <div class="obs-legend-hint">Click name to spotlight · 👁 to hide/show</div>
</aside>

<!-- Right Slide-Over Inspector -->
<aside id="inspector" class="inspector glass closed" aria-label="Node inspector">
  <div class="insp-head">
    <div class="insp-head-top">
      <div id="insp-badges" class="insp-badges"></div>
      <div style="display:flex;gap:4px;flex-shrink:0;">
        <button id="insp-copy-brief" class="btn btn-sm" title="Copy structured Markdown continuation brief">📋 Copy Brief</button>
        <button id="insp-ego" class="btn btn-sm" title="Focus Radial Ego Orbit on this node">◎ Ego</button>
        <button id="insp-pulse" class="btn btn-sm" title="Pulse from this node">⚡</button>
        <button id="insp-close" class="btn btn-sm" title="Close inspector">✕</button>
      </div>
    </div>
    <h2 id="insp-title" class="insp-title" dir="auto"></h2>
  </div>
  <div id="insp-body" class="insp-body"></div>
</aside>

<!-- Bottom-Left Compact Collapsible Timeline & Status Pill -->
<div id="bottom-hud" class="bottom-hud glass">
  <button id="btn-timeline-toggle" type="button" class="btn btn-sm" title="Expand or collapse date range filter & chronological slider">📅 <span id="time-pill-lbl">All dates</span></button>
  <div class="timeline-group">
    <button id="btn-play-time" type="button" class="btn btn-sm" title="Play timeline progression from the selected start date">▶</button>
    <label class="date-field" title="Show memories beginning from this date onward (YYYY-MM-DD)">
      <span>From</span>
      <input id="date-from" class="date-inp" type="date" aria-label="Start date (beginning from)" />
    </label>
    <div class="dual-range-wrap" title="Drag left handle for From date · Drag right handle for To date">
      <div class="dual-range-track"></div>
      <div id="dual-range-fill" class="dual-range-fill"></div>
      <input id="time-from-slider" class="dual-range-input" type="range" min="0" max="0" value="0" aria-label="Start date range slider" />
      <input id="time-slider" class="dual-range-input" type="range" min="0" max="0" value="0" aria-label="End date range slider" />
    </div>
    <label class="date-field" title="Optional upper date cutoff (leave empty for up to latest)">
      <span>To</span>
      <input id="date-to" class="date-inp" type="date" aria-label="End date (up to)" />
    </label>
    <div class="date-presets" role="group" aria-label="Quick date range presets">
      <button type="button" class="btn btn-sm" data-date-preset="7" title="Latest 7 days">7d</button>
      <button type="button" class="btn btn-sm" data-date-preset="30" title="Latest 30 days">30d</button>
      <button type="button" class="btn btn-sm" data-date-preset="90" title="Latest 90 days">90d</button>
      <button id="btn-time-all" type="button" class="btn btn-sm active" title="Show all dates">All</button>
    </div>
    <span id="time-readout" class="date-readout">All dates</span>
  </div>
  <div class="telemetry">
    <span><strong id="stat-nodes">0</strong> nodes · <strong id="stat-edges">0</strong> links</span>
    <span id="stat-fps">60 FPS</span>
  </div>
</div>

<!-- Bottom-Right Compact Canvas Controls Dock (Figma / React-Flow style) -->
<div id="canvas-dock" class="canvas-dock glass" role="group" aria-label="Canvas camera and arrangement controls">
  <button id="btn-pan" type="button" class="btn btn-sm" title="Pan background by dragging (toggles Pan vs 3D Orbit in 3D Force · shortcut: P or hold Space)">🖐 Pan</button>
  <button id="btn-move" type="button" class="btn btn-sm" title="Arrange mode: drag any Project Hub to move its cluster, or drag individual nodes (shortcut: M or hold Alt)">✋ Move</button>
  <button id="btn-fit" type="button" class="btn btn-sm" title="Center and fit all visible nodes on screen (shortcut: F)">🎯 Fit</button>
  <button id="btn-motion" type="button" class="btn btn-sm" title="Pause or resume motion">⏸</button>
  <button id="btn-reset" type="button" class="btn btn-sm" title="Reset camera view, filters, and pinned node positions">↺</button>
</div>

<div id="sync-toast" class="sync-toast" role="status" aria-live="polite"></div>
<div id="hover-tip" class="hover-tip"></div>
<div id="search-dropdown" class="search-dropdown glass" role="listbox" aria-label="Search results" style="display:none;"></div>

<script id="boot-config" type="application/json">__BOOT_CONFIG__</script>
<script id="graph-data" type="application/json">__GRAPH_DATA__</script>

<script>
/*__EXPLORER_JS__*/
</script>
</body>
</html>
"""
