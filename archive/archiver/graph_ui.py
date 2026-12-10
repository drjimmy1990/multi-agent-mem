"""100% self-contained, zero-CDN HTML/CSS/Canvas2D renderer for the Memory & Session Graph Explorer.

Supports 8 live-switchable visual aesthetics (skins) × 8 independent spatial layouts = 64 combinations,
5 edge layers (including client-side bilingual TF-IDF semantic similarity), command-palette search
with radial retrieval pulses, collapsible filters & dock, open-items backlog filter, localStorage &
URL hash persistence, cursor-anchored zoom, cluster dive, and an RTL-friendly slide-over inspector.
"""
from __future__ import annotations

import json
from typing import Any

VALID_SKINS = ("nebula", "supermemory", "blueprint", "brain", "astrolabe", "cyber", "dendrites", "obsidian")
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
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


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
    return _HTML_TEMPLATE.replace("__TITLE__", title).replace(
        "__BOOT_CONFIG__", _safe_embed_json(boot_cfg)
    ).replace("__GRAPH_DATA__", _safe_embed_json(payload))


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__</title>
<style>
  :root {
    --bg-base: #050814;
    --glass-bg: rgba(9, 14, 28, 0.74);
    --glass-strong: rgba(8, 12, 24, 0.88);
    --glass-border: rgba(148, 163, 184, 0.18);
    --glass-border-hi: rgba(56, 189, 248, 0.45);
    --accent: #38bdf8;
    --accent-soft: rgba(56, 189, 248, 0.16);
    --accent-text: #e0f2fe;
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
    --text-dim: #64748b;
    --warn-bg: rgba(245, 158, 11, 0.15);
    --warn-border: rgba(245, 158, 11, 0.45);
    --warn-text: #fde68a;
    --danger-bg: rgba(244, 63, 94, 0.15);
    --danger-border: rgba(244, 63, 94, 0.45);
    --danger-text: #fecdd3;
    --ok-bg: rgba(16, 185, 129, 0.15);
    --ok-border: rgba(16, 185, 129, 0.45);
    --ok-text: #a7f3d0;
    --font-ui: "Segoe UI Variable", "Segoe UI", "Tahoma", system-ui, sans-serif;
    --font-display: "Bahnschrift", "Segoe UI Variable Display", "Segoe UI", sans-serif;
    --font-mono: "Cascadia Mono", "Consolas", ui-monospace, monospace;
    --radius: 12px;
    --hud-top: 112px;
    --hud-bottom: 72px;
  }

  [data-skin="supermemory"] {
    --bg-base: #09090d;
    --glass-bg: rgba(14, 15, 22, 0.82);
    --glass-strong: rgba(12, 13, 20, 0.92);
    --accent: #38bdf8;
    --accent-soft: rgba(56, 189, 248, 0.14);
    --glass-border: rgba(148, 163, 184, 0.20);
  }
  [data-skin="blueprint"] {
    --bg-base: #020b16;
    --glass-bg: rgba(4, 22, 40, 0.78);
    --glass-strong: rgba(3, 17, 32, 0.90);
    --accent: #22d3ee;
    --accent-soft: rgba(34, 211, 238, 0.16);
    --glass-border: rgba(34, 211, 238, 0.26);
    --glass-border-hi: rgba(34, 211, 238, 0.65);
  }
  [data-skin="brain"] {
    --bg-base: #070412;
    --glass-bg: rgba(18, 10, 34, 0.76);
    --glass-strong: rgba(14, 8, 28, 0.90);
    --accent: #c084fc;
    --accent-soft: rgba(192, 132, 252, 0.18);
    --glass-border: rgba(192, 132, 252, 0.22);
    --glass-border-hi: rgba(192, 132, 252, 0.55);
  }
  [data-skin="astrolabe"] {
    --bg-base: #090807;
    --glass-bg: rgba(20, 17, 14, 0.82);
    --glass-strong: rgba(16, 14, 11, 0.93);
    --accent: #e5be75;
    --accent-soft: rgba(229, 190, 117, 0.15);
    --accent-text: #fef3d6;
    --text-main: #f6efe2;
    --text-muted: #bfb4a2;
    --glass-border: rgba(217, 178, 108, 0.24);
    --glass-border-hi: rgba(245, 208, 138, 0.60);
  }
  [data-skin="cyber"] {
    --bg-base: #030508;
    --glass-bg: rgba(4, 10, 16, 0.84);
    --glass-strong: rgba(3, 7, 12, 0.94);
    --accent: #00f5ff;
    --accent-soft: rgba(0, 245, 255, 0.14);
    --glass-border: rgba(0, 245, 255, 0.26);
    --glass-border-hi: rgba(255, 43, 214, 0.65);
  }
  [data-skin="dendrites"] {
    --bg-base: #03070e;
    --glass-bg: rgba(6, 16, 26, 0.80);
    --glass-strong: rgba(4, 12, 21, 0.92);
    --accent: #2dd4bf;
    --accent-soft: rgba(45, 212, 191, 0.16);
    --accent-text: #ccfbf1;
    --glass-border: rgba(45, 212, 191, 0.24);
    --glass-border-hi: rgba(56, 189, 248, 0.60);
  }
  [data-skin="obsidian"] {
    --bg-base: #1b1c20;
    --glass-bg: rgba(28, 29, 34, 0.92);
    --glass-strong: rgba(22, 23, 27, 0.98);
    --accent: #8b7cf6;
    --accent-soft: rgba(139, 124, 246, 0.17);
    --accent-text: #ede9fe;
    --glass-border: rgba(255, 255, 255, 0.13);
    --glass-border-hi: rgba(139, 124, 246, 0.55);
  }
  [data-skin="obsidian"][data-obs-style="midnight"] {
    --bg-base: #080a11;
    --glass-bg: rgba(12, 14, 22, 0.92);
    --glass-strong: rgba(9, 11, 18, 0.98);
    --accent: #7aa2f7;
    --accent-soft: rgba(122, 162, 247, 0.16);
    --accent-text: #dbeafe;
    --glass-border-hi: rgba(122, 162, 247, 0.55);
  }
  [data-skin="obsidian"][data-obs-style="project"] {
    --bg-base: #14151b;
    --glass-bg: rgba(22, 24, 31, 0.92);
    --glass-strong: rgba(17, 18, 24, 0.98);
  }

  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
    background: var(--bg-base); color: var(--text-main);
    font-family: var(--font-ui); font-size: 13px; -webkit-font-smoothing: antialiased;
  }

  #stage {
    position: fixed; inset: 0; width: 100vw; height: 100vh;
    display: block; touch-action: none; cursor: grab;
  }
  #stage.dragging { cursor: grabbing; }
  #stage.pointer { cursor: pointer; }
  #stage.pan-ready { cursor: grab; }
  #stage.move-ready { cursor: grab; }
  #stage.move-dragging { cursor: grabbing; }

  .glass {
    background: var(--glass-bg);
    backdrop-filter: blur(16px) saturate(1.25);
    -webkit-backdrop-filter: blur(16px) saturate(1.25);
    border: 1px solid var(--glass-border);
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.42);
  }

  /* Top Floating HUD (strictly above all side drawers, corner bars & pill dock) */
  .top-hud {
    position: fixed; top: 12px; left: 12px; right: 12px; z-index: 500;
    display: flex; flex-direction: column; gap: 8px; pointer-events: none;
  }
  .hud-row {
    position: relative;
    display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
    pointer-events: auto;
  }
  .hud-row-main { z-index: 30; }
  .hud-row-dock { z-index: 5; }
  .hud-bar {
    position: relative; z-index: 30;
    display: flex; align-items: center; gap: 4px; flex-wrap: nowrap;
    padding: 5px 8px; border-radius: var(--radius); width: 100%;
  }
  .hud-left, .hud-right {
    display: inline-flex; align-items: center; gap: 4px; flex-shrink: 0;
  }
  .hud-bar .btn { padding: 4px 7px; font-size: 11px; gap: 4px; }
  .hud-bar .btn-sm { padding: 3px 6px; font-size: 10.5px; }
  .hud-right { margin-left: auto; }
  .hud-menu-wrap { position: relative; display: inline-flex; }
  .hud-pop {
    position: absolute; top: calc(100% + 7px); left: 0; z-index: 9200;
    min-width: 215px; max-height: 420px; overflow-y: auto;
    border-radius: 11px; padding: 6px;
    background: var(--glass-strong);
    background-color: rgba(11, 15, 27, 0.985);
    border: 1px solid var(--glass-border-hi);
    box-shadow: 0 22px 48px rgba(0, 0, 0, 0.82);
    display: none; flex-direction: column; gap: 3px;
  }
  [data-skin="obsidian"] .hud-pop {
    background-color: rgba(24, 25, 30, 0.985);
  }
  [data-skin="astrolabe"] .hud-pop {
    background-color: rgba(18, 15, 12, 0.985);
  }
  .hud-pop.hud-pop-right { left: auto; right: 0; min-width: 256px; }
  .hud-pop.open { display: flex; }
  .pop-sec-lbl {
    font-family: var(--font-mono); font-size: 9.5px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--text-dim); padding: 4px 8px 2px;
  }
  .menu-opt {
    appearance: none; border: 1px solid transparent; background: transparent;
    color: var(--text-main); font-family: var(--font-ui); font-size: 12px;
    padding: 6px 9px; border-radius: 7px; cursor: pointer; width: 100%;
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    text-align: left; transition: background 0.12s, border-color 0.12s;
  }
  .menu-opt:hover { background: rgba(255, 255, 255, 0.07); }
  .menu-opt.active {
    background: var(--accent-soft); border-color: var(--glass-border-hi); color: var(--accent-text); font-weight: 600;
  }
  .menu-check { font-family: var(--font-mono); font-size: 11px; color: var(--accent); opacity: 0; }
  .menu-opt.active .menu-check { opacity: 1; }
  .proj-pop-row {
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
    padding: 4px 7px; border-radius: 7px; transition: background 0.12s;
  }
  .proj-pop-row:hover { background: rgba(255, 255, 255, 0.06); }
  .proj-pop-solo {
    flex: 1; min-width: 0; appearance: none; border: none; background: transparent;
    color: var(--text-main); font-family: var(--font-ui); font-size: 12px;
    display: inline-flex; align-items: center; gap: 7px; cursor: pointer; text-align: left; padding: 2px 0;
  }
  .proj-pop-solo.dimmed { opacity: 0.45; }
  .view-quick-grid {
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px; padding: 2px 2px 4px;
  }
  .view-dot {
    width: 6px; height: 6px; border-radius: 50%; background: var(--accent);
    box-shadow: 0 0 8px var(--accent); display: none;
  }
  .btn.has-dot .view-dot { display: inline-block; }
  .btn-docs {
    text-decoration: none; border-color: var(--glass-border-hi) !important;
    background: var(--accent-soft) !important; color: var(--accent-text) !important;
    font-weight: 600;
  }
  .btn-docs:hover { filter: brightness(1.15); }
  .brand {
    display: flex; align-items: center; gap: 6px; padding-right: 5px;
    border-right: 1px solid var(--glass-border);
  }
  .brand-dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: var(--accent); box-shadow: 0 0 12px var(--accent);
  }
  .brand-title {
    font-family: var(--font-display); font-weight: 600; letter-spacing: 0.02em;
    font-size: 13px; white-space: nowrap;
  }
  .mode-pill {
    font-family: var(--font-mono); font-size: 9.5px; padding: 2px 6px;
    border-radius: 999px; border: 1px solid var(--glass-border);
    color: var(--accent); background: var(--accent-soft); white-space: nowrap;
  }

  .search-wrap {
    position: relative; display: flex; align-items: center; gap: 4px;
    flex: 1 1 130px; max-width: 340px; min-width: 112px;
    background: rgba(2, 6, 16, 0.55); border: 1px solid var(--glass-border);
    border-radius: 9px; padding: 2px 6px;
    transition: border-color 0.16s ease;
  }
  .search-wrap:focus-within { border-color: var(--glass-border-hi); }
  .search-wrap input {
    flex: 1; background: transparent; border: none; outline: none;
    color: var(--text-main); font-family: var(--font-ui); font-size: 12.5px;
    padding: 5px 4px; min-width: 0;
  }
  .search-wrap input::placeholder { color: var(--text-dim); }
  .search-mode {
    background: rgba(255,255,255,0.05); color: var(--text-muted);
    border: 1px solid var(--glass-border); border-radius: 6px;
    font-size: 11px; padding: 3px 6px; cursor: pointer; outline: none;
  }
  .search-mode option { background: #0b1020; color: #f1f5f9; }
  .search-count {
    font-family: var(--font-mono); font-size: 10.5px; color: var(--accent);
    padding: 0 4px; white-space: nowrap;
  }
  .search-dropdown {
    position: fixed; top: 0; left: 0;
    width: 420px; max-width: calc(100vw - 24px);
    max-height: 380px; overflow-y: auto; z-index: 9500;
    border-radius: 11px; padding: 6px;
    background: var(--glass-strong); border: 1px solid var(--glass-border-hi);
    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.68);
  }
  .sd-group {
    font-family: var(--font-mono); font-size: 10px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--text-dim); padding: 6px 8px 3px;
    display: flex; align-items: center; justify-content: space-between;
  }
  .sd-row {
    display: flex; flex-direction: column; gap: 3px;
    padding: 7px 9px; border-radius: 8px; cursor: pointer;
    border: 1px solid transparent; transition: background 0.12s, border-color 0.12s;
  }
  .sd-row:hover, .sd-row.active {
    background: var(--accent-soft); border-color: var(--glass-border-hi);
  }
  .sd-row-top {
    display: flex; align-items: center; justify-content: space-between; gap: 8px; min-width: 0;
  }
  .sd-title-wrap {
    display: flex; align-items: center; gap: 7px; flex: 1; min-width: 0;
  }
  .sd-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .sd-title {
    font-size: 12.5px; font-weight: 600; color: var(--text-main);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .sd-score {
    font-family: var(--font-mono); font-size: 10px; padding: 1px 6px; border-radius: 999px;
    background: rgba(255,255,255,0.06); border: 1px solid var(--glass-border);
    color: var(--accent-text); flex-shrink: 0;
  }
  .sd-meta {
    display: flex; align-items: center; gap: 5px; flex-wrap: wrap;
    font-family: var(--font-mono); font-size: 10px; color: var(--text-muted); padding-left: 15px;
  }
  .sd-wing-pill {
    padding: 0 5px; border-radius: 999px; border: 1px solid var(--glass-border);
    background: rgba(255,255,255,0.04); color: var(--text-main);
  }
  .sd-pill-dim {
    padding: 0 5px; border-radius: 999px; border: 1px solid var(--warn-border);
    background: var(--warn-bg); color: var(--warn-text);
  }
  .sd-snippet {
    font-size: 11px; color: var(--text-muted); padding-left: 15px;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    unicode-bidi: plaintext;
  }
  .sd-empty {
    padding: 12px 10px; font-size: 12px; color: var(--text-dim); text-align: center;
  }

  .btn {
    appearance: none; background: rgba(255,255,255,0.04); color: var(--text-main);
    border: 1px solid var(--glass-border); border-radius: 8px;
    padding: 5px 9px; font-size: 11.5px; font-family: var(--font-ui);
    cursor: pointer; display: inline-flex; align-items: center; gap: 5px;
    white-space: nowrap; transition: background 0.15s, border-color 0.15s, color 0.15s;
  }
  .btn:hover { background: rgba(255,255,255,0.10); border-color: var(--glass-border-hi); }
  .btn.active {
    background: var(--accent-soft); border-color: var(--accent); color: var(--accent-text);
  }
  .btn-sm { padding: 3px 7px; font-size: 11px; border-radius: 6px; }

  .btn.is-muted-toggle {
    opacity: 0.58; border-style: dashed; color: var(--text-muted);
  }
  .pill-dock {
    position: relative; z-index: 5;
    display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap;
    padding: 5px 8px; border-radius: 10px;
  }
  .pill-dock.dock-collapsed { display: none; }
  .hud-row:has(> .pill-dock.dock-collapsed) { display: none; }
  .open-cnt-badge {
    font-family: var(--font-mono); font-size: 10px; padding: 0 5px; border-radius: 999px;
    background: rgba(245, 158, 11, 0.18); color: var(--warn-text);
    border: 1px solid rgba(245, 158, 11, 0.35);
  }
  .pill-group {
    display: flex; align-items: center; gap: 4px; flex-wrap: wrap;
  }
  .pill-lbl {
    font-family: var(--font-mono); font-size: 10px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--text-dim); margin: 0 4px 0 2px;
  }
  .pill {
    appearance: none; border: 1px solid transparent; background: transparent;
    color: var(--text-muted); font-size: 11.5px; font-family: var(--font-ui);
    padding: 3.5px 8px; border-radius: 7px; cursor: pointer; white-space: nowrap;
    transition: all 0.15s ease;
  }
  .pill:hover { color: var(--text-main); background: rgba(255,255,255,0.06); }
  .pill.active {
    color: var(--accent-text); background: var(--accent-soft);
    border-color: var(--glass-border-hi);
  }
  #project-pills {
    max-height: 56px; overflow-y: auto; scrollbar-width: thin; padding-right: 4px;
  }
  .proj-chip {
    appearance: none; border: 1px solid var(--glass-border); background: rgba(255,255,255,0.03);
    color: var(--text-muted); font-size: 11px; font-family: var(--font-ui);
    padding: 3px 8px; border-radius: 999px; cursor: pointer; white-space: nowrap;
    display: inline-flex; align-items: center; gap: 5px; transition: all 0.15s ease;
  }
  .proj-chip:hover { color: var(--text-main); background: rgba(255,255,255,0.08); border-color: var(--glass-border-hi); }
  .proj-chip.active { color: var(--text-main); background: var(--accent-soft); border-color: var(--accent); }
  .proj-chip.dimmed { opacity: 0.42; }
  .proj-chip .chip-cnt { font-family: var(--font-mono); font-size: 10px; color: var(--text-dim); }

  /* Left Collapsible Filters & Recent Sessions Panels */
  .filters-panel, .recent-panel {
    position: fixed; top: var(--hud-top); left: 12px; bottom: var(--hud-bottom); width: 274px; z-index: 40;
    border-radius: var(--radius); padding: 12px; overflow-y: auto;
    display: flex; flex-direction: column; gap: 14px;
    transform: translateX(0); opacity: 1;
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.18s ease;
  }
  .recent-panel {
    width: 348px; max-width: calc(100vw - 24px); z-index: 46; gap: 10px; padding: 11px;
    background: var(--glass-strong);
  }
  .filters-panel.collapsed, .recent-panel.collapsed {
    transform: translateX(-380px); opacity: 0; pointer-events: none;
  }
  .rec-list { display: flex; flex-direction: column; gap: 6px; overflow-y: auto; flex: 1; padding-right: 2px; }
  .rec-group-hdr {
    font-family: var(--font-mono); font-size: 10px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--accent-text); padding: 6px 4px 2px;
    display: flex; align-items: center; justify-content: space-between;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
  }
  .rec-card {
    display: flex; flex-direction: column; gap: 4px; padding: 8px 9px;
    border-radius: 9px; cursor: pointer;
    background: rgba(255, 255, 255, 0.03); border: 1px solid var(--glass-border);
    transition: background 0.14s, border-color 0.14s, transform 0.12s;
  }
  .rec-card:hover, .rec-card.active {
    background: var(--accent-soft); border-color: var(--glass-border-hi);
  }
  .rec-card-top {
    display: flex; align-items: center; justify-content: space-between; gap: 6px; min-width: 0;
  }
  .rec-title-wrap {
    display: flex; align-items: center; gap: 6px; flex: 1; min-width: 0;
  }
  .rec-title {
    font-size: 12.2px; font-weight: 600; color: var(--text-main);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
  .rec-latest-pill {
    font-family: var(--font-mono); font-size: 9.5px; font-weight: 700;
    padding: 1px 6px; border-radius: 999px;
    background: rgba(52, 211, 153, 0.18); color: #6ee7b7;
    border: 1px solid rgba(52, 211, 153, 0.48); flex-shrink: 0;
  }
  .rec-meta {
    display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap;
    font-family: var(--font-mono); font-size: 10px; color: var(--text-muted);
  }
  .rec-meta-left { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
  .rec-snippet {
    font-size: 11px; color: var(--text-dim);
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    unicode-bidi: plaintext;
  }
  .flt-section-title {
    font-family: var(--font-mono); font-size: 10.5px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--text-dim); margin-bottom: 6px;
    display: flex; align-items: center; justify-content: space-between;
  }
  .flt-list { display: flex; flex-direction: column; gap: 4px; }
  .flt-item {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 4px 7px; border-radius: 7px; cursor: pointer;
    background: rgba(255,255,255,0.02); border: 1px solid transparent;
    transition: background 0.14s, border-color 0.14s;
  }
  .flt-item:hover { background: rgba(255,255,255,0.06); border-color: var(--glass-border); }
  .flt-item label {
    display: flex; align-items: center; gap: 7px; cursor: pointer; flex: 1; min-width: 0;
  }
  .flt-item input[type="checkbox"] { accent-color: var(--accent); cursor: pointer; margin: 0; }
  .swatch { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
  .flt-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; }
  .flt-cnt { font-family: var(--font-mono); font-size: 10.5px; color: var(--text-dim); }

  /* Right Slide-Over Inspector (RTL-friendly) */
  .inspector {
    position: fixed; top: var(--hud-top); right: 12px; bottom: var(--hud-bottom); width: 410px; max-width: calc(100vw - 24px);
    z-index: 48; border-radius: var(--radius); display: flex; flex-direction: column;
    overflow: hidden; background: var(--glass-strong);
    transform: translateX(0); opacity: 1;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.2s ease;
  }
  .inspector.closed {
    transform: translateX(440px); opacity: 0; pointer-events: none;
  }

  /* Tucked-Away Visual & Arrangement Studio Popover */
  .tune-panel {
    position: fixed; top: var(--hud-top); right: 12px; width: 312px;
    max-width: calc(100vw - 24px); max-height: calc(100vh - var(--hud-top) - var(--hud-bottom));
    z-index: 52; border-radius: var(--radius); padding: 12px 13px;
    overflow-y: auto; background: var(--glass-strong);
    border: 1px solid var(--glass-border-hi);
    display: flex; flex-direction: column; gap: 11px;
    transform: translateY(0) scale(1); opacity: 1; transform-origin: top right;
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.16s ease;
  }
  .tune-panel.collapsed {
    transform: translateY(-10px) scale(0.96); opacity: 0; pointer-events: none;
  }
  .tune-sec {
    display: flex; flex-direction: column; gap: 7px;
    padding-top: 8px; border-top: 1px solid rgba(148, 163, 184, 0.14);
  }
  .tune-row {
    display: flex; flex-direction: column; gap: 4px;
  }
  .tune-row-head {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    font-size: 11.5px; color: var(--text-muted);
  }
  .tune-val {
    font-family: var(--font-mono); font-size: 10.5px; color: var(--accent-text);
    background: rgba(255, 255, 255, 0.05); border: 1px solid var(--glass-border);
    padding: 1px 6px; border-radius: 999px;
  }
  .tune-select {
    width: 100%; background: rgba(2, 6, 16, 0.65); color: var(--text-main);
    border: 1px solid var(--glass-border); border-radius: 7px;
    font-size: 11.5px; font-family: var(--font-ui); padding: 5px 8px;
    cursor: pointer; outline: none;
  }
  .tune-select:focus { border-color: var(--glass-border-hi); }
  .tune-select option { background: #0b1020; color: #f1f5f9; }
  .tune-slider {
    width: 100%; accent-color: var(--accent); cursor: pointer; margin: 1px 0 0;
  }
  .tune-check {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    font-size: 11.5px; color: var(--text-muted); cursor: pointer; padding: 2px 0;
  }
  .tune-check input { accent-color: var(--accent); cursor: pointer; margin: 0; }
  .obs-corner-bar {
    position: fixed; top: var(--hud-top); right: 12px; z-index: 44;
    display: none; align-items: center; gap: 5px;
    padding: 4px 6px; border-radius: 10px;
  }
  .obs-corner-bar.visible { display: flex; }
  .obs-corner-btn {
    appearance: none; background: rgba(255, 255, 255, 0.05); color: var(--text-muted);
    border: 1px solid var(--glass-border); border-radius: 7px;
    padding: 4px 8px; font-size: 11.5px; font-family: var(--font-ui);
    cursor: pointer; display: inline-flex; align-items: center; gap: 4px;
    transition: all 0.14s ease; white-space: nowrap;
  }
  .obs-corner-btn:hover { color: var(--text-main); border-color: var(--glass-border-hi); background: rgba(255,255,255,0.10); }
  .obs-corner-btn.active { color: var(--accent-text); border-color: var(--accent); background: var(--accent-soft); }

  /* Obsidian Semantic Color Groups Legend (Bottom-Left) */
  .obs-legend {
    position: fixed; left: 12px; bottom: 60px; z-index: 42;
    width: 214px; border-radius: 11px; padding: 8px 10px;
    display: none; flex-direction: column; gap: 6px;
    transition: left 0.18s ease, opacity 0.16s ease;
    user-select: none;
  }
  .obs-legend.visible { display: flex; }
  .obs-legend.shifted { left: 294px; }
  .obs-legend.shifted-wide { left: 374px; }
  .obs-legend.collapsed .obs-legend-list,
  .obs-legend.collapsed .obs-legend-hint { display: none; }
  .obs-legend-head {
    display: flex; align-items: center; justify-content: space-between; gap: 6px;
  }
  .obs-legend-title {
    font-family: var(--font-mono); font-size: 10.5px; font-weight: 700;
    letter-spacing: 0.07em; text-transform: uppercase; color: var(--text-muted);
    display: inline-flex; align-items: center; gap: 6px;
  }
  .obs-legend-list {
    display: flex; flex-direction: column; gap: 2px;
  }
  .obs-leg-row-wrap {
    display: flex; align-items: center; gap: 3px;
  }
  .obs-leg-row {
    flex: 1; min-width: 0;
    appearance: none; border: 1px solid transparent; background: transparent;
    color: var(--text-main); border-radius: 6px; padding: 3px 6px;
    display: flex; align-items: center; justify-content: space-between; gap: 7px;
    font-size: 11.5px; font-family: var(--font-ui); cursor: pointer; text-align: left;
    transition: background 0.12s, border-color 0.12s, opacity 0.12s;
  }
  .obs-leg-row:hover { background: rgba(255,255,255,0.06); border-color: var(--glass-border); }
  .obs-leg-row.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent-text); }
  .obs-leg-row.is-hidden { opacity: 0.42; text-decoration: line-through; }
  .obs-leg-eye {
    appearance: none; border: 1px solid transparent; background: transparent;
    color: var(--text-muted); border-radius: 5px; padding: 2px 5px;
    font-size: 11px; line-height: 1; cursor: pointer; flex-shrink: 0;
    transition: color 0.12s, background 0.12s, opacity 0.12s;
  }
  .obs-leg-eye:hover { color: var(--text-main); background: rgba(255,255,255,0.08); }
  .obs-leg-eye.is-off { opacity: 0.38; color: var(--text-dim); }
  .obs-group-select {
    background: rgba(255,255,255,0.06); color: var(--accent-text);
    border: 1px solid var(--glass-border-hi); border-radius: 6px;
    padding: 2px 6px; font-size: 10.5px; font-family: var(--font-ui); font-weight: 600;
    cursor: pointer; outline: none;
  }
  .obs-group-select option { background: #181a22; color: #f1f5f9; }
  .rec-open-tasks {
    margin: 4px 0 0; padding: 5px 8px; border-radius: 6px;
    background: rgba(246, 193, 119, 0.09); border: 1px solid rgba(246, 193, 119, 0.28);
    display: flex; flex-direction: column; gap: 3px;
  }
  .rec-open-task-item {
    font-size: 11.5px; line-height: 1.4; color: #fde68a; word-break: break-word;
  }
  .obs-leg-left { display: inline-flex; align-items: center; gap: 7px; min-width: 0; }
  .obs-leg-dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }
  .obs-leg-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .obs-leg-cnt { font-family: var(--font-mono); font-size: 10px; color: var(--text-dim); flex-shrink: 0; }
  .obs-legend-hint {
    font-family: var(--font-mono); font-size: 9.5px; color: var(--text-dim);
    border-top: 1px solid var(--glass-border); padding-top: 4px;
  }
  .tune-dot {
    width: 6px; height: 6px; border-radius: 50%; background: var(--accent);
    box-shadow: 0 0 8px var(--accent); display: none;
  }
  #btn-tune.is-tuned .tune-dot { display: inline-block; }
  .insp-head {
    padding: 13px 14px 10px; border-bottom: 1px solid var(--glass-border);
    display: flex; flex-direction: column; gap: 8px; flex-shrink: 0;
  }
  .insp-head-top {
    display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: wrap;
  }
  .insp-badges { display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }
  .badge {
    font-family: var(--font-mono); font-size: 10px; padding: 2px 7px;
    border-radius: 999px; border: 1px solid var(--glass-border);
    background: rgba(255,255,255,0.05); color: var(--text-muted);
  }
  .badge-accent { border-color: var(--glass-border-hi); background: var(--accent-soft); color: var(--accent-text); }
  .badge-ok { border-color: var(--ok-border); background: var(--ok-bg); color: var(--ok-text); }
  .badge-warn { border-color: var(--warn-border); background: var(--warn-bg); color: var(--warn-text); }
  .badge-danger { border-color: var(--danger-border); background: var(--danger-bg); color: var(--danger-text); }
  .insp-title {
    font-family: var(--font-display); font-size: 15.5px; font-weight: 600;
    line-height: 1.4; margin: 0; color: var(--text-main); word-break: break-word;
  }
  .insp-body {
    flex: 1; overflow-y: auto; padding: 12px 14px 16px;
    display: flex; flex-direction: column; gap: 13px;
  }
  .insp-meta-grid {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px;
  }
  .meta-box {
    background: rgba(255,255,255,0.03); border: 1px solid var(--glass-border);
    border-radius: 8px; padding: 6px 8px;
  }
  .meta-k { font-family: var(--font-mono); font-size: 10px; color: var(--text-dim); text-transform: uppercase; }
  .meta-v { font-size: 11.5px; color: var(--text-main); margin-top: 2px; word-break: break-word; overflow-wrap: anywhere; font-family: var(--font-mono); white-space: pre-line; }

  .insp-alert {
    padding: 8px 10px; border-radius: 8px; font-size: 12px; line-height: 1.45;
    border: 1px solid var(--warn-border); background: var(--warn-bg); color: var(--warn-text);
  }
  .insp-sec-h {
    font-family: var(--font-mono); font-size: 10.5px; text-transform: uppercase;
    letter-spacing: 0.08em; color: var(--accent); margin: 0 0 6px;
  }
  .prose-box {
    background: rgba(255,255,255,0.03); border: 1px solid var(--glass-border);
    border-radius: 9px; padding: 10px 11px; line-height: 1.65; font-size: 13px;
    white-space: pre-wrap; word-break: break-word; unicode-bidi: plaintext;
  }
  .item-list { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 6px; }
  .item-card {
    background: rgba(255,255,255,0.03); border: 1px solid var(--glass-border);
    border-radius: 8px; padding: 8px 10px; line-height: 1.55; font-size: 12.5px;
    unicode-bidi: plaintext;
  }
  .item-reason { color: var(--text-muted); font-size: 11.5px; margin-top: 4px; }
  .turn-chips { display: flex; flex-wrap: wrap; gap: 4px; margin-top: 5px; }
  .turn-chip {
    font-family: var(--font-mono); font-size: 10.5px; padding: 1px 6px; border-radius: 5px;
    border: 1px solid var(--glass-border-hi); background: var(--accent-soft);
    color: var(--accent-text); cursor: pointer;
  }
  .turn-chip:hover { filter: brightness(1.18); }

  .neighbor-list { display: flex; flex-wrap: wrap; gap: 5px; }
  .neighbor-btn {
    max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    font-size: 11.5px; padding: 4px 8px; border-radius: 7px;
    border: 1px solid var(--glass-border); background: rgba(255,255,255,0.04);
    color: var(--text-main); cursor: pointer; text-align: left;
  }
  .neighbor-btn:hover { border-color: var(--accent); background: var(--accent-soft); }

  /* Transcript Drawer inside Inspector */
  .transcript-box {
    border: 1px solid var(--glass-border); border-radius: 9px;
    background: rgba(2, 6, 14, 0.55); padding: 9px; display: flex; flex-direction: column; gap: 8px;
  }
  .transcript-controls { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .transcript-controls input {
    width: 96px; background: rgba(255,255,255,0.05); border: 1px solid var(--glass-border);
    border-radius: 6px; padding: 4px 6px; color: var(--text-main); font-family: var(--font-mono); font-size: 11px;
  }
  .turn-card {
    border: 1px solid var(--glass-border); border-radius: 7px; padding: 7px 9px;
    background: rgba(255,255,255,0.025); font-size: 12px; line-height: 1.55;
  }
  .turn-card.cited { border-color: var(--accent); background: var(--accent-soft); }
  .turn-card-head {
    display: flex; justify-content: space-between; font-family: var(--font-mono);
    font-size: 10.5px; color: var(--text-muted); margin-bottom: 4px;
  }
  .turn-card-text { white-space: pre-wrap; word-break: break-word; max-height: 220px; overflow-y: auto; }
  .cmd-box {
    font-family: var(--font-mono); font-size: 11px; background: rgba(0,0,0,0.45);
    border: 1px solid var(--glass-border); border-radius: 7px; padding: 7px 8px;
    word-break: break-all; color: var(--accent-text);
  }

  /* Bottom Status/Timeline Pill (Left) & Compact Canvas Controls Dock (Right) */
  .bottom-hud {
    position: fixed; bottom: 12px; left: 12px; z-index: 42;
    max-width: calc(100vw - 295px);
    border-radius: 11px; padding: 5px 10px;
    display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap;
    transition: max-width 0.22s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .bottom-hud.insp-shifted { max-width: calc(100vw - 690px); }
  .timeline-group {
    display: none; align-items: center; gap: 6px; width: auto; max-width: 100%;
    flex-wrap: wrap;
    padding-left: 8px; border-left: 1px solid var(--glass-border);
  }
  .bottom-hud.time-expanded .timeline-group { display: inline-flex; }
  .date-field {
    display: inline-flex; align-items: center; gap: 4px;
    font-family: var(--font-mono); font-size: 10.5px; color: var(--text-muted);
    white-space: nowrap;
  }
  .date-inp {
    background: rgba(15, 23, 42, 0.65);
    border: 1px solid var(--glass-border);
    border-radius: 6px;
    color: var(--text-main);
    font-family: var(--font-mono);
    font-size: 11px;
    padding: 2px 5px;
    height: 24px;
    width: 116px;
    color-scheme: dark;
    outline: none;
    transition: border-color 0.15s, box-shadow 0.15s;
  }
  .date-inp:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 2px var(--accent-soft);
  }
  .date-inp.has-val {
    border-color: var(--accent);
    color: var(--accent-text);
  }
  .dual-range-wrap {
    position: relative;
    width: 132px;
    height: 22px;
    display: inline-flex;
    align-items: center;
    flex-shrink: 0;
  }
  .dual-range-track {
    position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%);
    height: 4px; border-radius: 999px;
    background: rgba(148, 163, 184, 0.24);
    pointer-events: none;
  }
  .dual-range-fill {
    position: absolute; top: 50%; transform: translateY(-50%);
    height: 4px; border-radius: 999px;
    background: var(--accent);
    left: 0%; width: 100%;
    pointer-events: none;
  }
  .dual-range-input {
    position: absolute; inset: 0; width: 100%; height: 22px;
    margin: 0; background: transparent;
    pointer-events: none;
    -webkit-appearance: none; appearance: none;
  }
  .dual-range-input:focus { outline: none; }
  .dual-range-input::-webkit-slider-runnable-track { background: transparent; height: 4px; }
  .dual-range-input::-moz-range-track { background: transparent; height: 4px; }
  .dual-range-input::-webkit-slider-thumb {
    -webkit-appearance: none; appearance: none;
    pointer-events: auto; cursor: ew-resize;
    width: 13px; height: 13px; margin-top: -4.5px; border-radius: 50%;
    background: var(--accent-text);
    border: 2px solid #0b1020;
    box-shadow: 0 0 0 1px var(--accent), 0 1px 4px rgba(0, 0, 0, 0.55);
    transition: transform 0.12s;
  }
  .dual-range-input::-webkit-slider-thumb:hover { transform: scale(1.18); }
  .dual-range-input::-moz-range-thumb {
    pointer-events: auto; cursor: ew-resize;
    width: 13px; height: 13px; border-radius: 50%;
    background: var(--accent-text);
    border: 2px solid #0b1020;
    box-shadow: 0 0 0 1px var(--accent), 0 1px 4px rgba(0, 0, 0, 0.55);
    transition: transform 0.12s;
  }
  .date-presets {
    display: inline-flex; align-items: center; gap: 3px;
  }
  .date-presets .btn-sm { padding: 2px 6px; font-size: 10.5px; min-width: 0; }
  .date-readout {
    display: none;
    font-family: var(--font-mono); font-size: 11px; color: var(--accent-text);
    min-width: 74px; text-align: center;
  }
  .telemetry {
    display: inline-flex; align-items: center; gap: 8px; font-family: var(--font-mono);
    font-size: 11px; color: var(--text-muted); white-space: nowrap;
  }
  .telemetry strong { color: var(--text-main); font-weight: 600; }

  .canvas-dock {
    position: fixed; bottom: 12px; right: 12px; z-index: 42;
    border-radius: 11px; padding: 5px 7px;
    display: inline-flex; align-items: center; gap: 4px;
    transition: right 0.22s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .canvas-dock.insp-shifted { right: 404px; }

  @media (max-width: 1040px) {
    .hud-bar { flex-wrap: wrap; }
    .canvas-dock.insp-shifted { right: 12px; }
    .bottom-hud.insp-shifted { max-width: calc(100vw - 24px); }
  }

  /* Floating Sync Status Toast */
  .sync-toast {
    position: fixed; top: 68px; left: 50%; transform: translateX(-50%);
    z-index: 9700; pointer-events: none;
    padding: 7px 14px; border-radius: 999px;
    font-family: var(--font-mono); font-size: 11.5px; color: var(--ok-text);
    background: rgba(8, 22, 18, 0.94); border: 1px solid var(--ok-border);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.62);
    opacity: 0; transition: opacity 0.2s ease, transform 0.2s ease;
    white-space: nowrap; max-width: calc(100vw - 32px); overflow: hidden; text-overflow: ellipsis;
  }
  .sync-toast.visible { opacity: 1; transform: translateX(-50%) translateY(0); }
  .sync-toast.is-warn { color: var(--warn-text); background: rgba(28, 20, 6, 0.94); border-color: var(--warn-border); }
  .sync-toast.is-err { color: var(--danger-text); background: rgba(34, 10, 16, 0.94); border-color: var(--danger-border); }
  .btn-sync { border-color: var(--ok-border); color: var(--ok-text); background: var(--ok-bg); font-weight: 600; }
  .btn-sync:hover { filter: brightness(1.16); }
  .btn-sync:disabled { opacity: 0.65; cursor: wait; }

  /* Floating Hover Tooltip */
  .hover-tip {
    position: fixed; z-index: 9600; pointer-events: none; max-width: 310px;
    padding: 7px 10px; border-radius: 9px; font-size: 12px; line-height: 1.4;
    background: var(--glass-strong); border: 1px solid var(--glass-border-hi);
    box-shadow: 0 10px 28px rgba(0,0,0,0.55); display: none;
  }
  .hover-tip .ht-title { font-weight: 600; color: var(--text-main); }
  .hover-tip .ht-meta { font-family: var(--font-mono); font-size: 10.5px; color: var(--accent); margin-top: 2px; }

  /* Subtle custom scrollbars */
  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: rgba(148,163,184,0.28); border-radius: 99px; }
  ::-webkit-scrollbar-thumb:hover { background: rgba(148,163,184,0.48); }

  @media (max-width: 860px) {
    .filters-panel { width: 250px; }
    .inspector { width: calc(100vw - 24px); }
  }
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
(function () {
  'use strict';

  const BOOT = JSON.parse(document.getElementById('boot-config').textContent);
  let RAW = JSON.parse(document.getElementById('graph-data').textContent);

  const canvas = document.getElementById('stage');
  const ctx = canvas.getContext('2d');
  const hoverTip = document.getElementById('hover-tip');

  // UI elements
  const modePill = document.getElementById('mode-pill');
  const searchWrap = document.getElementById('search-wrap');
  const searchInput = document.getElementById('search-input');
  const searchModeEl = document.getElementById('search-mode');
  const searchCountEl = document.getElementById('search-count');
  const searchDropdown = document.getElementById('search-dropdown');
  const filtersPanel = document.getElementById('filters-panel');
  const inspectorEl = document.getElementById('inspector');
  const inspBadges = document.getElementById('insp-badges');
  const inspTitle = document.getElementById('insp-title');
  const inspBody = document.getElementById('insp-body');
  const inspCopyBriefBtn = document.getElementById('insp-copy-brief');
  const timeFromSlider = document.getElementById('time-from-slider');
  const timeSlider = document.getElementById('time-slider');
  const dualRangeFill = document.getElementById('dual-range-fill');
  const dateFromInput = document.getElementById('date-from');
  const dateToInput = document.getElementById('date-to');
  const datePresetBtns = Array.from(document.querySelectorAll('[data-date-preset]'));
  const btnTimeAll = document.getElementById('btn-time-all');
  const timeReadout = document.getElementById('time-readout');
  const btnPlayTime = document.getElementById('btn-play-time');
  const statNodes = document.getElementById('stat-nodes');
  const statEdges = document.getElementById('stat-edges');
  const statFps = document.getElementById('stat-fps');
  const btnRefresh = document.getElementById('btn-refresh');
  const btnSync = document.getElementById('btn-sync');
  const syncToastEl = document.getElementById('sync-toast');
  const tuneSyncSec = document.getElementById('tune-sync-sec');
  const syncEngineBadge = document.getElementById('sync-engine-badge');
  const syncEngineEl = document.getElementById('sync-engine');
  const syncAgyModelRow = document.getElementById('sync-agy-model-row');
  const syncAgyModelEl = document.getElementById('sync-agy-model');
  const syncMaxSumEl = document.getElementById('sync-max-sum');
  const syncScanStoresEl = document.getElementById('sync-scan-stores');
  const btnHop = document.getElementById('btn-hop');
  const btnEntities = document.getElementById('btn-entities');
  const btnTasks = document.getElementById('btn-tasks');
  const btnTags = document.getElementById('btn-tags');
  const btnLabels = document.getElementById('btn-labels');
  const btnMotion = document.getElementById('btn-motion');
  const btnFilters = document.getElementById('btn-filters');
  const btnRecent = document.getElementById('btn-recent');
  const recentPanel = document.getElementById('recent-panel');
  const recentPanelTitleEl = document.getElementById('recent-panel-title');
  const recentListEl = document.getElementById('recent-list');
  const recentCountEl = document.getElementById('recent-count');
  const recentScopeNoteEl = document.getElementById('recent-scope-note');
  const btnJumpLatest = document.getElementById('btn-jump-latest');
  const btnRecentSort = document.getElementById('btn-recent-sort');
  const btnRecentClose = document.getElementById('btn-recent-close');
  const btnOpenItems = document.getElementById('btn-open-items');
  const openItemsCountEl = document.getElementById('open-items-count');
  const btnExportPng = document.getElementById('btn-export-png');
  const btnDockToggle = document.getElementById('btn-dock-toggle');
  const pillDock = document.getElementById('pill-dock');
  const btnPan = document.getElementById('btn-pan');
  const btnFit = document.getElementById('btn-fit');
  const btnMove = document.getElementById('btn-move');
  const projectPillsEl = document.getElementById('project-pills');
  const btnTune = document.getElementById('btn-tune');
  const tunePanel = document.getElementById('tune-panel');
  const btnTuneClose = document.getElementById('btn-tune-close');
  const btnRearrange = document.getElementById('btn-rearrange');
  const btnTuneReset = document.getElementById('btn-tune-reset');
  const tuneSeedBadge = document.getElementById('tune-seed-badge');
  const tuneOrderEl = document.getElementById('tune-order');
  const tuneGeometryEl = document.getElementById('tune-geometry');
  const tuneSpeedEl = document.getElementById('tune-speed');
  const tuneSpreadEl = document.getElementById('tune-spread');
  const tuneSizeEl = document.getElementById('tune-size');
  const tuneGlowEl = document.getElementById('tune-glow');
  const tuneEdgesEl = document.getElementById('tune-edges');
  const tuneSpeedVal = document.getElementById('tune-speed-val');
  const tuneSpreadVal = document.getElementById('tune-spread-val');
  const tuneSizeVal = document.getElementById('tune-size-val');
  const tuneGlowVal = document.getElementById('tune-glow-val');
  const tuneEdgesVal = document.getElementById('tune-edges-val');
  const tuneGlowRow = document.getElementById('tune-glow-row');
  const tuneObsSec = document.getElementById('tune-obsidian-sec');
  const tuneObsBadge = document.getElementById('tune-obs-badge');
  const tuneObsCenterEl = document.getElementById('tune-obs-center');
  const tuneObsRepelEl = document.getElementById('tune-obs-repel');
  const tuneObsDistEl = document.getElementById('tune-obs-dist');
  const tuneObsCenterVal = document.getElementById('tune-obs-center-val');
  const tuneObsRepelVal = document.getElementById('tune-obs-repel-val');
  const tuneObsDistVal = document.getElementById('tune-obs-dist-val');
  const tuneObsOrphansEl = document.getElementById('tune-obs-orphans');
  const btnObsTimelapse = document.getElementById('btn-obs-timelapse');
  const obsCornerBar = document.getElementById('obs-corner-bar');
  const obsPresetBtns = Array.from(document.querySelectorAll('[data-obs-preset]'));
  const btnObsTimelapseHud = document.getElementById('btn-obs-timelapse-hud');
  const btnObsGearHud = document.getElementById('btn-obs-gear-hud');
  const obsLegendEl = document.getElementById('obs-legend');
  const obsGroupByEl = document.getElementById('obs-group-by');
  const obsLegendListEl = document.getElementById('obs-legend-list');
  const btnObsLegClear = document.getElementById('btn-obs-leg-clear');
  const btnObsLegToggle = document.getElementById('btn-obs-leg-toggle');
  const btnDocs = document.getElementById('btn-docs');
  const btnSkinMenu = document.getElementById('btn-skin-menu');
  const popSkin = document.getElementById('pop-skin');
  const lblSkinCur = document.getElementById('lbl-skin-cur');
  const btnLayoutMenu = document.getElementById('btn-layout-menu');
  const popLayout = document.getElementById('pop-layout');
  const lblLayoutCur = document.getElementById('lbl-layout-cur');
  const btnProjMenu = document.getElementById('btn-proj-menu');
  const popProj = document.getElementById('pop-proj');
  const lblProjCur = document.getElementById('lbl-proj-cur');
  const btnViewMenu = document.getElementById('btn-view-menu');
  const popView = document.getElementById('pop-view');
  const quickLayersEl = document.getElementById('quick-layers');
  const bottomHudEl = document.getElementById('bottom-hud');
  const btnTimelineToggle = document.getElementById('btn-timeline-toggle');
  const timePillLbl = document.getElementById('time-pill-lbl');
  const canvasDockEl = document.getElementById('canvas-dock');
  if (btnDocs && BOOT.docsHref) {
    btnDocs.setAttribute('href', BOOT.docsHref);
  }

  // Mode setup
  const isLive = BOOT.mode === 'live';
  if (isLive) {
    modePill.textContent = RAW.mempalace_available ? 'LIVE · MCP' : 'LIVE · SQLITE';
    modePill.title = RAW.mempalace_available ? 'Live loopback server connected to MemPalace MCP' : 'Live loopback server (SQLite only — MemPalace offline)';
    btnRefresh.style.display = 'inline-flex';
    const btnOrbit = document.getElementById('btn-orbit');
    if (btnOrbit) btnOrbit.style.display = 'inline-flex'; // Orbit is served by the live server only
    if (btnSync && BOOT.syncEnabled && BOOT.syncToken) {
      btnSync.style.display = 'inline-flex';
      if (tuneSyncSec) tuneSyncSec.style.display = 'flex';
    }
  } else {
    modePill.textContent = 'OFFLINE';
    modePill.title = 'Self-contained offline snapshot';
    searchModeEl.value = 'local';
    Array.from(searchModeEl.options).forEach(opt => {
      if (opt.value !== 'local') opt.disabled = true;
    });
  }

  const STORAGE_KEY = 'memory_graph_state_v1';
  const VALID_SKINS_SET = new Set(['nebula', 'supermemory', 'blueprint', 'brain', 'astrolabe', 'cyber', 'dendrites', 'obsidian']);
  const VALID_LAYOUTS_SET = new Set(['force3d', 'orbital', 'dendrites', 'dandelion', 'tree', 'timeline', 'radial', 'kg']);
  const VALID_LAYERS_LIST = ['structure', 'decisions', 'kg', 'tunnels', 'similarity'];
  const VALID_KINDS_LIST = ['wing', 'session', 'decision', 'handoff', 'entity', 'outcome', 'task', 'tag'];
  const DEFAULT_KINDS_LIST = ['wing', 'session', 'decision', 'handoff', 'entity', 'outcome', 'task'];

  // Runtime state (preserved across skin & layout switches!)
  let skin = BOOT.defaultSkin || 'nebula';
  let layout = BOOT.defaultLayout || 'force3d';
  let W = window.innerWidth, H = window.innerHeight, dpr = Math.min(2, window.devicePixelRatio || 1);
  let hudTopPx = 148, hudBottomPx = 56;
  let t = 0;
  let motionPaused = false;
  let labelMode = 'auto'; // 'auto' | 'minimal' | 'off' | 'all'
  let hopMode = 0; // 0 = off, 1 = 1-hop, 2 = 2-hop
  let panMode = false; // Left-drag background panning in 3D mode (always active in 2D)
  let spacePressed = false; // Temporary Space+Drag panning
  let moveMode = false; // Interactive arrange / cluster-drag mode
  let openItemsOnly = false;
  let recentOpen = false;
  let recentOpenedByBacklog = false;
  let recentNewestFirst = true;
  let dockCollapsed = true;
  let timelineExpanded = false;
  let timelineUserCollapsed = false;
  let tuneOpen = false;
  let isBooting = true;
  let autoSwitchedLayout = null;
  let prevLayoutBeforeAuto = 'force3d';

  const SKIN_CATALOG = [
    ['nebula', '1. Neural Nebula 3D', 'Nebula 3D', '#38bdf8'],
    ['supermemory', '2. Supermemory Hex', 'Supermemory', '#a78bfa'],
    ['blueprint', '3. 3D Palace Blueprint', 'Blueprint 3D', '#22d3ee'],
    ['brain', '4. Synaptic Brain', 'Synaptic Brain', '#c084fc'],
    ['astrolabe', '5. Luxury Astrolabe', 'Astrolabe', '#f5d08a'],
    ['cyber', '6. Cyber Telemetry', 'Cyber PCB', '#00f5ff'],
    ['dendrites', '7. Neural Dendrites', 'Dendrites', '#2dd4bf'],
    ['obsidian', '8. Obsidian Graph', 'Obsidian', '#7aa2f7'],
  ];
  const LAYOUT_CATALOG = [
    ['force3d', '3D Force Constellation', '3D Force'],
    ['orbital', 'Solar Rings (360°)', 'Solar Rings'],
    ['dendrites', 'Neural Dendrite Web', 'Dendrite Web'],
    ['dandelion', 'Second Brain (d3-force)', 'Second Brain'],
    ['tree', 'Palace Hierarchy Tree', 'Palace Tree'],
    ['timeline', 'Chronological Timeline', 'Timeline'],
    ['radial', 'Radial Ego Focus', 'Radial Ego'],
    ['kg', 'Temporal KG Triples', 'KG Triples'],
  ];

  const DEFAULT_TUNE = Object.freeze({
    speed: 1.0,
    spread: 1.0,
    size: 1.0,
    glow: 1.0,
    edges: 1.0,
    order: 'chrono',
    geometry: 'balanced',
    seed: 0,
    obsStyle: 'charcoal',
    obsGroupBy: 'role',
    obsCenter: 1.0,
    obsRepel: 1.0,
    obsDist: 1.0,
    obsOrphans: true,
  });
  const VALID_TUNE_ORDERS = new Set(['chrono', 'latest', 'weight', 'source', 'kind', 'shuffle']);
  const VALID_TUNE_GEOMS = new Set(['balanced', 'spiral', 'compact']);
  const VALID_OBS_STYLES = new Set(['midnight', 'charcoal', 'project']);
  const VALID_OBS_GROUPBY = new Set(['role', 'project', 'source', 'status']);
  const tuneState = { ...DEFAULT_TUNE };
  const DEFAULT_SYNC_PREFS = Object.freeze({
    syncPrefsVersion: 2,
    summarizer: 'auto',
    agyModel: 'gemini-4-hydrogen-medium',
    geminiModel: 'gemini-flash-lite-latest',
    scanStores: true,
    perProject: 2,
    maxSummarize: 5,
  });
  const VALID_SYNC_ENGINES = new Set(['auto', 'agy', 'gemini-api', 'none']);
  const MAX_SUMMARIZE_CHOICES = [3, 5, 10, 20]; // must match the <option>s of #sync-max-sum
  const VALID_AGY_MODELS = new Set(['gemini-4-hydrogen-low', 'gemini-4-hydrogen-medium', 'gemini-4-hydrogen-high']);
  const syncPrefs = { ...DEFAULT_SYNC_PREFS };

  // Camera state (preserved across skin switches!)
  let rotY = 0.35, rotX = 0.22, targetRotY = 0.35, targetRotX = 0.22;
  let panX = 0, panY = 0, targetPanX = 0, targetPanY = 0;
  let zoom = 1.0, targetZoom = 1.0;

  // Interaction state
  let dragging = false, panDragging = false, lastX = 0, lastY = 0, moved = false;
  let draggedGroup = null; // { anchorNode, members: Node[], wingName: string|null }
  const userOffsets = new Map(); // layoutName -> Map(nodeId -> {dx, dy, dz})
  let diveHistory = []; // { prevWings: Set, panX, panY, zoom, rotX, rotY }
  let hovered = null;
  let hoveredEdge = null;
  let selected = null;
  let obsHoverGroup = null;
  let obsPinnedGroup = null;
  let obsLegendCollapsed = false;
  let obsLegendSig = '';
  let egoCenterId = null;
  let searchMatchMap = new Map(); // nodeId -> score
  let pulses = []; // { x, y, r, maxR, alpha, color }
  let activated = new Map(); // nodeId -> 0..1

  // Command search dropdown state
  let dropdownItems = []; // [{ node, score, snippet, viaSemantic, hiddenByFilter }]
  let dropdownActiveIdx = -1;
  let searchDebounceTimer = null;
  let searchReqSeq = 0;
  let searchAbortCtrl = null;
  let transcriptReqSeq = 0;
  let transcriptAbortCtrl = null;
  let refreshInFlight = false;
  let saveTimer = null;

  // Timeline state
  let datesList = [];
  let timelineStart = null; // null = from beginning; 'YYYY-MM-DD' = inclusive start date
  let timelineCutoff = null; // null = up to latest; 'YYYY-MM-DD' = inclusive end date
  let activeDatePreset = null; // null | 7 | 30 | 90
  let timelinePlaying = false;
  let timelineTimer = 0;
  let dateLayoutRaf = 0; // pending rAF that rebuilds the layout after a date change
  let dateLayoutFitPending = false;

  // Filter state (Option A default: 100% real vault data; auto-extracted Concept Tags are opt-in via Tags: On)
  const filterState = {
    layers: new Set(VALID_LAYERS_LIST),
    kinds: new Set(DEFAULT_KINDS_LIST),
    wings: new Set(),
    sources: new Set(),
    statuses: new Set(['indexed', 'partial', 'needs_export', 'awaiting_summary']),
  };

  // Working graph arrays
  let NODES = [];
  let EDGES = [];
  let BY_ID = new Map();
  let ADJ = new Map();
  let BASE_ADJ = new Map();
  let WING_META = new Map();
  let WING_OPEN_SESSIONS = new Map();
  let WING_DATED_NODES = new Map();
  let LAYOUT_GUIDES = { lanes: [], ticks: [], rings: [], pads: [], padByWing: new Map(), orbits: [] };

  // Pre-rendered offscreen soft glow sprite cache (eliminates per-frame createRadialGradient & shadowBlur lag + whitewash glare)
  const GLOW_SPRITE_CACHE = new Map();
  function parseHexRgb(hex) {
    // A zero channel is valid (#ff0000, #000): only an unparseable value falls back to the default sky blue.
    const FALLBACK = [56, 189, 248];
    const clean = String(hex || '').trim().replace(/^#/, '');
    let parts = null;
    if (clean.length === 3) parts = [clean[0] + clean[0], clean[1] + clean[1], clean[2] + clean[2]];
    else if (clean.length >= 6) parts = [clean.slice(0, 2), clean.slice(2, 4), clean.slice(4, 6)];
    if (!parts) return FALLBACK.slice();
    const rgb = parts.map((p) => parseInt(p, 16));
    return rgb.every((v) => Number.isFinite(v)) ? rgb : FALLBACK.slice();
  }

  function getGlowSprite(col, coreWhiteMix) {
    const mix = coreWhiteMix !== undefined ? coreWhiteMix : 0.42;
    const key = String(col || '#38bdf8') + '|' + mix.toFixed(2);
    let spr = GLOW_SPRITE_CACHE.get(key);
    if (spr) return spr;
    const sz = 64, half = 32;
    const cv = document.createElement('canvas');
    cv.width = sz; cv.height = sz;
    const sc = cv.getContext('2d');
    const [r, g, b] = parseHexRgb(col);
    const cr = Math.round(r + (255 - r) * mix);
    const cg = Math.round(g + (255 - g) * mix);
    const cb = Math.round(b + (255 - b) * mix);
    const grd = sc.createRadialGradient(half, half, 1.0, half, half, half - 1);
    grd.addColorStop(0.0, `rgba(${cr},${cg},${cb},0.80)`);
    grd.addColorStop(0.26, `rgba(${r},${g},${b},0.42)`);
    grd.addColorStop(0.60, `rgba(${r},${g},${b},0.12)`);
    grd.addColorStop(1.0, `rgba(${r},${g},${b},0)`);
    sc.fillStyle = grd;
    sc.fillRect(0, 0, sz, sz);
    GLOW_SPRITE_CACHE.set(key, cv);
    return cv;
  }

  const DOT_PATTERN_CACHE = new Map();
  function getDotGridPattern(step, radius, color) {
    const key = `${step}|${radius}|${color}`;
    if (DOT_PATTERN_CACHE.has(key)) return DOT_PATTERN_CACHE.get(key);
    const tile = document.createElement('canvas');
    tile.width = step;
    tile.height = step;
    const tc = tile.getContext('2d');
    tc.fillStyle = color;
    tc.beginPath();
    tc.arc(step * 0.5, step * 0.5, radius, 0, Math.PI * 2);
    tc.fill();
    const pat = ctx.createPattern(tile, 'repeat');
    if (pat) DOT_PATTERN_CACHE.set(key, pat);
    return pat;
  }

  // Ambient screen-space stars (R2 low-discrepancy distribution — zero twin-pair artifacts & zero fake world-space node dots)
  const STARS = Array.from({ length: 110 }, (_, i) => ({
    u: ((i + 1) * 0.7548776662466927) % 1,
    v: ((i + 1) * 0.5698402909980532) % 1,
    r: 0.55 + (i % 3) * 0.28,
    phase: i * 0.87,
  }));

  // Procedural 3D Dual-Hemisphere Cerebral Cortex Contour Ribbons + Corpus Callosum Bridge (for 4. Synaptic Brain)
  const BRAIN_RIBBONS = (() => {
    const ribbons = [];
    const cortexPoint = (hemi, u, v) => {
      const phi = (0.06 + u * 0.88) * Math.PI; // anterior (+z) -> posterior (-z)
      const sinP = Math.sin(phi);
      const cosP = Math.cos(phi);
      const theta = v * Math.PI; // 0 = dorsal medial fissure -> PI/2 = lateral wall -> PI = ventral medial base
      const latProfile = Math.sin(theta);
      const tempMask = Math.exp(-Math.pow((u - 0.44) / 0.22, 2)) * Math.max(0, Math.sin((v - 0.35) * Math.PI));
      const gyri = 8.5 * Math.sin(u * 20.0 + v * 10.5 + (hemi > 0 ? 0.7 : 0)) * Math.cos(v * 14.0 - u * 8.5) * sinP;
      const fissure = 34 + (1 - latProfile) * 12;
      const width = (204 * Math.pow(sinP, 0.78) + tempMask * 36 + gyri) * latProfile;
      const x = hemi * (fissure + Math.max(4, width));
      const dorsalArch = -Math.cos(theta) * (theta < Math.PI * 0.55 ? 166 : 96) * Math.pow(sinP, 0.74);
      const temporalDrop = tempMask * 38 - (u > 0.72 ? (u - 0.72) * 52 : 0);
      const y = dorsalArch + temporalDrop - 12 + gyri * 0.45;
      const z = cosP * 206 + gyri * 0.5;
      return { x, y, z };
    };
    [-1, 1].forEach(hemi => {
      for (let li = 0; li < 9; li++) {
        const v = 0.06 + (li / 8) * 0.88;
        const pts = [];
        for (let s = 0; s <= 28; s++) pts.push(cortexPoint(hemi, s / 28, v));
        ribbons.push({ hemi, kind: (li === 0 || li === 4) ? 'rim' : 'long', pts });
      }
      for (let ci = 0; ci < 7; ci++) {
        const u = 0.11 + (ci / 6) * 0.78;
        const pts = [];
        for (let s = 0; s <= 18; s++) pts.push(cortexPoint(hemi, u, s / 18));
        ribbons.push({ hemi, kind: 'coronal', pts });
      }
    });
    for (let bi = 0; bi < 6; bi++) {
      const z = -74 + (bi / 5) * 148;
      const pts = [];
      for (let s = 0; s <= 12; s++) {
        const f = (s / 12) * 2 - 1;
        pts.push({
          x: f * 76,
          y: -14 - (1 - f * f) * 30,
          z: z + (1 - f * f) * 10,
        });
      }
      ribbons.push({ hemi: 0, kind: 'callosum', pts });
    }
    return ribbons;
  })();

  function escHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  function hashNum(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return (h >>> 0) / 4294967295;
  }

  function hasOpenItems(n) {
    return Boolean(n && Array.isArray(n.open_items) && n.open_items.length > 0);
  }

  function normalizeBilingual(str) {
    return String(str || '')
      .toLowerCase()
      .replace(/[\u064B-\u065F\u0670\u0640]/g, '')
      .replace(/[\u0622\u0623\u0625\u0671]/g, '\u0627')
      .replace(/\u0629/g, '\u0647');
  }

  const BILINGUAL_STOPWORDS = new Set([
    // Arabic stopwords (normalized forms)
    'المطلوب', 'المنفذ', 'المؤكد', 'الموكد', 'علي', 'الي', 'هذا', 'هذه', 'التي', 'الذي',
    'الذين', 'اللاتي', 'كان', 'كانت', 'يكون', 'تكون', 'بعد', 'قبل', 'حيث', 'كما', 'بين',
    'غير', 'عند', 'ذلك', 'تلك', 'لكن', 'بعض', 'حول', 'خلال', 'ضمن', 'عبر', 'ايضا', 'هنا',
    'هناك', 'فقط', 'حتى', 'حتي', 'منذ', 'نحو', 'ضد', 'وفق', 'عليها', 'عليه', 'فيها', 'فيه',
    'منها', 'منه', 'لها', 'لهم', 'بها', 'اليها', 'التى', 'الذى',
    // English stopwords
    'the', 'and', 'for', 'with', 'from', 'that', 'this', 'session', 'sessions',
    'are', 'was', 'were', 'has', 'have', 'had', 'not', 'but', 'can', 'will', 'all',
    'into', 'out', 'then', 'when', 'where', 'which', 'what', 'how', 'its', 'their',
    'there', 'here', 'also', 'only', 'more', 'some', 'such', 'than', 'been', 'being',
    'about', 'would', 'could', 'should', 'after', 'before', 'while', 'under', 'over',
    'between', 'through', 'each', 'other', 'using', 'used', 'use', 'you', 'your',
  ].map(normalizeBilingual));

  function tokenizeBilingual(text) {
    const raw = String(text || '').match(/[A-Za-z0-9]{3,}|[\u0621-\u064A\u064B-\u065F\u0670\u0671\u0640]{3,}/g);
    if (!raw) return [];
    const tokens = [];
    for (let i = 0; i < raw.length; i++) {
      const disp = raw[i].replace(/[\u064B-\u065F\u0670\u0640]/g, '');
      const norm = normalizeBilingual(disp);
      if (norm.length < 3 || /^\d+$/.test(norm) || BILINGUAL_STOPWORDS.has(norm)) continue;
      tokens.push({ norm, disp: /[a-z]/i.test(disp) ? disp.toLowerCase() : disp });
    }
    return tokens;
  }

  function buildSimilarityEdges(nodes) {
    const docs = [];
    const df = new Map();
    const displayTerm = new Map();

    nodes.forEach(n => {
      if (n.kind !== 'session') return;
      const parts = [n.title, n.summary];
      if (Array.isArray(n.outcomes)) parts.push(n.outcomes.join(' '));
      if (Array.isArray(n.open_items)) parts.push(n.open_items.join(' '));
      if (Array.isArray(n.decisions)) {
        n.decisions.forEach(d => {
          if (d && d.decision) parts.push(d.decision);
          if (d && d.reason) parts.push(d.reason);
        });
      }
      const combined = parts.filter(Boolean).join(' ').trim();
      if (combined.length < 10) return;
      const toks = tokenizeBilingual(combined);
      if (toks.length < 2) return;
      const tf = new Map();
      toks.forEach(({ norm, disp }) => {
        tf.set(norm, (tf.get(norm) || 0) + 1);
        if (!displayTerm.has(norm)) displayTerm.set(norm, disp);
      });
      tf.forEach((_cnt, term) => df.set(term, (df.get(term) || 0) + 1));
      docs.push({ node: n, tf });
    });

    const N = docs.length;
    if (N < 2) return [];

    const idf = new Map();
    df.forEach((cnt, term) => {
      idf.set(term, Math.log((N + 1) / (cnt + 1)) + 1);
    });

    const vectors = docs.map(({ node, tf }) => {
      const vec = new Map();
      let sq = 0;
      tf.forEach((cnt, term) => {
        const w = (1 + Math.log(cnt)) * (idf.get(term) || 1);
        vec.set(term, w);
        sq += w * w;
      });
      const norm = Math.sqrt(sq) || 1;
      vec.forEach((w, term) => vec.set(term, w / norm));
      return { node, vec };
    });

    const candidates = [];
    for (let i = 0; i < vectors.length; i++) {
      const A = vectors[i];
      for (let j = i + 1; j < vectors.length; j++) {
        const B = vectors[j];
        if (A.node.source_session_id && B.node.source_session_id && A.node.source_session_id === B.node.source_session_id) {
          continue;
        }
        const [smaller, larger] = A.vec.size <= B.vec.size ? [A.vec, B.vec] : [B.vec, A.vec];
        let cos = 0;
        const shared = [];
        smaller.forEach((wa, term) => {
          const wb = larger.get(term);
          if (wb !== undefined) {
            const contrib = wa * wb;
            cos += contrib;
            shared.push({ term, contrib });
          }
        });
        if (cos <= 0 || shared.length === 0) continue;
        const crossWing = Boolean(A.node.wing && B.node.wing && A.node.wing !== B.node.wing);
        const score = Math.min(1.0, cos + (crossWing ? 0.04 : 0));
        if (score >= 0.26) {
          shared.sort((x, y) => (y.contrib - x.contrib) || x.term.localeCompare(y.term));
          const sharedTerms = shared.slice(0, 3).map(s => displayTerm.get(s.term) || s.term);
          candidates.push({ a: A.node, b: B.node, score, cos, crossWing, sharedTerms });
        }
      }
    }

    candidates.sort((x, y) =>
      (y.score - x.score) ||
      (y.cos - x.cos) ||
      x.a.id.localeCompare(y.a.id) ||
      x.b.id.localeCompare(y.b.id)
    );

    const deg = new Map();
    const simEdges = [];
    for (let i = 0; i < candidates.length; i++) {
      const c = candidates[i];
      const da = deg.get(c.a.id) || 0;
      const db = deg.get(c.b.id) || 0;
      if (da >= 2 || db >= 2) continue;
      deg.set(c.a.id, da + 1);
      deg.set(c.b.id, db + 1);
      const pct = Math.round(c.score * 100);
      simEdges.push({
        id: 'e:sim:' + c.a.id + ':' + c.b.id,
        source: c.a.id,
        target: c.b.id,
        layer: 'similarity',
        relation: 'semantic_similarity',
        similarity: Number(c.score.toFixed(2)),
        sharedTerms: c.sharedTerms,
        crossWing: c.crossWing,
        label: '≈ ' + pct + '% (' + c.sharedTerms.slice(0, 2).join(', ') + ')',
        speed: 0.22 + (simEdges.length % 5) * 0.07,
        offset: (simEdges.length * 0.17) % 1,
      });
      if (simEdges.length >= 45) break;
    }
    return simEdges;
  }

  function initGraphData(payload, preserveFilters) {
    const prevWingNames = new Set(((RAW && RAW.wings) || []).map(w => w && w.wing));
    const prevSourceNames = new Set((RAW && RAW.sources) || []);
    RAW = payload;
    WING_META = new Map();
    (RAW.wings || []).forEach(w => WING_META.set(w.wing, w));

    const prevPos = new Map(NODES.map(n => [n.id, { x: n.x, y: n.y, z: n.z, _obsReady: Boolean(n._obsReady) }]));
    const wingIdByName = new Map();
    (RAW.wings || []).forEach(w => {
      if (w && w.wing) {
        wingIdByName.set(String(w.wing).trim().toLowerCase(), 'wing:' + w.wing);
        wingIdByName.set(normalizeBilingual(w.wing), 'wing:' + w.wing);
      }
    });
    const aliasToWingId = new Map();
    const wingExtraTriples = new Map();
    const rawFilteredNodes = [];
    (RAW.nodes || []).forEach(n => {
      if (n.kind === 'entity') {
        const rawName = String(n.title || n.label || '').trim();
        const matchWingId = wingIdByName.get(rawName.toLowerCase()) || wingIdByName.get(normalizeBilingual(rawName));
        if (matchWingId) {
          aliasToWingId.set(n.id, matchWingId);
          if (Array.isArray(n.triples) && n.triples.length) {
            const list = wingExtraTriples.get(matchWingId) || [];
            n.triples.forEach(tr => list.push(tr));
            wingExtraTriples.set(matchWingId, list);
          }
          return;
        }
      }
      rawFilteredNodes.push(n);
    });

    NODES = rawFilteredNodes.map((n, idx) => {
      const old = prevPos.get(n.id);
      const wm = WING_META.get(n.wing) || { color: '#38bdf8', gold: '#f5d08a', neon: '#00f5ff', idx: 0 };
      const extraTr = n.kind === 'wing' ? wingExtraTriples.get(n.id) : null;
      const canvasLbl = n.kind === 'handoff'
        ? ('Handoff' + (n.wing ? ' · ' + n.wing : ''))
        : n.label;
      return {
        ...n,
        ...(extraTr ? { triples: [...(Array.isArray(n.triples) ? n.triples : []), ...extraTr] } : {}),
        _canvasLabel: canvasLbl,
        idx,
        hue: n.color || wm.color || '#38bdf8',
        gold: n.gold || wm.gold || '#f5d08a',
        neon: n.neon || wm.neon || '#00f5ff',
        x: old ? old.x : 0, y: old ? old.y : 0, z: old ? old.z : 0,
        tx: 0, ty: 0, tz: 0,
        px: 0, py: 0, pz: 0, scale: 1,
        _obsReady: old ? old._obsReady : false,
      };
    });

    const seenBaseEdges = new Set();
    EDGES = [];
    (RAW.edges || []).forEach((e, i) => {
      const src = aliasToWingId.get(e.source) || e.source;
      const tgt = aliasToWingId.get(e.target) || e.target;
      if (src === tgt) return;
      const sig = `${src}|${tgt}|${e.layer || ''}|${e.predicate || e.relation || ''}|${e.valid_to || ''}`;
      if (seenBaseEdges.has(sig)) return;
      seenBaseEdges.add(sig);
      EDGES.push({
        ...e,
        source: src,
        target: tgt,
        speed: 0.22 + (i % 5) * 0.07,
        offset: (i * 0.17) % 1,
      });
    });

    // Client-side Atomic Vault Expansion (Outcomes, Open Tasks, and Bilingual Concept Tags):
    // Keeps RAW counts & other 7 layouts at exact base count, while unlocking ~425-460 nodes in Second Brain!
    const shortLeafLabel = (txt, maxLen) => {
      const clean = String(txt || '').replace(/\s+/g, ' ').trim();
      return clean.length > maxLen ? clean.slice(0, maxLen - 1) + '…' : clean;
    };
    const existingEntityNorms = new Set(
      NODES.filter(n => n.kind === 'entity').map(n => normalizeBilingual(n.label || n.title || ''))
    );
    const seenTagNorms = new Set();
    let leafIdx = NODES.length;
    let synthTagCount = 0;

    const baseSessions = NODES.filter(n => n.kind === 'session');
    baseSessions.forEach(s => {
      const wm = WING_META.get(s.wing) || { color: '#38bdf8', gold: '#f5d08a', neon: '#00f5ff', idx: 0 };
      const parentLabel = s.title || s.label || s.id;
      const oldLeaf = id => prevPos.get(id);

      if (Array.isArray(s.outcomes)) {
        s.outcomes.forEach((oText, oi) => {
          const clean = String(oText || '').trim();
          if (!clean) return;
          const oid = 'outcome:' + s.id + ':' + oi;
          const old = oldLeaf(oid);
          NODES.push({
            id: oid,
            kind: 'outcome',
            wing: s.wing,
            source: s.source,
            date: s.date,
            started_at: s.started_at,
            last_activity_at: s.last_activity_at,
            session_key: s.session_key,
            title: clean,
            label: shortLeafLabel(clean, 44),
            summary: 'Outcome from session: ' + parentLabel + '\n\n' + clean,
            _parentSessionId: s.id,
            _atomicLeaf: true,
            idx: leafIdx++,
            hue: wm.color || '#38bdf8',
            gold: wm.gold || '#f5d08a',
            neon: wm.neon || '#00f5ff',
            x: old ? old.x : 0, y: old ? old.y : 0, z: old ? old.z : 0,
            tx: 0, ty: 0, tz: 0, px: 0, py: 0, pz: 0, scale: 1,
            _obsReady: old ? old._obsReady : false,
          });
          EDGES.push({
            id: 'e:out:' + s.id + ':' + oi,
            source: s.id,
            target: oid,
            layer: 'structure',
            relation: 'produced_outcome',
            speed: 0.24 + (oi % 4) * 0.06,
            offset: (leafIdx * 0.13) % 1,
          });
        });
      }

      if (Array.isArray(s.open_items)) {
        s.open_items.forEach((tText, ti) => {
          const clean = String(tText || '').trim();
          if (!clean) return;
          const tid = 'task:' + s.id + ':' + ti;
          const old = oldLeaf(tid);
          NODES.push({
            id: tid,
            kind: 'task',
            wing: s.wing,
            source: s.source,
            date: s.date,
            started_at: s.started_at,
            last_activity_at: s.last_activity_at,
            session_key: s.session_key,
            title: clean,
            label: shortLeafLabel(clean, 44),
            summary: 'Open item from session: ' + parentLabel + '\n\n' + clean,
            _parentSessionId: s.id,
            _atomicLeaf: true,
            idx: leafIdx++,
            hue: wm.color || '#38bdf8',
            gold: wm.gold || '#f5d08a',
            neon: wm.neon || '#00f5ff',
            x: old ? old.x : 0, y: old ? old.y : 0, z: old ? old.z : 0,
            tx: 0, ty: 0, tz: 0, px: 0, py: 0, pz: 0, scale: 1,
            _obsReady: old ? old._obsReady : false,
          });
          EDGES.push({
            id: 'e:tsk:' + s.id + ':' + ti,
            source: s.id,
            target: tid,
            layer: 'structure',
            relation: 'open_task',
            speed: 0.24 + (ti % 4) * 0.06,
            offset: (leafIdx * 0.19) % 1,
          });
        });
      }

      if (synthTagCount < 170) {
        const extraTxt = [
          s.title || '',
          s.summary || '',
          ...(Array.isArray(s.outcomes) ? s.outcomes : []),
          ...(Array.isArray(s.open_items) ? s.open_items : []),
        ].join(' ');
        const toks = tokenizeBilingual(extraTxt);
        let perSessionAdded = 0;
        for (let k = 0; k < toks.length; k++) {
          const tk = toks[k];
          if (tk.norm.length < 4 || existingEntityNorms.has(tk.norm) || seenTagNorms.has(tk.norm)) continue;
          seenTagNorms.add(tk.norm);
          const gid = 'tag:' + encodeURIComponent(tk.norm);
          const old = oldLeaf(gid);
          // Every tag stays linked to the session it came from: no synthetic "orphan" tags.
          NODES.push({
            id: gid,
            kind: 'tag',
            wing: s.wing,
            source: s.source,
            date: s.date,
            started_at: s.started_at,
            last_activity_at: s.last_activity_at,
            session_key: s.session_key,
            title: '#' + tk.disp,
            label: '#' + tk.disp,
            summary: 'Concept tag extracted from session: ' + parentLabel + (s.summary ? '\n\n' + shortLeafLabel(s.summary, 280) : ''),
            _parentSessionId: s.id,
            _atomicLeaf: true,
            idx: leafIdx++,
            hue: wm.color || '#38bdf8',
            gold: wm.gold || '#f5d08a',
            neon: wm.neon || '#00f5ff',
            x: old ? old.x : 0, y: old ? old.y : 0, z: old ? old.z : 0,
            tx: 0, ty: 0, tz: 0, px: 0, py: 0, pz: 0, scale: 1,
            _obsReady: old ? old._obsReady : false,
          });
          EDGES.push({
            id: 'e:tag:' + s.id + ':' + synthTagCount,
            source: s.id,
            target: gid,
            layer: 'structure',
            relation: 'vault_tag',
            speed: 0.22 + (synthTagCount % 5) * 0.05,
            offset: (leafIdx * 0.11) % 1,
          });
          synthTagCount++;
          perSessionAdded++;
          if (perSessionAdded >= 5 || synthTagCount >= 170) break;
        }
      }
    });

    BY_ID = new Map(NODES.map(n => [n.id, n]));

    // Annotate summary decision parent sessions, open-task index & wing dated-node index
    WING_OPEN_SESSIONS = new Map();
    WING_DATED_NODES = new Map();
    let totalOpenSessions = 0;
    let totalOpenTasks = 0;
    NODES.forEach(n => {
      if (!n._atomicLeaf && n.kind !== 'wing' && n.wing) {
        const wList = WING_DATED_NODES.get(n.wing) || [];
        wList.push(n);
        WING_DATED_NODES.set(n.wing, wList);
      }
      if (n.kind === 'session' && hasOpenItems(n)) {
        totalOpenSessions++;
        totalOpenTasks += n.open_items.length;
        const list = WING_OPEN_SESSIONS.get(n.wing) || [];
        list.push(n);
        WING_OPEN_SESSIONS.set(n.wing, list);
      }
    });
    if (openItemsCountEl) {
      openItemsCountEl.textContent = String(totalOpenTasks);
    }
    if (btnOpenItems) {
      btnOpenItems.title = `${totalOpenTasks} unfinished tasks across ${totalOpenSessions} sessions — click to filter graph & open readable task backlog`;
    }

    EDGES.forEach(e => {
      if (e.layer === 'decisions') {
        const tgt = BY_ID.get(e.target);
        if (tgt) tgt._parentSessionId = e.source;
      }
    });

    // Synthesize client-side bilingual semantic similarity layer
    const simEdges = buildSimilarityEdges(NODES);
    simEdges.forEach(se => EDGES.push(se));

    ADJ = new Map(NODES.map(n => [n.id, []]));
    BASE_ADJ = new Map(NODES.filter(n => !n._atomicLeaf).map(n => [n.id, []]));
    EDGES.forEach(e => {
      if (ADJ.has(e.source) && ADJ.has(e.target)) {
        ADJ.get(e.source).push({ neighbor: e.target, edge: e, dir: 'out' });
        ADJ.get(e.target).push({ neighbor: e.source, edge: e, dir: 'in' });
      }
      if (BASE_ADJ.has(e.source) && BASE_ADJ.has(e.target)) {
        BASE_ADJ.get(e.source).push({ neighbor: e.target, edge: e, dir: 'out' });
        BASE_ADJ.get(e.target).push({ neighbor: e.source, edge: e, dir: 'in' });
      }
    });

    if (!preserveFilters || filterState.wings.size === 0) {
      filterState.wings = new Set((RAW.wings || []).map(w => w.wing));
      filterState.sources = new Set(RAW.sources || ['antigravity', 'antigravity-ide', 'antigravity-cli', 'codex', 'claude']);
    } else {
      // Projects and sources that first appear in this reload (e.g. after Sync) start visible, not silently filtered out.
      (RAW.wings || []).forEach(w => { if (w && w.wing && !prevWingNames.has(w.wing)) filterState.wings.add(w.wing); });
      (RAW.sources || []).forEach(s => { if (s && !prevSourceNames.has(s)) filterState.sources.add(s); });
    }

    datesList = (RAW.date_range && RAW.date_range.dates) ? RAW.date_range.dates : [];
    const maxDateIdx = Math.max(0, datesList.length - 1);
    if (timeFromSlider) {
      timeFromSlider.min = 0;
      timeFromSlider.max = maxDateIdx;
      timeFromSlider.disabled = datesList.length === 0;
    }
    timeSlider.min = 0;
    timeSlider.max = maxDateIdx;
    timeSlider.disabled = datesList.length === 0;
    if (dateFromInput) {
      dateFromInput.min = datesList.length ? datesList[0] : '';
      dateFromInput.max = datesList.length ? datesList[maxDateIdx] : '';
    }
    if (dateToInput) {
      dateToInput.min = datesList.length ? datesList[0] : '';
      dateToInput.max = datesList.length ? datesList[maxDateIdx] : '';
    }
    if (!preserveFilters) {
      timelineStart = null;
      timelineCutoff = null;
      activeDatePreset = null;
    }
    syncDateControlsUI();

    if (!egoCenterId || !BY_ID.has(egoCenterId)) {
      egoCenterId = BY_ID.has('wing:memory') ? 'wing:memory' : (NODES[0] ? NODES[0].id : null);
    }
    if (selected && BY_ID.has(selected.id)) {
      selected = BY_ID.get(selected.id);
    } else {
      selected = null;
      inspectorEl.classList.add('closed');
      if (inspCopyBriefBtn) inspCopyBriefBtn.disabled = true;
    }

    obsidianSimForceFresh = true;
    obsLegendSig = '';
    buildFilterUI();
    buildProjectPills();
    syncEntitiesBtn();
    syncTasksBtn();
    syncLabelsBtn();
    computeLayoutTargets(true);
  }

  function getOffsetMap() {
    if (!userOffsets.has(layout)) userOffsets.set(layout, new Map());
    return userOffsets.get(layout);
  }

  function getNodeOffset(id) {
    const m = userOffsets.get(layout);
    return (m && m.get(id)) || { dx: 0, dy: 0, dz: 0 };
  }

  function addNodeOffset(id, ddx, ddy, ddz) {
    const m = getOffsetMap();
    const cur = m.get(id) || { dx: 0, dy: 0, dz: 0 };
    cur.dx += ddx; cur.dy += ddy; cur.dz += ddz;
    m.set(id, cur);
  }

  function buildProjectPills() {
    const wings = RAW.wings || [];
    const allSelected = wings.length > 0 && wings.every(w => filterState.wings.has(w.wing));
    const chips = [
      `<span class="pill-lbl">Project</span>`,
      `<button class="proj-chip ${allSelected ? 'active' : ''}" data-proj="__all__" title="Show all projects">All <span class="chip-cnt">${wings.length}</span></button>`,
      ...wings.map(w => {
        const isOn = filterState.wings.has(w.wing);
        const isSolo = !allSelected && isOn && filterState.wings.size === 1;
        const cls = isSolo ? 'active' : (!allSelected && !isOn ? 'dimmed' : (isOn && !allSelected ? 'active' : ''));
        return `<button class="proj-chip ${cls}" data-proj="${escHtml(w.wing)}" title="Click to solo ${escHtml(w.wing)} · Shift/Ctrl+Click to multi-select">
          <span class="swatch" style="background:${w.color}"></span>${escHtml(w.wing)}
          <span class="chip-cnt">${w.stats ? w.stats.sessions : 0}</span></button>`;
      }),
    ];
    projectPillsEl.innerHTML = chips.join('');
    projectPillsEl.querySelectorAll('.proj-chip').forEach(btn => {
      btn.addEventListener('click', ev => {
        const val = btn.dataset.proj;
        const allWings = (RAW.wings || []).map(w => w.wing);
        if (val === '__all__') {
          filterState.wings = new Set(allWings);
        } else if (ev.shiftKey || ev.ctrlKey || ev.metaKey) {
          if (filterState.wings.has(val) && filterState.wings.size > 1) filterState.wings.delete(val);
          else filterState.wings.add(val);
        } else {
          // Single click: solo this project (or restore all if already solo'd)
          if (filterState.wings.size === 1 && filterState.wings.has(val)) {
            filterState.wings = new Set(allWings);
          } else {
            filterState.wings = new Set([val]);
          }
        }
        buildProjectPills();
        buildFilterUI();
        computeLayoutTargets(false);
        fitVisibleCamera();
        if (filterState.wings.size === 1) {
          const soloWing = Array.from(filterState.wings)[0];
          const wNode = BY_ID.get('wing:' + soloWing);
          if (wNode) firePulse(wNode);
        }
        if (recentOpen) renderRecentPanel();
        scheduleSaveState();
      });
    });
    syncTopMenus();
    syncHudBounds();
  }

  function buildFilterUI() {
    const layersMeta = [
      ['structure', 'Structure (Wing → Items)', '#38bdf8'],
      ['decisions', 'Summary Decisions', '#f59e0b'],
      ['kg', 'Temporal KG Triples', '#34d399'],
      ['tunnels', 'Tunnels & Bridges', '#c084fc'],
      ['similarity', 'Semantic Links', '#a78bfa'],
    ];
    const edgeCnt = { ...((RAW.counts && RAW.counts.edges_by_layer) || {}) };
    edgeCnt.similarity = EDGES.filter(e => e.layer === 'similarity').length;
    const renderLayerRows = () => layersMeta.map(([id, lbl, col]) => `
      <div class="flt-item">
        <label><input type="checkbox" data-flt="layer" value="${id}" ${filterState.layers.has(id) ? 'checked' : ''} />
        <span class="swatch" style="background:${col}"></span><span class="flt-name">${lbl}</span></label>
        <span class="flt-cnt">${edgeCnt[id] || 0}</span>
      </div>`).join('');
    document.getElementById('flt-layers').innerHTML = renderLayerRows();
    if (quickLayersEl) quickLayersEl.innerHTML = renderLayerRows();

    const kindsMeta = [
      ['wing', 'Project Wing', '#38bdf8'],
      ['session', 'Session', '#94a3b8'],
      ['decision', 'Decision', '#f59e0b'],
      ['handoff', 'Handoff', '#34d399'],
      ['entity', 'KG Entity', '#f472b6'],
      ['task', 'Open Tasks', '#f6c177'],
      ...(isAtomicAllowed() ? [
        ['outcome', 'Outcome (2nd Brain)', '#8bd5ca'],
        ['tag', 'Tag / Stub (2nd Brain)', '#8c97b3'],
      ] : []),
    ];
    const kindCnt = {};
    NODES.forEach(n => { kindCnt[n.kind] = (kindCnt[n.kind] || 0) + 1; });
    document.getElementById('flt-kinds').innerHTML = kindsMeta.map(([id, lbl, col]) => `
      <div class="flt-item">
        <label><input type="checkbox" data-flt="kind" value="${id}" ${filterState.kinds.has(id) ? 'checked' : ''} />
        <span class="swatch" style="background:${col}"></span><span class="flt-name">${lbl}</span></label>
        <span class="flt-cnt">${kindCnt[id] || 0}</span>
      </div>`).join('');

    document.getElementById('flt-wings').innerHTML = (RAW.wings || []).map(w => `
      <div class="flt-item">
        <label><input type="checkbox" data-flt="wing" value="${escHtml(w.wing)}" ${filterState.wings.has(w.wing) ? 'checked' : ''} />
        <span class="swatch" style="background:${w.color}"></span><span class="flt-name">${escHtml(w.wing)}</span></label>
        <span class="flt-cnt">${w.stats ? w.stats.sessions : 0}</span>
      </div>`).join('');

    const allSources = RAW.sources && RAW.sources.length ? RAW.sources : ['antigravity', 'antigravity-ide', 'antigravity-cli', 'codex', 'claude'];
    const srcCounts = {};
    NODES.filter(n => n.kind === 'session').forEach(n => { srcCounts[n.source] = (srcCounts[n.source] || 0) + 1; });
    document.getElementById('flt-sources').innerHTML = allSources.map(s => `
      <div class="flt-item">
        <label><input type="checkbox" data-flt="source" value="${escHtml(s)}" ${filterState.sources.has(s) ? 'checked' : ''} />
        <span class="flt-name">${escHtml(s)}</span></label>
        <span class="flt-cnt">${srcCounts[s] || 0}</span>
      </div>`).join('');

    const statusMeta = [
      ['indexed', 'Indexed', '#34d399'],
      ['partial', 'Partial (FTS / truncated)', '#f59e0b'],
      ['needs_export', 'Needs Export', '#fb7185'],
      ['awaiting_summary', 'Awaiting Summary', '#94a3b8'],
    ];
    const stCnt = { indexed: 0, partial: 0, needs_export: 0, awaiting_summary: 0 };
    NODES.filter(n => n.kind === 'session').forEach(n => {
      if (n.is_partial) stCnt.partial++;
      if (n.ui_status in stCnt) stCnt[n.ui_status]++;
    });
    document.getElementById('flt-statuses').innerHTML = statusMeta.map(([id, lbl, col]) => `
      <div class="flt-item">
        <label><input type="checkbox" data-flt="status" value="${id}" ${filterState.statuses.has(id) ? 'checked' : ''} />
        <span class="swatch" style="background:${col}"></span><span class="flt-name">${lbl}</span></label>
        <span class="flt-cnt">${stCnt[id] || 0}</span>
      </div>`).join('');

    document.querySelectorAll('#filters-panel input[data-flt], #quick-layers input[data-flt]').forEach(cb => {
      cb.addEventListener('change', () => {
        const grp = cb.dataset.flt;
        if (grp === 'kind' && cb.value === 'task') {
          toggleOpenTasks(cb.checked);
          return;
        }
        if (grp === 'kind' && cb.value === 'entity') {
          toggleEntities(cb.checked);
          return;
        }
        if (grp === 'kind' && cb.value === 'tag') {
          toggleConceptTags(cb.checked);
          return;
        }
        const setMap = { layer: filterState.layers, kind: filterState.kinds, wing: filterState.wings, source: filterState.sources, status: filterState.statuses };
        const target = setMap[grp];
        if (cb.checked) target.add(cb.value); else target.delete(cb.value);
        document.querySelectorAll(`input[data-flt="${grp}"][value="${CSS.escape(cb.value)}"]`).forEach(other => {
          if (other !== cb) other.checked = cb.checked;
        });
        if (grp === 'wing') buildProjectPills();
        syncTopMenus();
        obsLegendSig = '';
        if (grp !== 'layer' || layout === 'dandelion') {
          computeLayoutTargets(false);
          if (grp !== 'layer') fitVisibleCamera();
        }
        if (recentOpen) renderRecentPanel();
        scheduleSaveState();
      });
    });
    syncTopMenus();
  }

  function isAtomicAllowed() {
    // Atomic vault leaf dots (Outcomes, Open Tasks, Concept Tags) belong strictly to Second Brain (dandelion)
    // across all 8 skins — never leaking into or distorting the 7 structured layouts.
    return layout === 'dandelion';
  }

  function isObsidianOrphanActive() {
    return layout === 'dandelion' && isObsidianSkin() && Boolean(tuneState.obsOrphans);
  }

  function isObsidianOrphanNode(n) {
    // Only genuinely unlinked notes count: sessions that still need export and have no turns.
    if (!isObsidianOrphanActive()) return false;
    return n.kind === 'session' && n.status === 'needs_export' && !(n.turn_count > 0);
  }

  function isObsidianOrphanEdgeSevered(e) {
    if (!isObsidianOrphanActive()) return false;
    const sa = BY_ID.get(e.source), ta = BY_ID.get(e.target);
    if ((sa && isObsidianOrphanNode(sa)) || (ta && isObsidianOrphanNode(ta))) {
      return true;
    }
    return false;
  }

  function isValidIsoDate(s) {
    if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
    const [y, mo, da] = s.split('-').map(Number);
    const dt = new Date(Date.UTC(y, mo - 1, da));
    return dt.getUTCFullYear() === y && (dt.getUTCMonth() + 1) === mo && dt.getUTCDate() === da;
  }

  function shiftIsoDate(isoStr, deltaDays) {
    if (!isValidIsoDate(isoStr)) return null;
    const [y, mo, da] = isoStr.split('-').map(Number);
    const dt = new Date(Date.UTC(y, mo - 1, da));
    dt.setUTCDate(dt.getUTCDate() + deltaDays);
    return `${dt.getUTCFullYear()}-${String(dt.getUTCMonth() + 1).padStart(2, '0')}-${String(dt.getUTCDate()).padStart(2, '0')}`;
  }

  function formatDateRangeLabel() {
    if (timelineStart && timelineCutoff) {
      return timelineStart === timelineCutoff ? timelineStart : `${timelineStart} → ${timelineCutoff}`;
    }
    if (timelineStart) return `From ${timelineStart}`;
    if (timelineCutoff) return `Until ${timelineCutoff}`;
    return 'All dates';
  }

  function isDateInRange(d) {
    if (!timelineStart && !timelineCutoff) return true;
    if (!d) return false;
    if (timelineStart && d < timelineStart) return false;
    if (timelineCutoff && d > timelineCutoff) return false;
    return true;
  }

  function isNodeInDateRange(n) {
    if (!timelineStart && !timelineCutoff) return true;
    if (isDateInRange(n.date)) return true;
    if (n.kind === 'entity' && Array.isArray(n.triples) && n.triples.length > 0) {
      return n.triples.some(tr => {
        const vf = tr.valid_from || '';
        const vt = tr.valid_to || '';
        if (timelineCutoff && vf && vf > timelineCutoff) return false;
        if (timelineStart && vt && vt < timelineStart) return false;
        return Boolean(vf || vt);
      });
    }
    return false;
  }

  function isNodeVisible(n) {
    if (n._atomicLeaf) {
      if (!isAtomicAllowed()) return false;
      if (!filterState.kinds.has(n.kind)) return false;
      if (n.wing && filterState.wings.size > 0 && !filterState.wings.has(n.wing)) return false;
      if (n.source && filterState.sources.size > 0 && !filterState.sources.has(n.source)) return false;
      if (n._parentSessionId) {
        const ps = BY_ID.get(n._parentSessionId);
        if (ps) {
          const stOk = filterState.statuses.has(ps.ui_status) || (ps.is_partial && filterState.statuses.has('partial'));
          if (!stOk) return false;
          if (openItemsOnly && (n.kind !== 'task' || !hasOpenItems(ps))) return false;
        }
      } else if (openItemsOnly && n.kind !== 'task') {
        return false;
      }
      if (!isDateInRange(n.date)) return false;
      if (layout === 'dandelion' && obsidianSim && obsidianSim.timelapseActive && obsidianSim.visibleAtTime && !obsidianSim.visibleAtTime.has(n.id)) return false;
      return true;
    }
    if (!filterState.kinds.has(n.kind)) return false;
    if (n.wing && filterState.wings.size > 0 && !filterState.wings.has(n.wing)) return false;
    if (openItemsOnly) {
      if (n.kind === 'session') {
        if (!hasOpenItems(n)) return false;
      } else if (n.kind === 'wing') {
        const list = WING_OPEN_SESSIONS.get(n.wing) || [];
        const anyVis = list.some(s =>
          (filterState.sources.size === 0 || filterState.sources.has(s.source)) &&
          (filterState.statuses.has(s.ui_status) || (psIsPartialOk(s))) &&
          isDateInRange(s.date)
        );
        if (!anyVis) return false;
      } else {
        return false;
      }
    } else if (n.kind === 'wing' && (timelineStart || timelineCutoff)) {
      const members = WING_DATED_NODES.get(n.wing) || [];
      const anyInWindow = members.some(m => {
        if (!filterState.kinds.has(m.kind)) return false;
        if (m.kind === 'session') {
          if (filterState.sources.size > 0 && !filterState.sources.has(m.source)) return false;
          if (!(filterState.statuses.has(m.ui_status) || psIsPartialOk(m))) return false;
        } else if (m.kind === 'decision' && m.origin === 'summary') {
          if (m.source && filterState.sources.size > 0 && !filterState.sources.has(m.source)) return false;
        }
        return isNodeInDateRange(m);
      });
      if (!anyInWindow) return false;
    }
    if (n.kind === 'session') {
      if (filterState.sources.size > 0 && !filterState.sources.has(n.source)) return false;
      const stOk = filterState.statuses.has(n.ui_status) || (n.is_partial && filterState.statuses.has('partial'));
      if (!stOk) return false;
    } else if (n.kind === 'decision' && n.origin === 'summary') {
      if (n.source && filterState.sources.size > 0 && !filterState.sources.has(n.source)) return false;
    }
    if (n.kind !== 'wing' && !isNodeInDateRange(n)) return false;
    if (layout === 'dandelion' && obsidianSim && obsidianSim.timelapseActive && obsidianSim.visibleAtTime && !obsidianSim.visibleAtTime.has(n.id)) return false;
    return true;
  }

  function isEdgeVisible(e, visSet) {
    if (!filterState.layers.has(e.layer)) return false;
    if (!visSet.has(e.source) || !visSet.has(e.target)) return false;
    if (isObsidianOrphanEdgeSevered(e)) return false;
    if (timelineCutoff && e.layer === 'kg' && e.valid_from && e.valid_from > timelineCutoff) return false;
    if (timelineStart && e.layer === 'kg' && e.valid_to && e.valid_to < timelineStart) return false;
    return true;
  }

  function isEdgeExpired(e) {
    if (e.layer !== 'kg') return false;
    if (!e.valid_to) return false;
    if (!timelineCutoff) return true; // already expired in latest state
    return e.valid_to < timelineCutoff;
  }

  function hopNeighborhood(centerId, maxHops, visSet) {
    const out = new Set([centerId]);
    let frontier = [centerId];
    const useObsAdj = layout === 'dandelion' && obsidianSim && obsidianSim.active && obsidianSim.adjMap;
    const adjSource = useObsAdj ? obsidianSim.adjMap : (isAtomicAllowed() ? ADJ : BASE_ADJ);
    for (let h = 0; h < maxHops; h++) {
      const next = [];
      for (const id of frontier) {
        const list = adjSource.get(id) || [];
        for (const item of list) {
          if (!useObsAdj) {
            if (!filterState.layers.has(item.edge.layer)) continue;
            if (isObsidianOrphanEdgeSevered(item.edge)) continue;
          }
          if (visSet && !visSet.has(item.neighbor)) continue;
          if (!out.has(item.neighbor)) {
            out.add(item.neighbor);
            next.push(item.neighbor);
          }
        }
      }
      frontier = next;
    }
    return out;
  }

  // ---------------------------------------------------------------------------
  // 8 INDEPENDENT LAYOUT ENGINES (3D Force, Solar Rings, Dendrite Web, Second Brain, Palace Tree, Timeline, Radial Ego, KG Triples)
  // ---------------------------------------------------------------------------
  function permuteWingsForSeed(wingsArr) {
    if (!tuneState.seed || wingsArr.length <= 1) return [...wingsArr];
    return [...wingsArr].sort((a, b) =>
      hashNum(a.wing + ':wseed:' + tuneState.seed) - hashNum(b.wing + ':wseed:' + tuneState.seed)
    );
  }

  function nodeWeightScore(n) {
    const openCnt = hasOpenItems(n) ? n.open_items.length : 0;
    const decCnt = Array.isArray(n.decisions) ? n.decisions.length : 0;
    const turns = Number(n.turn_count || 0);
    return openCnt * 5 + decCnt * 2 + Math.min(20, turns * 0.12);
  }

  function compareNodesForTune(a, b) {
    const ord = tuneState.order || 'chrono';
    const rankKind = k => (k === 'session' ? 0 : (k === 'handoff' ? 1 : (k === 'decision' ? 2 : 3)));
    if (ord === 'shuffle') {
      return hashNum(a.id + ':shuf:' + tuneState.seed) - hashNum(b.id + ':shuf:' + tuneState.seed);
    }
    if (ord === 'source') {
      const sc = String(a.source || '').localeCompare(String(b.source || ''));
      if (sc !== 0) return sc;
    } else if (ord === 'weight') {
      const dw = nodeWeightScore(b) - nodeWeightScore(a);
      if (Math.abs(dw) > 0.01) return dw;
    } else if (ord === 'kind') {
      const rk = rankKind(a.kind) - rankKind(b.kind);
      if (rk !== 0) return rk;
    } else {
      // chrono & latest still keep sessions before entities/handoffs gently unless latest
      if (ord === 'chrono') {
        const rk = rankKind(a.kind) - rankKind(b.kind);
        if (rk !== 0) return rk;
      }
    }
    const ta = a.last_activity_at || a.started_at || a.date || '';
    const tb = b.last_activity_at || b.started_at || b.date || '';
    if (ord === 'latest') {
      if (ta !== tb) return tb.localeCompare(ta);
    } else {
      if (ta !== tb) return ta.localeCompare(tb);
    }
    if (tuneState.seed > 0) {
      return hashNum(a.id + ':tie:' + tuneState.seed) - hashNum(b.id + ':tie:' + tuneState.seed);
    }
    return (a.id || '').localeCompare(b.id || '');
  }

  function computeLayoutTargets(snap) {
    LAYOUT_GUIDES = { lanes: [], ticks: [], rings: [], pads: [], padByWing: new Map(), orbits: [] };
    const wings = RAW.wings || [];
    const nWings = Math.max(1, wings.length);
    const activeWings = wings.filter(w => filterState.wings.size === 0 || filterState.wings.has(w.wing));
    const useWings = permuteWingsForSeed(activeWings.length ? activeWings : wings);
    const nUseWings = Math.max(1, useWings.length);
    const useWingsSet = new Set(useWings.map(w => w.wing));
    const spread = tuneState.spread || 1.0;
    const geom = tuneState.geometry || 'balanced';
    const seed = tuneState.seed || 0;
    const coreMul = spread * (geom === 'compact' ? 0.78 : 1.0);
    const macroMul = spread * (geom === 'compact' ? 1.15 : 1.0);

    if (layout === 'orbital') {
      // Nested Circles-Around-Circles ("Solar Rings"):
      // Strictly distribute CURRENTLY VISIBLE items evenly across the full 360° circle around each Wing,
      // and fan visible summary Decisions evenly around their parent Session (zero half-empty phantom arcs!).

      const decBySession = new Map();
      EDGES.forEach(e => {
        if (e.layer === 'decisions') {
          const dNode = BY_ID.get(e.target);
          if (!dNode || !isNodeVisible(dNode)) return;
          const list = decBySession.get(e.source) || [];
          list.push(e.target);
          decBySession.set(e.source, list);
        }
      });

      const wingPrimaryNodes = new Map();
      const hiddenWingNodes = new Map();
      NODES.forEach(n => {
        if (n.kind === 'wing') return;
        if (!isNodeVisible(n)) {
          const hList = hiddenWingNodes.get(n.wing) || [];
          hList.push(n);
          hiddenWingNodes.set(n.wing, hList);
          return;
        }
        if (n.kind === 'decision' && n.origin === 'summary') return; // placed on parent session's satellite ring
        const list = wingPrimaryNodes.get(n.wing) || [];
        list.push(n);
        wingPrimaryNodes.set(n.wing, list);
      });

      // Compute exact orbital radii for each wing from its VISIBLE items so rings are always 360° balanced
      const wingPlan = useWings.map(w => {
        const items = (wingPrimaryNodes.get(w.wing) || []).sort(compareNodesForTune);
        const maxDecs = items.reduce((mx, it) => Math.max(mx, (decBySession.get(it.id) || []).length), 0);
        const satPad = (maxDecs > 0 ? Math.min(54, 28 + maxDecs * 4.5) : 0) * coreMul;
        const baseR = items.length === 0 ? 44 : (items.length === 1 ? 64 : Math.max(72, Math.min(190, (items.length * (satPad > 0 ? 48 : 32)) / (Math.PI * 2))));
        const primaryR = baseR * coreMul;
        const outerR = primaryR * (geom === 'spiral' ? 1.14 : 1.0) + satPad + 24 * spread;
        return { w, items, primaryR, outerR };
      });

      // Place Wing centers cleanly on 1 macro circle (<= 10 wings) or 2 concentric galaxy rings (> 10 wings), or dead-center if solo!
      const centers = new Map();
      const seedPhase = seed > 0 ? ((seed * 1.914) % (Math.PI * 2)) : 0;
      const placeMacroRing = (ringItems, minRad, phaseOffset) => {
        const gap = 54 * macroMul;
        const totalCirc = ringItems.reduce((acc, p) => acc + p.outerR * 2 + gap, 0);
        const rad = Math.max(minRad * macroMul, totalCirc / (Math.PI * 2));
        LAYOUT_GUIDES.orbits.push({ kind: 'macro', cx: 0, cy: 0, r: rad, color: 'rgba(148,163,184,0.12)', anchorId: null });
        let curAng = -Math.PI / 2 + (phaseOffset || 0) + seedPhase;
        ringItems.forEach(p => {
          const arcShare = ((p.outerR * 2 + gap) / totalCirc) * Math.PI * 2;
          const midAng = curAng + arcShare * 0.5;
          curAng += arcShare;
          centers.set(p.w.wing, { cx: Math.cos(midAng) * rad, cy: Math.sin(midAng) * rad });
        });
        return rad;
      };

      if (wingPlan.length === 1) {
        centers.set(wingPlan[0].w.wing, { cx: 0, cy: 0 });
      } else if (wingPlan.length <= 10) {
        placeMacroRing(wingPlan, 255, 0);
      } else {
        const bySize = [...wingPlan].sort((a, b) => a.outerR - b.outerR);
        const innerCount = Math.min(9, Math.max(6, Math.round(bySize.length * 0.34)));
        const innerGroup = bySize.slice(0, innerCount);
        const outerGroup = bySize.slice(innerCount);
        const innerMaxOuter = innerGroup.reduce((m, p) => Math.max(m, p.outerR), 80);
        const outerMaxOuter = outerGroup.reduce((m, p) => Math.max(m, p.outerR), 100);
        const innerMacroR = placeMacroRing(innerGroup, 250, 0);
        placeMacroRing(outerGroup, (innerMacroR + innerMaxOuter + outerMaxOuter + 86 * macroMul) / macroMul, Math.PI / outerGroup.length);
      }

      // Assign exact circular coordinates for Wing, its primary Ring, and each Session's satellite Ring
      wingPlan.forEach(({ w, items, primaryR }, wIdx) => {
        const c = centers.get(w.wing) || { cx: 0, cy: 0 };
        const wNode = BY_ID.get('wing:' + w.wing);
        if (wNode) { wNode.tx = c.cx; wNode.ty = c.cy; wNode.tz = 0; }
        LAYOUT_GUIDES.orbits.push({
          kind: 'wing', cx: c.cx, cy: c.cy, r: primaryR,
          color: w.color, anchorId: wNode ? wNode.id : null, label: w.wing,
        });

        const cnt = items.length;
        const localPhase = -Math.PI / 2 + (seed > 0 ? ((seed * 1.6180339 + wIdx * 0.67) % (Math.PI * 2)) : 0);
        items.forEach((it, i) => {
          const a = cnt === 1 ? localPhase : (i / cnt) * Math.PI * 2 + localPhase;
          const rWave = (geom === 'spiral' && cnt >= 4) ? primaryR * (0.86 + (i % 3) * 0.14) : primaryR;
          it.tx = c.cx + Math.cos(a) * rWave;
          it.ty = c.cy + Math.sin(a) * rWave;
          it.tz = 0;

          const decIds = decBySession.get(it.id) || [];
          if (decIds.length > 0) {
            const satR = Math.max(24, Math.min(62, (24 + decIds.length * 4.5) * coreMul));
            LAYOUT_GUIDES.orbits.push({
              kind: 'session', cx: it.tx, cy: it.ty, r: satR,
              color: '#f59e0b', anchorId: it.id,
            });
            // Fan decisions cleanly on the circle centered around their parent session (outward-biased)
            decIds.forEach((did, di) => {
              const dn = BY_ID.get(did);
              if (!dn) return;
              const da = decIds.length === 1
                ? a
                : (decIds.length <= 4
                    ? a + ((di / (decIds.length - 1)) - 0.5) * Math.PI * 1.15
                    : a + (di / decIds.length) * Math.PI * 2);
              dn.tx = it.tx + Math.cos(da) * satR;
              dn.ty = it.ty + Math.sin(da) * satR;
              dn.tz = 0;
            });
          }
        });

        // Park filtered-out nodes gently at their wing center so unhiding blooms smoothly outward
        (hiddenWingNodes.get(w.wing) || []).forEach(hn => {
          hn.tx = c.cx; hn.ty = c.cy; hn.tz = 0;
        });
      });

      // Fallback placement for any hidden wings so toggling them back glides smoothly
      wings.forEach((w, i) => {
        if (centers.has(w.wing)) return;
        const a = (i / nWings) * Math.PI * 2;
        const cx = Math.cos(a) * 420 * spread, cy = Math.sin(a) * 420 * spread;
        const wn = BY_ID.get('wing:' + w.wing);
        if (wn) { wn.tx = cx; wn.ty = cy; wn.tz = 0; }
        (hiddenWingNodes.get(w.wing) || []).forEach(hn => { hn.tx = cx; hn.ty = cy; hn.tz = 0; });
      });

    } else if (layout === 'force3d') {
      // Project-clustered 3D constellation with filter-aware wing hubs + deterministic repulsion
      const hubs = new Map();
      const seedRot = seed * 1.37;
      if (useWings.length === 1) {
        hubs.set(useWings[0].wing, { cx: 0, cy: 0, cz: 0, idx: 0 });
      } else if (skin === 'brain') {
        // Place project hubs symmetrically inside the Left (cx < 0) and Right (cx > 0) 3D Cerebral Hemispheres
        const leftCount = Math.ceil(nUseWings / 2);
        const rightCount = Math.max(1, nUseWings - leftCount);
        useWings.forEach((w, i) => {
          const hemi = i % 2 === 0 ? -1 : 1;
          const slot = Math.floor(i / 2);
          const cnt = hemi < 0 ? leftCount : rightCount;
          const frac = cnt <= 1 ? 0.5 : (slot / (cnt - 1));
          const cz = ((frac - 0.5) * 265 + Math.sin(i * 1.7 + seedRot) * 18) * macroMul;
          const arch = 1 - Math.pow((frac - 0.5) * 1.65, 2);
          const cx = hemi * (112 + arch * 36) * macroMul;
          const cy = (-34 * arch + ((slot % 2 === 0 ? -1 : 1) * 26)) * spread;
          hubs.set(w.wing, { cx, cy, cz, idx: i });
        });
      } else {
        const baseHubR = useWings.length <= 8
          ? Math.max(210, 115 + useWings.length * 24)
          : Math.min(440, 160 + useWings.length * 14);
        const hubR = baseHubR * macroMul;
        useWings.forEach((w, i) => {
          const angle = (i / nUseWings) * Math.PI * 2 + 0.35 + seedRot;
          const elev = (seed > 0
            ? Math.sin(i * 1.73 + seed * 1.91) * 90
            : ((i % 3) - 1) * 78) * spread;
          const rMod = geom === 'spiral' ? (0.85 + (i % 3) * 0.16) : 1.0;
          const cx = Math.cos(angle) * hubR * rMod;
          const cy = elev;
          const cz = Math.sin(angle) * hubR * 0.85 * rMod;
          hubs.set(w.wing, { cx, cy, cz, idx: i });
        });
      }
      wings.forEach((w, i) => {
        if (hubs.has(w.wing)) return;
        const angle = (i / nWings) * Math.PI * 2 + 0.35 + seedRot;
        const outerR = 540 * macroMul;
        hubs.set(w.wing, {
          cx: Math.cos(angle) * outerR,
          cy: ((i % 3) - 1) * 90 * spread,
          cz: Math.sin(angle) * outerR * 0.85,
          idx: i,
        });
      });

      const vis3dSet = new Set();
      const byWing = new Map();
      NODES.forEach(n => {
        if (!isNodeVisible(n)) return;
        vis3dSet.add(n.id);
        const list = byWing.get(n.wing) || [];
        list.push(n);
        byWing.set(n.wing, list);
      });
      byWing.forEach(list => list.sort(compareNodesForTune));

      NODES.forEach(n => {
        const hub = hubs.get(n.wing) || { cx: 0, cy: 0, cz: 0 };
        if (n.kind === 'wing' || !vis3dSet.has(n.id)) {
          n.tx = hub.cx; n.ty = hub.cy; n.tz = hub.cz;
        } else {
          const sibs = byWing.get(n.wing) || [n];
          const si = Math.max(0, sibs.indexOf(n));
          const phi = si * 2.39996 + seed * 1.13;
          const baseDist = n.kind === 'session' ? (68 + (si % 4) * 20)
            : (n.kind === 'decision' ? (108 + (si % 5) * 18)
            : (n.kind === 'handoff' ? 62 : 95));
          const geomMul = geom === 'spiral' ? (0.82 + (si % 5) * 0.12) : 1.0;
          const brainScale = skin === 'brain' ? 0.78 : 1.0;
          const dist = baseDist * coreMul * geomMul * brainScale;
          const elev = ((hashNum(n.id + (seed ? ':e' + seed : '')) - 0.5) * 115) * coreMul * brainScale;
          n.tx = hub.cx + Math.cos(phi) * dist;
          n.ty = hub.cy + elev;
          n.tz = hub.cz + Math.sin(phi) * dist;
        }
      });

      // Pull visible summary decisions close to their parent session
      EDGES.forEach(e => {
        if (e.layer === 'decisions') {
          const s = BY_ID.get(e.source), d = BY_ID.get(e.target);
          if (s && d && vis3dSet.has(s.id) && vis3dSet.has(d.id)) {
            const a = hashNum(d.id + (seed ? ':da' + seed : '')) * Math.PI * 2;
            const b = (hashNum(d.id + 'z' + (seed || '')) - 0.5) * 34 * coreMul;
            const dRad = 44 * coreMul;
            d.tx = s.tx + Math.cos(a) * dRad;
            d.ty = s.ty + b;
            d.tz = s.tz + Math.sin(a) * dRad;
          }
        }
      });

      // Gentle deterministic repulsion pass strictly over VISIBLE 3D nodes
      const vis3dList = NODES.filter(n => vis3dSet.has(n.id));
      for (let iter = 0; iter < 14; iter++) {
        for (let i = 0; i < vis3dList.length; i++) {
          for (let j = i + 1; j < vis3dList.length; j++) {
            const a = vis3dList[i], b = vis3dList[j];
            if (useWingsSet.has(a.wing) !== useWingsSet.has(b.wing)) continue;
            const dx = b.tx - a.tx, dy = b.ty - a.ty, dz = b.tz - a.tz;
            const d2 = dx * dx + dy * dy + dz * dz + 0.01;
            const minD = ((a.kind === 'wing' || b.kind === 'wing') ? 46 : 26) * Math.min(1.3, spread);
            if (d2 < minD * minD) {
              const dist = Math.sqrt(d2);
              const push = (minD - dist) * 0.25 / dist;
              if (a.kind !== 'wing') { a.tx -= dx * push; a.ty -= dy * push; a.tz -= dz * push; }
              if (b.kind !== 'wing') { b.tx += dx * push; b.ty += dy * push; b.tz += dz * push; }
            }
          }
        }
      }

      // Dynamic, filter-aware 3D CAD decks built strictly underneath each active wing's settled nodes
      useWings.forEach((w, i) => {
        const wNodes = byWing.get(w.wing) || [];
        let minX = Infinity, maxX = -Infinity, maxY = -Infinity, minZ = Infinity, maxZ = -Infinity;
        wNodes.forEach(n => {
          if (n.tx < minX) minX = n.tx;
          if (n.tx > maxX) maxX = n.tx;
          if (n.ty > maxY) maxY = n.ty;
          if (n.tz < minZ) minZ = n.tz;
          if (n.tz > maxZ) maxZ = n.tz;
        });
        const hub = hubs.get(w.wing) || { cx: 0, cy: 0, cz: 0 };
        if (!Number.isFinite(minX)) {
          minX = maxX = hub.cx;
          maxY = hub.cy;
          minZ = maxZ = hub.cz;
        }
        const deckCx = (minX + maxX) * 0.5;
        const deckCz = (minZ + maxZ) * 0.5;
        const deckY = maxY + 28;
        const halfX = Math.max(54, Math.min(118, (maxX - minX) * 0.5 + 18));
        const halfZ = Math.max(54, Math.min(118, (maxZ - minZ) * 0.5 + 18));
        const tag = `WING::${String(i + 1).padStart(2, '0')}`;
        const pad = { wing: w.wing, cx: deckCx, cz: deckCz, deckY, halfX, halfZ, tag, color: w.color };
        LAYOUT_GUIDES.pads.push(pad);
        LAYOUT_GUIDES.padByWing.set(w.wing, pad);
      });

    } else if (layout === 'tree') {
      // Structured Palace Tree: Wing -> Sessions / Handoffs / Entities -> Decisions
      const spanW = (useWings.length === 1 ? 320 : Math.max(520, useWings.length * 205)) * macroMul;
      const wingX = new Map();
      useWings.forEach((w, i) => {
        const x = useWings.length === 1 ? 0 : (-spanW * 0.46 + (i / (nUseWings - 1)) * spanW * 0.92);
        wingX.set(w.wing, x);
      });
      wings.forEach((w, i) => {
        if (!wingX.has(w.wing)) {
          wingX.set(w.wing, (i - (nWings - 1) * 0.5) * 210 * macroMul);
        }
      });

      const wingKids = new Map();
      const decByParent = new Map();
      EDGES.forEach(e => {
        if (e.layer === 'decisions') {
          const dn = BY_ID.get(e.target);
          if (!dn || !isNodeVisible(dn)) return;
          const list = decByParent.get(e.source) || [];
          list.push(e.target);
          decByParent.set(e.source, list);
        }
      });

      NODES.forEach(n => {
        if (n.kind === 'wing') {
          n.tx = wingX.get(n.wing) || 0;
          n.ty = -220 * spread;
          n.tz = 0;
        } else if (!isNodeVisible(n)) {
          n.tx = wingX.get(n.wing) || 0;
          n.ty = -105 * spread;
          n.tz = 0;
        } else if (n.kind !== 'decision' || n.origin === 'mempalace') {
          const list = wingKids.get(n.wing) || [];
          list.push(n);
          wingKids.set(n.wing, list);
        }
      });

      const useDefaultTreeSort = seed === 0 && tuneState.order === 'chrono';
      wings.forEach(w => {
        const cx = wingX.get(w.wing) || 0;
        const kids = (wingKids.get(w.wing) || []).sort((a, b) =>
          useDefaultTreeSort
            ? ((a.source || '').localeCompare(b.source || '') || (a.date || '').localeCompare(b.date || ''))
            : compareNodesForTune(a, b)
        );
        const baseColW = useWingsSet.has(w.wing)
          ? (useWings.length === 1 ? 260 * coreMul : Math.min(180 * coreMul, spanW / nUseWings - 16))
          : 180 * coreMul;
        const perRow = Math.max(1, Math.min(3, Math.ceil(Math.sqrt(kids.length))));
        kids.forEach((k, idx) => {
          const col = idx % perRow;
          const row = Math.floor(idx / perRow);
          const rx = perRow === 1 ? 0 : ((col / (perRow - 1)) - 0.5) * baseColW * 0.85;
          const waveY = geom === 'spiral' ? ((col % 2 === 0 ? -1 : 1) * 14 * spread) : 0;
          k.tx = cx + rx;
          k.ty = -105 * spread + row * 56 * coreMul + waveY + (k.kind === 'handoff' ? -24 : (k.kind === 'entity' ? 14 : 0));
          k.tz = 0;

          const decs = decByParent.get(k.id) || [];
          decs.forEach((did, di) => {
            const dn = BY_ID.get(did);
            if (!dn) return;
            const dSpread = Math.min(110, decs.length * 24) * coreMul;
            const dx = decs.length === 1 ? 0 : ((di / (decs.length - 1)) - 0.5) * dSpread;
            dn.tx = k.tx + dx;
            dn.ty = 155 * spread + (di % 3) * 34 * coreMul + (row * 16 * coreMul);
            dn.tz = 0;
          });
        });
      });

    } else if (layout === 'timeline') {
      // Temporal Timeline Swimlanes: X = date axis, Y = active project swimlane
      const laneH = Math.max(54, Math.min(145, ((H - 220) / nUseWings) * spread * (geom === 'compact' ? 0.84 : 1.0)));
      const topY = -((nUseWings - 1) * laneH) * 0.5;
      const laneY = new Map();
      useWings.forEach((w, i) => {
        const y = topY + i * laneH;
        laneY.set(w.wing, y);
        LAYOUT_GUIDES.lanes.push({ wing: w.wing, y, color: w.color });
      });
      wings.forEach((w, i) => {
        if (!laneY.has(w.wing)) {
          laneY.set(w.wing, topY + (nUseWings + i) * laneH);
        }
      });

      const minT = datesList.length ? Date.parse(datesList[0]) : Date.now() - 86400000 * 30;
      const maxT = datesList.length ? Date.parse(datesList[datesList.length - 1]) : Date.now();
      const spanT = Math.max(86400000, maxT - minT);
      const axisHalf = Math.min(720, Math.max(260, W * 0.37 * spread));

      // Date tick markers
      const tickCount = Math.min(6, Math.max(2, datesList.length));
      for (let i = 0; i < tickCount; i++) {
        const frac = tickCount === 1 ? 0.5 : i / (tickCount - 1);
        const dt = new Date(minT + frac * spanT);
        LAYOUT_GUIDES.ticks.push({
          x: -axisHalf + frac * axisHalf * 2,
          label: dt.toISOString().slice(0, 10),
        });
      }

      // Derive effective timeline timestamps for KG Entities from connected sessions in that wing
      // so synced tech-stack entities spread naturally across project history instead of piling onto one sync date!
      const wingSessionTimes = new Map();
      NODES.forEach(n => {
        if (n.kind === 'session' && n.date) {
          const ms = Date.parse(n.date);
          if (Number.isFinite(ms)) {
            const arr = wingSessionTimes.get(n.wing) || [];
            arr.push(ms);
            wingSessionTimes.set(n.wing, arr);
          }
        }
      });
      wingSessionTimes.forEach(arr => arr.sort((a, b) => a - b));

      const effectiveTimelineTs = n => {
        if (n.kind === 'entity') {
          const linked = (BASE_ADJ.get(n.id) || [])
            .map(it => BY_ID.get(it.neighbor))
            .filter(nb => nb && nb.kind === 'session' && nb.date);
          if (linked.length > 0) {
            const sum = linked.reduce((acc, s) => acc + (Date.parse(s.date) || minT), 0);
            return sum / linked.length;
          }
          const wTimes = wingSessionTimes.get(n.wing);
          const h = hashNum(n.id + ':tl:' + seed);
          if (wTimes && wTimes.length >= 2) {
            return wTimes[0] + h * (wTimes[wTimes.length - 1] - wTimes[0]);
          }
          if (wTimes && wTimes.length === 1) {
            return Math.max(minT, Math.min(maxT, wTimes[0] + (h - 0.5) * spanT * 0.28));
          }
          return minT + (0.12 + h * 0.78) * spanT;
        }
        return n.date ? Date.parse(n.date) : minT;
      };

      const slotCounts = new Map();
      NODES.forEach(n => {
        const ly = laneY.get(n.wing) ?? 0;
        if (n.kind === 'wing') {
          n.tx = -axisHalf - 78;
          n.ty = ly;
          n.tz = 0;
          return;
        }
        const ts = effectiveTimelineTs(n);
        const frac = Number.isFinite(ts) ? Math.max(0, Math.min(1, (ts - minT) / spanT)) : 0.1;
        if (!isNodeVisible(n)) {
          n.tx = -axisHalf + frac * axisHalf * 2;
          n.ty = ly;
          n.tz = 0;
          return;
        }
        const bucket = `${n.wing}:${Math.round(frac * 22)}`;
        const sc = slotCounts.get(bucket) || 0;
        slotCounts.set(bucket, sc + 1);
        const jitterY = ((sc % 2 === 0 ? 1 : -1) * Math.ceil(sc / 2)) * 15 * (geom === 'spiral' ? 1.25 : 1.0);
        const kindOffset = n.kind === 'decision' ? 18 : (n.kind === 'handoff' ? -18 : (n.kind === 'entity' ? -8 : 0));
        n.tx = -axisHalf + frac * axisHalf * 2 + (sc % 3 - 1) * 11;
        n.ty = ly + Math.max(-laneH * 0.40, Math.min(laneH * 0.40, jitterY + kindOffset));
        n.tz = 0;
      });

    } else if (layout === 'radial') {
      // Radial Ego Orbit: center node + concentric 1-hop / 2-hop / outer orbital rings
      const selVis = selected && BY_ID.has(selected.id) && isNodeVisible(selected);
      const egoNode = egoCenterId ? BY_ID.get(egoCenterId) : null;
      const egoVis = egoNode && isNodeVisible(egoNode);
      const fallbackWing = useWings[0] ? BY_ID.get('wing:' + useWings[0].wing) : null;
      const fallbackNode = (fallbackWing && isNodeVisible(fallbackWing)) ? fallbackWing : NODES.find(isNodeVisible);
      const centerId = selVis ? selected.id : (egoVis ? egoNode.id : (fallbackNode ? fallbackNode.id : egoCenterId));
      const distMap = new Map();
      if (centerId) {
        distMap.set(centerId, 0);
        const q = [centerId];
        while (q.length) {
          const cur = q.shift();
          const d = distMap.get(cur);
          for (const item of (BASE_ADJ.get(cur) || [])) {
            if (!filterState.layers.has(item.edge.layer)) continue;
            const nbNode = BY_ID.get(item.neighbor);
            if (!nbNode || !isNodeVisible(nbNode)) continue;
            if (!distMap.has(item.neighbor)) {
              distMap.set(item.neighbor, Math.min(3, d + 1));
              q.push(item.neighbor);
            }
          }
        }
      }
      const rings = [[], [], [], []];
      NODES.forEach(n => {
        if (!isNodeVisible(n)) {
          n.tx = 0; n.ty = 0; n.tz = 0;
          return;
        }
        const d = distMap.has(n.id) ? distMap.get(n.id) : 3;
        rings[d].push(n);
      });
      const radii = [0, 128 * coreMul, 240 * coreMul, 355 * coreMul];
      LAYOUT_GUIDES.rings = [
        { r: radii[1], label: '1-HOP' },
        { r: radii[2], label: '2-HOP' },
        { r: radii[3], label: 'OUTER' },
      ];
      const useDefaultRadialSort = seed === 0 && tuneState.order === 'chrono';
      rings.forEach((group, rIdx) => {
        const rad = radii[rIdx];
        const sorted = group.sort((a, b) =>
          useDefaultRadialSort
            ? ((a.wing || '').localeCompare(b.wing || '') || a.kind.localeCompare(b.kind))
            : compareNodesForTune(a, b)
        );
        const phase = -Math.PI / 2 + (seed > 0 ? ((seed * 1.414 + rIdx * 0.85) % (Math.PI * 2)) : 0);
        sorted.forEach((n, i) => {
          if (rIdx === 0) {
            n.tx = 0; n.ty = 0; n.tz = 0;
          } else {
            const a = (i / sorted.length) * Math.PI * 2 + phase;
            const stagger = geom === 'spiral'
              ? ((i % 3) - 1) * 22 * spread
              : (rIdx === 3 ? (i % 2) * 28 * spread : 0);
            n.tx = Math.cos(a) * (rad + stagger);
            n.ty = Math.sin(a) * (rad + stagger) * 0.84;
            n.tz = 0;
          }
        });
      });

    } else if (layout === 'kg') {
      // KG Triples: Entities & KG predicates prominent at center; Wings, Decisions, Handoffs, Sessions arrayed cleanly around
      const inUse = n => isNodeVisible(n) && (!n.wing || useWingsSet.has(n.wing));
      const sortKg = arr => (seed > 0 || tuneState.order !== 'chrono') ? arr.sort(compareNodesForTune) : arr;
      const entities = sortKg(NODES.filter(n => n.kind === 'entity' && inUse(n)));
      const wingsNodes = sortKg(NODES.filter(n => n.kind === 'wing' && inUse(n)));
      const handoffs = sortKg(NODES.filter(n => n.kind === 'handoff' && inUse(n)));
      const decisions = sortKg(NODES.filter(n => n.kind === 'decision' && inUse(n)));
      const sessions = sortKg(NODES.filter(n => n.kind === 'session' && inUse(n)));
      const kgPhase = seed > 0 ? ((seed * 1.27) % (Math.PI * 2)) : 0;

      NODES.forEach(n => {
        if (!inUse(n)) {
          n.tx = 0; n.ty = 520 * spread; n.tz = 0;
        }
      });

      if (entities.length > 6) {
        // Bounded 2D elliptical golden-angle phyllotaxis core with a guaranteed radial moat inside the Wing pill ring
        const totE = Math.max(1, entities.length);
        entities.forEach((n, i) => {
          const a = i * 2.39996 + kgPhase;
          const frac = Math.sqrt((i + 0.5) / totE);
          n.tx = Math.cos(a) * (20 + frac * 184) * coreMul;
          n.ty = Math.sin(a) * (15 + frac * 134) * coreMul;
          n.tz = 0;
        });
      } else {
        entities.forEach((n, i) => {
          const eSpread = Math.max(180, entities.length * 56) * coreMul;
          n.tx = entities.length === 1 ? 0 : -eSpread * 0.5 + (i / (entities.length - 1)) * eSpread;
          n.ty = (-18 + (i % 2) * 36) * coreMul;
          n.tz = 0;
        });
      }
      wingsNodes.forEach((n, i) => {
        if (wingsNodes.length === 1 && entities.length === 0) {
          n.tx = 0; n.ty = 0; n.tz = 0;
        } else {
          const a = (i / Math.max(1, wingsNodes.length)) * Math.PI * 2 - Math.PI / 2 + kgPhase;
          n.tx = Math.cos(a) * 304 * coreMul;
          n.ty = Math.sin(a) * 224 * coreMul;
          n.tz = 0;
        }
      });
      const hSpread = Math.max(0, (handoffs.length - 1) * 96 * coreMul);
      handoffs.forEach((n, i) => {
        n.tx = -hSpread * 0.5 + i * 96 * coreMul;
        n.ty = -262 * coreMul;
        n.tz = 0;
      });
      sessions.forEach((n, i) => {
        const a = (i / Math.max(1, sessions.length)) * Math.PI * 2 + 0.2 + kgPhase;
        const wv = geom === 'spiral' ? (i % 3) * 22 : (i % 2) * 28;
        n.tx = Math.cos(a) * (384 + wv) * coreMul;
        n.ty = Math.sin(a) * (286 + wv * 0.78) * coreMul;
        n.tz = 0;
      });
      decisions.forEach((n, i) => {
        const a = (i / Math.max(1, decisions.length)) * Math.PI * 2 + 0.08 + kgPhase;
        n.tx = Math.cos(a) * (468 + (i % 3) * 24) * coreMul;
        n.ty = Math.sin(a) * (348 + (i % 3) * 18) * coreMul;
        n.tz = 0;
      });

    } else if (layout === 'dendrites') {
      // Bioluminescent Pyramidal Neurons & Dendritic Web (Concept #3):
      // Each active Project Wing is a glowing multipolar Neuron Soma on an open neural plexus ring;
      // Sessions/Handoffs grow outward as curved branching Dendritic Arbors, Summary Decisions bud off
      // as golden Synaptic Spines, and KG Entities form a tidy perisomatic receptor collar.
      const decBySession = new Map();
      EDGES.forEach(e => {
        if (e.layer === 'decisions') {
          const dNode = BY_ID.get(e.target);
          if (!dNode || !isNodeVisible(dNode)) return;
          const list = decBySession.get(e.source) || [];
          list.push(e.target);
          decBySession.set(e.source, list);
        }
      });

      const wingArbors = new Map();
      const wingReceptors = new Map();
      const hiddenWingNodes = new Map();
      NODES.forEach(n => {
        if (n.kind === 'wing') return;
        if (!isNodeVisible(n)) {
          const hList = hiddenWingNodes.get(n.wing) || [];
          hList.push(n);
          hiddenWingNodes.set(n.wing, hList);
          return;
        }
        if (n.kind === 'decision' && n.origin === 'summary') return;
        if (n.kind === 'entity') {
          const rList = wingReceptors.get(n.wing) || [];
          rList.push(n);
          wingReceptors.set(n.wing, rList);
        } else {
          const aList = wingArbors.get(n.wing) || [];
          aList.push(n);
          wingArbors.set(n.wing, aList);
        }
      });

      const wingPlan = useWings.map(w => {
        const arbors = (wingArbors.get(w.wing) || []).sort(compareNodesForTune);
        const receptors = (wingReceptors.get(w.wing) || []).sort(compareNodesForTune);
        const spanNeed = Math.max(150, 120 + Math.min(130, arbors.length * 10)) * coreMul;
        return { w, arbors, receptors, spanNeed };
      });

      const somaCenters = new Map();
      const seedPhase = seed > 0 ? ((seed * 1.83) % (Math.PI * 2)) : 0;
      if (wingPlan.length === 1) {
        somaCenters.set(wingPlan[0].w.wing, { cx: 0, cy: 0, outAng: -Math.PI / 2, isSolo: true });
      } else {
        const totalSpan = wingPlan.reduce((acc, p) => acc + p.spanNeed * 1.45 + 64 * macroMul, 0);
        const ringR = Math.max(255 * macroMul, totalSpan / (Math.PI * 2));
        let curAng = -Math.PI / 2 + seedPhase;
        wingPlan.forEach((p, idx) => {
          const share = ((p.spanNeed * 1.45 + 64 * macroMul) / totalSpan) * Math.PI * 2;
          const midA = curAng + share * 0.5;
          curAng += share;
          const rWave = geom === 'spiral' ? (0.9 + (idx % 3) * 0.11) : 1.0;
          const cx = Math.cos(midA) * ringR * 1.15 * rWave;
          const cy = Math.sin(midA) * ringR * 0.88 * rWave;
          somaCenters.set(p.w.wing, { cx, cy, outAng: Math.atan2(cy, cx), isSolo: false });
        });
      }

      wingPlan.forEach(({ w, arbors, receptors }, wIdx) => {
        const sc = somaCenters.get(w.wing) || { cx: 0, cy: 0, outAng: -Math.PI / 2, isSolo: true };
        const wNode = BY_ID.get('wing:' + w.wing);
        if (wNode) { wNode.tx = sc.cx; wNode.ty = sc.cy; wNode.tz = 0; }

        const cnt = arbors.length;
        const localPhase = seed > 0 ? ((seed * 1.47 + wIdx * 0.51) % (Math.PI * 2)) : 0;
        const fanArc = sc.isSolo
          ? Math.PI * 2
          : Math.min(Math.PI * 1.42, Math.max(1.15, 0.85 + cnt * 0.155));

        arbors.forEach((it, i) => {
          let branchA;
          if (sc.isSolo) {
            branchA = cnt === 1 ? -Math.PI / 2 + localPhase : (i / cnt) * Math.PI * 2 - Math.PI / 2 + localPhase;
          } else {
            const u = cnt <= 1 ? 0 : (i / (cnt - 1)) - 0.5;
            branchA = sc.outAng + u * fanArc;
          }
          const tier = geom === 'spiral' ? (i % 4) : (i % 3);
          const baseLen = sc.isSolo ? (126 + tier * 38) : (104 + tier * 34);
          const len = baseLen * coreMul;
          it.tx = sc.cx + Math.cos(branchA) * len;
          it.ty = sc.cy + Math.sin(branchA) * len;
          it.tz = 0;
          it._dendriteBend = ((i % 2 === 0 ? 1 : -1) * (0.16 + (i % 3) * 0.05));

          const decIds = decBySession.get(it.id) || [];
          if (decIds.length > 0) {
            const twigSpread = Math.min(1.45, 0.52 + decIds.length * 0.18);
            const twigLen = Math.max(32, Math.min(58, (34 + decIds.length * 3.5) * coreMul));
            decIds.forEach((did, di) => {
              const dn = BY_ID.get(did);
              if (!dn) return;
              const du = decIds.length === 1 ? 0 : (di / (decIds.length - 1)) - 0.5;
              const twigA = branchA + du * twigSpread;
              const dTier = (di % 2) * 8 * coreMul;
              dn.tx = it.tx + Math.cos(twigA) * (twigLen + dTier);
              dn.ty = it.ty + Math.sin(twigA) * (twigLen + dTier);
              dn.tz = 0;
              dn._dendriteBend = (di % 2 === 0 ? 0.14 : -0.14);
            });
          }
        });

        // Perisomatic receptor collar for KG Entities (tucked around inward/lateral soma membrane)
        const rCnt = receptors.length;
        if (rCnt > 0) {
          const inAng = sc.outAng + Math.PI;
          const rArc = sc.isSolo ? Math.PI * 2 : Math.min(Math.PI * 1.15, 0.65 + rCnt * 0.12);
          receptors.forEach((rn, ri) => {
            const ru = sc.isSolo ? (ri / rCnt) : (rCnt === 1 ? 0 : (ri / (rCnt - 1)) - 0.5);
            const ra = sc.isSolo ? (ru * Math.PI * 2 + localPhase) : (inAng + ru * rArc);
            const rr = (46 + (ri % 2) * 16) * coreMul;
            rn.tx = sc.cx + Math.cos(ra) * rr;
            rn.ty = sc.cy + Math.sin(ra) * rr;
            rn.tz = 0;
            rn._dendriteBend = (ri % 2 === 0 ? 0.12 : -0.12);
          });
        }

        (hiddenWingNodes.get(w.wing) || []).forEach(hn => {
          hn.tx = sc.cx; hn.ty = sc.cy; hn.tz = 0;
        });
      });

      wings.forEach((w, i) => {
        if (somaCenters.has(w.wing)) return;
        const a = (i / nWings) * Math.PI * 2;
        const cx = Math.cos(a) * 440 * spread, cy = Math.sin(a) * 360 * spread;
        const wn = BY_ID.get('wing:' + w.wing);
        if (wn) { wn.tx = cx; wn.ty = cy; wn.tz = 0; }
        (hiddenWingNodes.get(w.wing) || []).forEach(hn => { hn.tx = cx; hn.ty = cy; hn.tz = 0; });
      });

    } else if (layout === 'dandelion') {
      // True Velocity-Verlet d3-force Obsidian Second-Brain Graph View Engine
      rebuildObsidianSim(!snap && !obsidianSimForceFresh, snap ? 155 : 105);
      obsidianSimForceFresh = false;
    }

    if (snap) {
      NODES.forEach(n => { n.x = n.tx; n.y = n.ty; n.z = n.tz; });
    }
  }

  // ---------------------------------------------------------------------------
  // TRUE D3-FORCE VELOCITY-VERLET OBSIDIAN SECOND-BRAIN ENGINE
  // ---------------------------------------------------------------------------
  let obsidianSimForceFresh = true;
  const obsidianSim = {
    active: false,
    alpha: 0,
    alphaTarget: 0,
    alphaDecay: 0.0228,
    velocityDecay: 0.38,
    nodes: [],
    indexById: new Map(),
    px: new Float64Array(0),
    py: new Float64Array(0),
    vx: new Float64Array(0),
    vy: new Float64Array(0),
    fx: new Float64Array(0),
    fy: new Float64Array(0),
    chg: new Float64Array(0),
    cfArr: new Float64Array(0),
    deg: new Float64Array(0),
    isOrphan: new Uint8Array(0),
    srcIdx: new Int32Array(0),
    tgtIdx: new Int32Array(0),
    linkDist: new Float64Array(0),
    linkStr: new Float64Array(0),
    renderEdges: [],
    adjMap: new Map(),
    wingRank: new Map(),
    apexNodeIds: new Set(),
    coreCount: 0,
    dragIdx: -1,
    timelapseActive: false,
    timelapseProgress: 1.0,
    timelapseOrder: [],
    visibleAtTime: null,
  };

  function isObsidianSkin(s) {
    return (s !== undefined ? s : skin) === 'obsidian';
  }

  function isObsidianMode() {
    // Strictly decouple Skin (visual theme) from Layout (spatial geometry):
    // Obsidian's matte canvas, palette, and Groups legend activate ONLY when Skin === 'obsidian'.
    return isObsidianSkin();
  }

  function rebuildObsidianSim(preserveCoords, prewarmTicks) {
    const visNodes = NODES.filter(isNodeVisible);
    const visSet = new Set(visNodes.map(n => n.id));
    const visEdges = EDGES.filter(e => isEdgeVisible(e, visSet));
    const N = visNodes.length;
    const obsStyle = tuneState.obsStyle || 'charcoal';
    const isCharcoalStyle = obsStyle === 'charcoal';
    const seed = tuneState.seed || 0;
    const distMul = (tuneState.obsDist || 1.0) * (tuneState.spread || 1.0);
    const repelMul = tuneState.obsRepel || 1.0;

    obsidianSim.active = true;
    obsidianSim.nodes = visNodes;
    obsidianSim.indexById = new Map(visNodes.map((n, i) => [n.id, i]));
    obsidianSim.dragIdx = -1;

    const px = new Float64Array(N);
    const py = new Float64Array(N);
    const vx = new Float64Array(N);
    const vy = new Float64Array(N);
    const fx = new Float64Array(N);
    const fy = new Float64Array(N);
    const chg = new Float64Array(N);
    const cfArr = new Float64Array(N);
    const deg = new Float64Array(N);
    const isOrphan = new Uint8Array(N);
    fx.fill(NaN);
    fy.fill(NaN);

    // Build MOC-centric physics links so 65-165 notes per hub pack into lush 4-6-ring dandelion spheres!
    const wingHubIdx = new Map();
    const sessionsByWing = new Map();
    visNodes.forEach((n, ni) => {
      if (n.kind === 'wing') wingHubIdx.set(n.wing, ni);
      else if (n.kind === 'session' && !isObsidianOrphanNode(n)) {
        if (!sessionsByWing.has(n.wing)) sessionsByWing.set(n.wing, []);
        sessionsByWing.get(n.wing).push(n);
      }
    });
    sessionsByWing.forEach(arr => arr.sort((a, b) => (b.turn_count || 0) - (a.turn_count || 0)));

    const simLinks = [];
    const seenPair = new Set();
    const pushLink = (si, ti, rest, str, layer, isOrphanPair) => {
      if (si === undefined || ti === undefined || si === ti) return;
      const k = si < ti ? (si + ':' + ti) : (ti + ':' + si);
      if (seenPair.has(k)) return;
      seenPair.add(k);
      simLinks.push({ si, ti, rest, str, layer: layer || 'structure', isOrphanPair: Boolean(isOrphanPair) });
      deg[si]++;
      deg[ti]++;
    };

    const allowStructure = filterState.layers.has('structure');
    const wingSize = new Map();
    visNodes.forEach(n => {
      if (n.wing && !isObsidianOrphanNode(n)) {
        wingSize.set(n.wing, (wingSize.get(n.wing) || 0) + 1);
      }
    });
    const sortedWings = (RAW.wings || []).slice().sort((a, b) =>
      ((wingSize.get(b.wing) || 0) - (wingSize.get(a.wing) || 0)) || String(a.wing).localeCompare(String(b.wing))
    );
    const wingRank = new Map(sortedWings.map((w, idx) => [w.wing, idx]));
    const apexNodeIds = new Set();
    obsidianSim.wingRank = wingRank;
    obsidianSim.apexNodeIds = apexNodeIds;

    const wCnt = sortedWings.length;
    const mainWingName = wCnt > 0 ? sortedWings[0].wing : null;
    const mainHubIdx = mainWingName ? wingHubIdx.get(mainWingName) : undefined;
    const superCount = wCnt <= 2 ? 1 : Math.min(3, Math.ceil(wCnt * 0.5));
    const superWings = new Set(sortedWings.slice(0, superCount).map(w => w.wing));
    const bottomSatWing = wCnt >= 4 ? sortedWings[wCnt - 1].wing : null;
    const upperMeshWings = sortedWings.slice(superCount, bottomSatWing ? wCnt - 1 : wCnt).map(w => w.wing);
    const useSuperCore = isCharcoalStyle && mainHubIdx !== undefined && wingHubIdx.size > 1;

    if (useSuperCore && allowStructure) {
      // Huddle the top-ranked wings into one cohesive center-left Super-Core nucleus
      sortedWings.slice(1, superCount).forEach(w => {
        const wi = wingHubIdx.get(w.wing);
        if (wi !== undefined && wi !== mainHubIdx) {
          pushLink(mainHubIdx, wi, 16 * distMul, 0.85, 'structure', false);
        }
      });
      // Asymmetric upper-right gossamer lattice + bottom lavender satellite cluster
      for (let ui = 0; ui < upperMeshWings.length; ui++) {
        const uIdx = wingHubIdx.get(upperMeshWings[ui]);
        if (uIdx !== undefined) {
          pushLink(mainHubIdx, uIdx, (140 + ui * 6) * distMul, 0.25, 'tunnels', false);
          if (ui > 0) {
            const prevIdx = wingHubIdx.get(upperMeshWings[ui - 1]);
            if (prevIdx !== undefined) pushLink(prevIdx, uIdx, 48 * distMul, 0.50, 'tunnels', false);
          }
        }
      }
      if (bottomSatWing) {
        const satIdx = wingHubIdx.get(bottomSatWing);
        const secondHubIdx = wCnt > 1 ? wingHubIdx.get(sortedWings[1].wing) : undefined;
        if (satIdx !== undefined) {
          pushLink(secondHubIdx !== undefined ? secondHubIdx : mainHubIdx, satIdx, 185 * distMul, 0.26, 'tunnels', false);
        }
      }
    } else if (!isCharcoalStyle && allowStructure && sortedWings.length >= 2) {
      // Sphere-cohesion cat's-cradle tension bridges between MOC hubs so all clusters pack into a 1:1 round sphere
      for (let ri = 0; ri < sortedWings.length; ri++) {
        const aIdx = wingHubIdx.get(sortedWings[ri].wing);
        const bIdx = wingHubIdx.get(sortedWings[(ri + 1) % sortedWings.length].wing);
        if (aIdx !== undefined && bIdx !== undefined) {
          pushLink(aIdx, bIdx, 108 * distMul, 0.16, 'tunnels', false);
        }
        if (ri >= 1 && mainHubIdx !== undefined && aIdx !== undefined) {
          pushLink(mainHubIdx, aIdx, (ri <= 2 ? 104 : 114) * distMul, 0.15, 'tunnels', false);
        }
      }
    }

    // In Midnight mode, Rank 2's top session acts as an outer-right electric-blue focal apex cone
    let rank2ApexIdx;
    if (obsStyle === 'midnight' && sortedWings.length >= 3) {
      const r2Wing = sortedWings[2].wing;
      const r2Top = (sessionsByWing.get(r2Wing) || [])[0];
      if (r2Top) {
        apexNodeIds.add(r2Top.id);
        rank2ApexIdx = obsidianSim.indexById.get(r2Top.id);
      }
    }

    visNodes.forEach((n, ni) => {
      if (n.kind === 'wing') return;
      if (isObsidianOrphanNode(n)) {
        isOrphan[ni] = 1;
        return;
      }
      if (!allowStructure) return;
      const wIdx = wingHubIdx.get(n.wing);
      const wRank = wingRank.has(n.wing) ? wingRank.get(n.wing) : 0;
      const fallbackWingIdx = wIdx !== undefined ? wIdx : (mainHubIdx !== undefined ? mainHubIdx : 0);
      const h = hashNum(n.id + ':moc:' + seed);
      const topList = sessionsByWing.get(n.wing) || [];

      if (n.kind === 'session') {
        const topRank = topList.indexOf(n);
        if (ni === rank2ApexIdx) {
          pushLink(fallbackWingIdx, ni, 64 * distMul, 0.52, 'structure', false);
          return;
        }
        const isCoreHub = isCharcoalStyle ? (topRank >= 0 && topRank <= 1) : (wRank === 1 && topRank === 0);
        const anchor = (useSuperCore && superWings.has(n.wing) && !isCoreHub) ? mainHubIdx : fallbackWingIdx;
        pushLink(anchor, ni, (isCoreHub ? 14 : (24 + h * 30)) * distMul, isCoreHub ? 0.76 : 0.36, 'structure', false);
      } else if (n.kind === 'entity') {
        pushLink(fallbackWingIdx, ni, (34 + h * 34) * distMul, 0.28, 'structure', false);
      } else {
        const topSes = topList[0];
        const topSesIdx = topSes ? obsidianSim.indexById.get(topSes.id) : undefined;
        if (!isCharcoalStyle && wRank === 0) {
          // Single centered Cobalt MOC hub inside Rank-0 golden dandelion sphere
          pushLink(fallbackWingIdx, ni, (18 + h * 58) * distMul, 0.30, 'structure', false);
        } else if (!isCharcoalStyle && wRank === 2 && rank2ApexIdx !== undefined) {
          // Royal-blue dandelion + secondary cat's-cradle cone pulled toward outer-right apex hub
          pushLink(fallbackWingIdx, ni, (18 + h * 56) * distMul, 0.28, 'structure', false);
          if (h > 0.54) {
            pushLink(rank2ApexIdx, ni, (34 + h * 28) * distMul, 0.18, 'structure', false);
          }
        } else {
          const useSesHub = topSesIdx !== undefined && (isCharcoalStyle ? h > 0.58 : (wRank === 1 ? h > 0.54 : h > 0.68));
          const hub = (useSuperCore && superWings.has(n.wing) && h < 0.55)
            ? mainHubIdx
            : (useSesHub ? topSesIdx : fallbackWingIdx);
          pushLink(hub, ni, (20 + h * 56) * distMul, 0.28, 'structure', false);
        }
        // Subtle secondary tether to parent session for sector cohesion without daisy breakdown
        if (n._parentSessionId && h < 0.26) {
          const psIdx = obsidianSim.indexById.get(n._parentSessionId);
          if (psIdx !== undefined && psIdx !== fallbackWingIdx && psIdx !== ni) {
            pushLink(psIdx, ni, 28 * distMul, 0.08, n.kind === 'decision' ? 'decisions' : 'structure', false);
          }
        }
      }
    });

    // Cross-wing KG, tunnel, and semantic similarity tension bridges (cat's-cradle triangles & cones)
    visEdges.forEach(e => {
      if (e.layer === 'kg' || e.layer === 'tunnels' || e.layer === 'similarity') {
        const si = obsidianSim.indexById.get(e.source);
        const ti = obsidianSim.indexById.get(e.target);
        if (si === undefined || ti === undefined || si === ti) return;
        const sa = visNodes[si], ta = visNodes[ti];
        if (isOrphan[si] || isOrphan[ti]) return;
        if (useSuperCore && sa.kind === 'wing' && ta.kind === 'wing') return;
        const cross = sa.wing !== ta.wing;
        pushLink(si, ti, (cross ? (isCharcoalStyle ? 124 : 102) : 44) * distMul, cross ? 0.14 : 0.22, e.layer, false);
      }
    });

    // No synthetic links between unrelated orphans: the halo shows only real, unlinked notes.

    const activeM = simLinks.length;
    const srcIdx = new Int32Array(activeM);
    const tgtIdx = new Int32Array(activeM);
    const linkDist = new Float64Array(activeM);
    const linkStr = new Float64Array(activeM);
    const renderEdges = [];
    const adjMap = new Map(visNodes.map(n => [n.id, []]));

    for (let k = 0; k < activeM; k++) {
      const l = simLinks[k];
      srcIdx[k] = l.si;
      tgtIdx[k] = l.ti;
      linkDist[k] = l.rest;
      linkStr[k] = l.str;
      const a = visNodes[l.si], b = visNodes[l.ti];
      const re = { source: a.id, target: b.id, a, b, layer: l.layer, isOrphanPair: l.isOrphanPair, _cx: 0, _cy: 0 };
      renderEdges.push(re);
      adjMap.get(a.id).push({ neighbor: b.id, edge: re });
      adjMap.get(b.id).push({ neighbor: a.id, edge: re });
    }

    let coreCount = 0;
    for (let i = 0; i < N; i++) {
      visNodes[i]._simDeg = deg[i];
      if (!isOrphan[i]) coreCount++;
    }
    obsidianSim.coreCount = Math.max(1, coreCount);

    // Seed organic non-symmetric wing positions based on style, dynamic wing rank & tuneState.seed
    const wingSeedPos = new Map();
    const seedRot = seed * 1.6180339;
    const midnightFixedAngles = [-Math.PI * 0.52, Math.PI * 0.82, Math.PI * 0.14, Math.PI * 0.56, -Math.PI * 0.80, -Math.PI * 0.18];
    sortedWings.forEach((w, rank) => {
      if (isCharcoalStyle) {
        let sx, sy;
        if (superWings.has(w.wing)) { sx = -68 + (rank % 3) * 16; sy = 26 + (rank % 2) * 14; }
        else if (w.wing === bottomSatWing) { sx = -18; sy = 215; }
        else { sx = 128 + (rank % 2) * 32; sy = -102 + (rank % 3) * 28; }
        wingSeedPos.set(w.wing, {
          x: sx * Math.cos(seedRot) - sy * Math.sin(seedRot),
          y: sx * Math.sin(seedRot) + sy * Math.cos(seedRot),
        });
      } else {
        const baseAng = rank < midnightFixedAngles.length
          ? midnightFixedAngles[rank]
          : ((rank / Math.max(1, sortedWings.length)) * Math.PI * 2 - 0.52);
        const ang = baseAng + seedRot;
        const rr = rank === 0 ? 48 : (rank <= 2 ? 102 : 118);
        wingSeedPos.set(w.wing, { x: Math.cos(ang) * rr, y: Math.sin(ang) * rr });
      }
    });

    const repelBase = (obsStyle === 'midnight' ? 25 : 23) * repelMul;
    const centerCoreBase = obsStyle === 'midnight' ? 0.182 : 0.11;
    const orphanScale = Math.pow(Math.max(0.20, Math.min(1.15, obsidianSim.coreCount / 420)), 0.45);

    for (let i = 0; i < N; i++) {
      const n = visNodes[i];
      const orph = isOrphan[i] === 1;
      const h1 = hashNum(n.id + ':ox:' + seed);
      const h2 = hashNum(n.id + ':oy:' + seed);
      const h3 = hashNum(n.id + ':oc:' + seed);

      if (orph) {
        chg[i] = -repelBase * (0.45 + h3 * 1.15);
        cfArr[i] = (0.072 + (h2 - 0.5) * 0.022) * orphanScale;
      } else {
        chg[i] = -repelBase * (0.58 + 0.24 * Math.sqrt(deg[i]));
        cfArr[i] = centerCoreBase;
      }

      if (preserveCoords && n._obsReady && Number.isFinite(n.x) && Number.isFinite(n.y)) {
        px[i] = n.x;
        py[i] = n.y;
      } else if (preserveCoords && n._parentSessionId && BY_ID.has(n._parentSessionId) && BY_ID.get(n._parentSessionId)._obsReady) {
        const pn = BY_ID.get(n._parentSessionId);
        const hA = hashNum(n.id + ':sp:' + seed) * Math.PI * 2;
        px[i] = pn.x + Math.cos(hA) * 14;
        py[i] = pn.y + Math.sin(hA) * 14;
      } else if (orph) {
        const a = h1 * Math.PI * 2;
        const r = 320 + h2 * 70;
        px[i] = Math.cos(a) * r;
        py[i] = Math.sin(a) * r;
      } else {
        const ws = wingSeedPos.get(n.wing) || { x: 0, y: 0 };
        const a = h1 * Math.PI * 2;
        const r = n.kind === 'wing' ? 4 : (14 + h2 * 44);
        px[i] = ws.x + Math.cos(a) * r;
        py[i] = ws.y + Math.sin(a) * r;
      }
      if (moveMode) {
        const off = getNodeOffset(n.id);
        if (Math.abs(off.dx) > 0.01 || Math.abs(off.dy) > 0.01) {
          fx[i] = px[i];
          fy[i] = py[i];
        }
      }
    }

    obsidianSim.px = px;
    obsidianSim.py = py;
    obsidianSim.vx = vx;
    obsidianSim.vy = vy;
    obsidianSim.fx = fx;
    obsidianSim.fy = fy;
    obsidianSim.chg = chg;
    obsidianSim.cfArr = cfArr;
    obsidianSim.deg = deg;
    obsidianSim.isOrphan = isOrphan;
    obsidianSim.srcIdx = srcIdx;
    obsidianSim.tgtIdx = tgtIdx;
    obsidianSim.linkDist = linkDist;
    obsidianSim.linkStr = linkStr;
    obsidianSim.renderEdges = renderEdges;
    obsidianSim.adjMap = adjMap;
    obsidianSim.alpha = preserveCoords ? Math.max(obsidianSim.alpha, 0.52) : 1.0;

    if (prewarmTicks > 0 && N > 0) {
      stepObsidianSim(prewarmTicks);
    } else {
      syncObsidianNodeCoords();
    }
  }

  function syncObsidianNodeCoords() {
    const { nodes, px, py } = obsidianSim;
    for (let i = 0; i < nodes.length; i++) {
      const n = nodes[i];
      n.x = px[i];
      n.y = py[i];
      n.z = 0;
      n.tx = px[i];
      n.ty = py[i];
      n.tz = 0;
      n._obsReady = true;
    }
  }

  function stepObsidianSim(ticks) {
    const N = obsidianSim.nodes.length;
    if (N === 0) return;
    const { px, py, vx, vy, fx, fy, chg, cfArr, deg, srcIdx, tgtIdx, linkDist, linkStr } = obsidianSim;
    const M = srcIdx.length;
    const centerMul = tuneState.obsCenter || 1.0;
    const velDecay = 1 - obsidianSim.velocityDecay;
    const alphaDecay = obsidianSim.alphaDecay;
    const alphaTarget = obsidianSim.alphaTarget;
    let alpha = obsidianSim.alpha;

    for (let step = 0; step < ticks; step++) {
      alpha += (alphaTarget - alpha) * alphaDecay;

      // 1. ForceX(0) + ForceY(0) radial center gravity
      for (let i = 0; i < N; i++) {
        const cf = cfArr[i] * centerMul;
        vx[i] -= px[i] * cf * alpha;
        vy[i] -= py[i] * cf * alpha;
      }

      // 2. ForceManyBody (Coulomb all-pairs N-body repulsion over Float64Arrays)
      for (let i = 0; i < N; i++) {
        const xi = px[i], yi = py[i], ci = chg[i];
        for (let j = i + 1; j < N; j++) {
          let dx = px[j] - xi;
          let dy = py[j] - yi;
          if (dx === 0 && dy === 0) {
            dx = ((i & 1) ? 0.12 : -0.12);
            dy = ((j & 1) ? 0.12 : -0.12);
          }
          const d2 = Math.max(36, dx * dx + dy * dy);
          const w = alpha / d2;
          vx[j] -= dx * ci * w;
          vy[j] -= dy * ci * w;
          vx[i] += dx * chg[j] * w;
          vy[i] += dy * chg[j] * w;
        }
      }

      // 3. ForceLink (Hooke springs with exact d3-force degree-weighted bias)
      for (let k = 0; k < M; k++) {
        const si = srcIdx[k], ti = tgtIdx[k];
        let dx = px[ti] + vx[ti] - px[si] - vx[si];
        let dy = py[ti] + vy[ti] - py[si] - vy[si];
        let l = Math.hypot(dx, dy);
        if (l < 1e-4) { dx = 0.1; dy = 0.1; l = 0.14142; }
        const diff = ((l - linkDist[k]) / l) * alpha * linkStr[k];
        dx *= diff;
        dy *= diff;
        const bias = deg[si] / (deg[si] + deg[ti]);
        vx[ti] -= dx * bias;
        vy[ti] -= dy * bias;
        vx[si] += dx * (1 - bias);
        vy[si] += dy * (1 - bias);
      }

      // 4. Velocity-Verlet integration + pinned fx/fy lock
      for (let i = 0; i < N; i++) {
        if (Number.isFinite(fx[i]) && Number.isFinite(fy[i])) {
          px[i] = fx[i];
          py[i] = fy[i];
          vx[i] = 0;
          vy[i] = 0;
        } else {
          vx[i] *= velDecay;
          vy[i] *= velDecay;
          px[i] += vx[i];
          py[i] += vy[i];
        }
      }
    }
    obsidianSim.alpha = alpha;
    syncObsidianNodeCoords();
  }

  function startObsidianTimelapse() {
    if (layout !== 'dandelion') {
      applyLayout('dandelion');
    }
    motionPaused = false;
    btnMotion.textContent = '⏸';
    btnMotion.classList.remove('active');

    // Temporarily clear timelapse filter to collect full chronological visible order
    obsidianSim.timelapseActive = false;
    obsidianSim.visibleAtTime = null;
    const allVis = NODES.filter(isNodeVisible);
    const kindPri = k => (k === 'wing' ? 0 : (k === 'session' ? 1 : (k === 'entity' ? 2 : (k === 'decision' ? 3 : 4))));
    allVis.sort((a, b) => {
      const da = a.date || '9999-99-99';
      const db = b.date || '9999-99-99';
      if (da !== db) return da.localeCompare(db);
      return kindPri(a.kind) - kindPri(b.kind);
    });
    allVis.forEach(n => { n._obsReady = false; });
    obsidianSim.timelapseOrder = allVis.map(n => n.id);
    obsidianSim.timelapseProgress = Math.min(1, Math.max(0.03, (RAW.wings ? RAW.wings.length : 6) / Math.max(1, allVis.length)));
    obsidianSim.timelapseActive = true;
    const cut = Math.max(1, Math.ceil(obsidianSim.timelapseProgress * obsidianSim.timelapseOrder.length));
    obsidianSim.visibleAtTime = new Set(obsidianSim.timelapseOrder.slice(0, cut));
    rebuildObsidianSim(false, 12);
    obsidianSim.alpha = 0.92;
    obsidianSim.alphaTarget = 0.25;
    if (btnObsTimelapse) btnObsTimelapse.textContent = '⏸ Running Timelapse…';
    if (btnObsTimelapseHud) btnObsTimelapseHud.classList.add('active');
    fitVisibleCamera();
  }

  function stopObsidianTimelapse() {
    obsidianSim.timelapseActive = false;
    obsidianSim.timelapseProgress = 1.0;
    obsidianSim.visibleAtTime = null;
    obsidianSim.alphaTarget = 0;
    if (btnObsTimelapse) btnObsTimelapse.textContent = '🪄 Timelapse Growth';
    if (btnObsTimelapseHud) btnObsTimelapseHud.classList.remove('active');
  }

  // ---------------------------------------------------------------------------
  // PROJECTION & SKIN RENDERING (60 FPS Canvas2D)
  // ---------------------------------------------------------------------------
  function is3DMode() {
    return layout === 'force3d';
  }

  function projectPoint(x, y, z) {
    const cyMid = (hudTopPx + (H - hudBottomPx)) * 0.5;
    if (is3DMode()) {
      const cy = Math.cos(rotY), sy = Math.sin(rotY);
      const cx = Math.cos(rotX), sx = Math.sin(rotX);
      const x1 = x * cy - z * sy;
      const z1 = x * sy + z * cy;
      const y2 = y * cx - z1 * sx;
      const z2 = y * sx + z1 * cx;
      const fov = 680;
      const depth = Math.max(180, fov + z2);
      const s = (fov / depth) * zoom;
      return { px: W * 0.5 + panX + x1 * s, py: cyMid + panY + y2 * s, pz: z2, scale: s };
    }
    return { px: W * 0.5 + panX + x * zoom, py: cyMid + panY + y * zoom, pz: 0, scale: zoom };
  }

  function updateNodePositions() {
    if (layout === 'dandelion' && obsidianSim.active) {
      NODES.forEach(n => {
        const p = projectPoint(n.x, n.y, 0);
        n.px = p.px; n.py = p.py; n.pz = 0; n.scale = p.scale;
      });
      return;
    }
    const is3d = is3DMode();
    const isOrbital = layout === 'orbital';
    NODES.forEach((n, idx) => {
      const off = getNodeOffset(n.id);
      const goalX = n.tx + off.dx;
      const goalY = n.ty + off.dy;
      const goalZ = n.tz + off.dz;
      const isDragged = draggedGroup && draggedGroup.memberSet.has(n.id);
      const k = isDragged ? 0.65 : 0.16;
      n.x += (goalX - n.x) * k;
      n.y += (goalY - n.y) * k;
      n.z += (goalZ - n.z) * k;
      const spd = tuneState.speed;
      const drift = (motionPaused || spd <= 0.001 || isDragged || isOrbital || layout === 'dandelion' || isObsidianSkin()) ? 0 : Math.min(1.65, 0.45 + spd * 0.55);
      const dx = drift * Math.sin(t * 0.75 + idx * 0.9) * (is3d ? 2.6 : 1.1);
      const dy = drift * Math.cos(t * 0.65 + idx * 0.8) * (is3d ? 2.6 : 1.1);
      const p = projectPoint(n.x + dx, n.y + dy, n.z);
      n.px = p.px; n.py = p.py; n.pz = p.pz; n.scale = p.scale;
    });
  }

  function nodeColor(n) {
    if (skin === 'astrolabe') {
      if (n.kind === 'wing') return '#f5d08a';
      if (n.kind === 'decision') return '#e5a95c';
      if (n.kind === 'handoff') return '#d4e2c2';
      if (n.kind === 'entity') return '#f3c6a5';
      return '#dfd7c8';
    }
    if (skin === 'blueprint') {
      if (n.kind === 'decision') return '#fbbf24';
      if (n.kind === 'handoff') return '#34d399';
      if (n.kind === 'entity') return '#f472b6';
      return '#22d3ee';
    }
    if (skin === 'cyber') {
      if (n.kind === 'decision') return '#ffb800';
      if (n.kind === 'handoff') return '#39ff14';
      if (n.kind === 'entity') return '#ff2bd6';
      return n.neon || '#00f5ff';
    }
    if (n.kind === 'decision') return '#f59e0b';
    if (n.kind === 'handoff') return '#34d399';
    if (n.kind === 'entity') return '#f472b6';
    return n.hue || '#38bdf8';
  }

  function drawHex(x, y, r) {
    ctx.beginPath();
    for (let i = 0; i < 6; i++) {
      const a = (Math.PI / 3) * i - Math.PI / 6;
      const hx = x + Math.cos(a) * r;
      const hy = y + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(hx, hy); else ctx.lineTo(hx, hy);
    }
    ctx.closePath();
  }

  function drawDiamond(x, y, r) {
    ctx.beginPath();
    ctx.moveTo(x, y - r * 1.15);
    ctx.lineTo(x + r * 1.15, y);
    ctx.lineTo(x, y + r * 1.15);
    ctx.lineTo(x - r * 1.15, y);
    ctx.closePath();
  }

  function drawIsoCube(x, y, s, topCol, leftCol, rightCol, strokeCol) {
    ctx.save();
    const h = s * 0.55;
    ctx.lineWidth = 1.2;
    ctx.strokeStyle = strokeCol;

    ctx.beginPath();
    ctx.moveTo(x, y - s); ctx.lineTo(x + s, y - h); ctx.lineTo(x, y); ctx.lineTo(x - s, y - h);
    ctx.closePath();
    ctx.fillStyle = topCol; ctx.fill(); ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(x - s, y - h); ctx.lineTo(x, y); ctx.lineTo(x, y + s * 0.9); ctx.lineTo(x - s, y + h * 0.75);
    ctx.closePath();
    ctx.fillStyle = leftCol; ctx.fill(); ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(x + s, y - h); ctx.lineTo(x, y); ctx.lineTo(x, y + s * 0.9); ctx.lineTo(x + s, y + h * 0.75);
    ctx.closePath();
    ctx.fillStyle = rightCol; ctx.fill(); ctx.stroke();
    ctx.restore();
  }

  function drawBackground() {
    if (skin === 'nebula') {
      const g = ctx.createRadialGradient(W * 0.5, H * 0.5, 30, W * 0.5, H * 0.5, Math.max(W, H) * 0.78);
      g.addColorStop(0, '#0b1024');
      g.addColorStop(0.58, '#050814');
      g.addColorStop(1, '#02040a');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const glowMul = Math.max(0.45, Math.min(1.55, tuneState.glow));
      NODES.filter(n => n.kind === 'wing' && isNodeVisible(n)).forEach(w => {
        const rad = Math.max(70, 150 * Math.min(1.5, w.scale)) * glowMul;
        const spr = getGlowSprite(w.hue || '#38bdf8', 0.0);
        ctx.globalAlpha = 0.22;
        ctx.drawImage(spr, w.px - rad, w.py - rad, rad * 2, rad * 2);
      });
      ctx.globalAlpha = 1.0;
      STARS.forEach(s => {
        const tw = 0.20 + 0.38 * Math.abs(Math.sin(t * 0.8 + s.phase));
        ctx.fillStyle = `rgba(226,232,240,${tw})`;
        ctx.beginPath(); ctx.arc(s.u * W, s.v * H, s.r, 0, Math.PI * 2); ctx.fill();
      });
      ctx.restore();
    } else if (skin === 'supermemory') {
      ctx.fillStyle = '#09090d';
      ctx.fillRect(0, 0, W, H);
      const smPat = getDotGridPattern(24, 0.85, 'rgba(148,163,184,0.18)');
      if (smPat) {
        ctx.fillStyle = smPat;
        ctx.fillRect(0, 0, W, H);
      }
      const g = ctx.createRadialGradient(W * 0.22, H * 0.25, 10, W * 0.22, H * 0.25, 380);
      g.addColorStop(0, 'rgba(56,189,248,0.09)');
      g.addColorStop(1, 'transparent');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);
    } else if (skin === 'blueprint') {
      const g = ctx.createLinearGradient(0, 0, 0, H);
      g.addColorStop(0, '#041426'); g.addColorStop(1, '#020b16');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = 'rgba(34,211,238,0.08)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = 0; x < W; x += 30) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
      for (let y = 0; y < H; y += 30) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
      ctx.stroke();

      // Depth-sorted, filter-aware 3D CAD decks in 3D Force, or schematic crosshairs in 2D Blueprint
      if (is3DMode()) {
        const visWingSet = new Set();
        NODES.forEach(n => { if (n.wing && isNodeVisible(n)) visWingSet.add(n.wing); });
        const padDrawList = (LAYOUT_GUIDES.pads || [])
          .filter(pad => visWingSet.has(pad.wing))
          .map(pad => {
            const wOff = getNodeOffset('wing:' + pad.wing);
            const pcx = pad.cx + wOff.dx;
            const pDeckY = pad.deckY + wOff.dy;
            const pcz = pad.cz + wOff.dz;
            const centerP = projectPoint(pcx, pDeckY, pcz);
            return { pad, pcx, pDeckY, pcz, centerPz: centerP.pz };
          })
          .sort((a, b) => b.centerPz - a.centerPz);

        padDrawList.forEach(({ pad, pcx, pDeckY, pcz }) => {
          const hx = pad.halfX, hz = pad.halfZ;
          const c0 = projectPoint(pcx - hx, pDeckY, pcz - hz);
          const c1 = projectPoint(pcx + hx, pDeckY, pcz - hz);
          const c2 = projectPoint(pcx + hx, pDeckY, pcz + hz);
          const c3 = projectPoint(pcx - hx, pDeckY, pcz + hz);
          const corners = [c0, c1, c2, c3];

          ctx.save();
          ctx.beginPath();
          corners.forEach((p, idx) => idx === 0 ? ctx.moveTo(p.px, p.py) : ctx.lineTo(p.px, p.py));
          ctx.closePath();
          ctx.fillStyle = 'rgba(6, 182, 212, 0.065)';
          ctx.fill();

          // Subtle 2x2 CAD sub-grid
          const midN = projectPoint(pcx, pDeckY, pcz - hz);
          const midS = projectPoint(pcx, pDeckY, pcz + hz);
          const midW = projectPoint(pcx - hx, pDeckY, pcz);
          const midE = projectPoint(pcx + hx, pDeckY, pcz);
          ctx.strokeStyle = 'rgba(34, 211, 238, 0.12)';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(midN.px, midN.py); ctx.lineTo(midS.px, midS.py);
          ctx.moveTo(midW.px, midW.py); ctx.lineTo(midE.px, midE.py);
          ctx.stroke();

          // Outer deck perimeter
          ctx.beginPath();
          corners.forEach((p, idx) => idx === 0 ? ctx.moveTo(p.px, p.py) : ctx.lineTo(p.px, p.py));
          ctx.closePath();
          ctx.strokeStyle = 'rgba(34, 211, 238, 0.36)';
          ctx.lineWidth = 1.1;
          ctx.stroke();

          // Brighter cyan corner L-brackets
          ctx.strokeStyle = 'rgba(103, 232, 249, 0.82)';
          ctx.lineWidth = 1.6;
          for (let i = 0; i < 4; i++) {
            const p = corners[i];
            const prev = corners[(i + 3) % 4];
            const next = corners[(i + 1) % 4];
            const dPrev = Math.hypot(prev.px - p.px, prev.py - p.py) || 1;
            const dNext = Math.hypot(next.px - p.px, next.py - p.py) || 1;
            const b1 = Math.min(0.22, 12 / dPrev);
            const b2 = Math.min(0.22, 12 / dNext);
            ctx.beginPath();
            ctx.moveTo(p.px + (prev.px - p.px) * b1, p.py + (prev.py - p.py) * b1);
            ctx.lineTo(p.px, p.py);
            ctx.lineTo(p.px + (next.px - p.px) * b2, p.py + (next.py - p.py) * b2);
            ctx.stroke();
          }

          if (labelMode !== 'off') {
            const frontLeft = corners.reduce((best, p) => (
              (p.py - p.px * 0.45) > (best.py - best.px * 0.45) ? p : best
            ), corners[0]);
            ctx.fillStyle = 'rgba(103, 232, 249, 0.72)';
            ctx.font = '600 10.5px Consolas, ui-monospace, monospace';
            ctx.textAlign = 'left';
            ctx.textBaseline = 'top';
            ctx.fillText(`${pad.tag} // ${pad.wing}`, frontLeft.px + 6, frontLeft.py + 5);
          }
          ctx.restore();
        });
      } else {
        const cyMid = (hudTopPx + (H - hudBottomPx)) * 0.5;
        const ax = W * 0.5 + panX;
        const ay = cyMid + panY;
        ctx.save();
        ctx.strokeStyle = 'rgba(34, 211, 238, 0.14)';
        ctx.lineWidth = 1;
        ctx.setLineDash([6, 6]);
        ctx.beginPath();
        ctx.moveTo(0, ay); ctx.lineTo(W, ay);
        ctx.moveTo(ax, 0); ctx.lineTo(ax, H);
        ctx.stroke();
        ctx.setLineDash([]);
        const step = Math.max(24, 48 * zoom);
        ctx.strokeStyle = 'rgba(103, 232, 249, 0.22)';
        ctx.beginPath();
        for (let d = step; d < Math.max(W, H); d += step) {
          const tick = (Math.round(d / step) % 2 === 0) ? 5 : 3;
          if (ax + d < W) { ctx.moveTo(ax + d, ay - tick); ctx.lineTo(ax + d, ay + tick); }
          if (ax - d > 0) { ctx.moveTo(ax - d, ay - tick); ctx.lineTo(ax - d, ay + tick); }
          if (ay + d < H) { ctx.moveTo(ax - tick, ay + d); ctx.lineTo(ax + tick, ay + d); }
          if (ay - d > 0) { ctx.moveTo(ax - tick, ay - d); ctx.lineTo(ax + tick, ay - d); }
        }
        ctx.stroke();
        const compassR = Math.min(W, H) * 0.22 * Math.min(1.4, Math.max(0.6, zoom));
        ctx.strokeStyle = 'rgba(34, 211, 238, 0.11)';
        ctx.beginPath(); ctx.arc(ax, ay, compassR, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath();
        for (let deg = 0; deg < 360; deg += 45) {
          const rad = (deg * Math.PI) / 180;
          const rIn = compassR - 4, rOut = compassR + (deg % 90 === 0 ? 7 : 4);
          ctx.moveTo(ax + Math.cos(rad) * rIn, ay + Math.sin(rad) * rIn);
          ctx.lineTo(ax + Math.cos(rad) * rOut, ay + Math.sin(rad) * rOut);
        }
        ctx.stroke();
        ctx.restore();
      }
      // Subtle moving holographic scanline
      const scanY = (t * 48) % H;
      const sg = ctx.createLinearGradient(0, scanY - 22, 0, scanY + 22);
      sg.addColorStop(0, 'transparent');
      sg.addColorStop(0.5, 'rgba(34,211,238,0.11)');
      sg.addColorStop(1, 'transparent');
      ctx.fillStyle = sg;
      ctx.fillRect(0, scanY - 22, W, 44);
    } else if (skin === 'brain') {
      const g = ctx.createRadialGradient(W * 0.5, H * 0.5, 20, W * 0.5, H * 0.5, Math.max(W, H) * 0.72);
      g.addColorStop(0, '#130926'); g.addColorStop(0.58, '#070312'); g.addColorStop(1, '#020107');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

      // Project 3D Dual-Hemisphere Cortical Contour Ribbons + Corpus Callosum Bridge (zero loose fake-node dots, 60 FPS)
      ctx.save();
      const is3d = is3DMode();
      const cyMid = (hudTopPx + (H - hudBottomPx)) * 0.5;
      const projBrainPt = pt => {
        if (is3d) return projectPoint(pt.x, pt.y, pt.z);
        const s = zoom * 0.92;
        const rx = 0.24, ry = Math.sin(t * 0.22) * 0.10;
        const cyR = Math.cos(ry), syR = Math.sin(ry);
        const cxR = Math.cos(rx), sxR = Math.sin(rx);
        const x1 = pt.x * cyR - pt.z * syR;
        const z1 = pt.x * syR + pt.z * cyR;
        const y2 = pt.y * cxR - z1 * sxR;
        const z2 = pt.y * sxR + z1 * cxR;
        return { px: W * 0.5 + panX + x1 * s, py: cyMid + panY + y2 * s, pz: z2, scale: s };
      };
      const glowMul = Math.max(0.45, Math.min(1.5, tuneState.glow));
      BRAIN_RIBBONS.forEach(rb => {
        const pts = rb.pts.map(projBrainPt);
        const midP = pts[pts.length >> 1];
        const depthFade = is3d ? Math.max(0.32, Math.min(1.0, (midP.scale / Math.max(0.25, zoom)) * 0.96)) : 0.68;
        const kindWeight = rb.kind === 'rim' ? 0.36 : (rb.kind === 'callosum' ? 0.34 : (rb.kind === 'long' ? 0.27 : 0.19));
        const baseA = kindWeight * depthFade * glowMul;
        ctx.strokeStyle = rb.hemi < 0
          ? `rgba(56, 189, 248, ${Math.min(0.62, baseA).toFixed(3)})`
          : (rb.hemi > 0
            ? `rgba(192, 132, 252, ${Math.min(0.62, baseA).toFixed(3)})`
            : `rgba(244, 114, 182, ${Math.min(0.56, baseA).toFixed(3)})`);
        ctx.lineWidth = rb.kind === 'rim' ? 1.65 : (rb.kind === 'long' ? 1.3 : 1.0);
        ctx.beginPath();
        for (let i = 0; i < pts.length; i++) {
          if (i === 0) ctx.moveTo(pts[i].px, pts[i].py);
          else ctx.lineTo(pts[i].px, pts[i].py);
        }
        ctx.stroke();
      });
      STARS.forEach((s, i) => {
        if (i % 2 !== 0) return;
        const tw = 0.15 + 0.28 * Math.abs(Math.sin(t * 0.7 + s.phase));
        ctx.fillStyle = i % 4 === 0 ? `rgba(192,132,252,${tw})` : `rgba(56,189,248,${tw})`;
        ctx.beginPath(); ctx.arc(s.u * W, s.v * H, s.r, 0, Math.PI * 2); ctx.fill();
      });
      ctx.restore();
    } else if (skin === 'astrolabe') {
      const g = ctx.createRadialGradient(W * 0.5, H * 0.5, 20, W * 0.5, H * 0.5, Math.max(W, H) * 0.75);
      g.addColorStop(0, '#161310'); g.addColorStop(1, '#090807');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
      const cx = W * 0.5 + panX, cy = ((hudTopPx + (H - hudBottomPx)) * 0.5) + panY;
      [0.22, 0.42, 0.64, 0.86].forEach((r, idx) => {
        const rx = Math.min(W * 0.44, 410) * r * zoom;
        const ry = Math.min(H * 0.42, 310) * r * zoom;
        ctx.beginPath();
        ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
        ctx.strokeStyle = idx === 3 ? 'rgba(217,178,108,0.22)' : 'rgba(217,178,108,0.12)';
        ctx.lineWidth = 1; ctx.stroke();
      });
      ctx.strokeStyle = 'rgba(217,178,108,0.09)';
      ctx.beginPath();
      ctx.moveTo(cx - 430 * zoom, cy); ctx.lineTo(cx + 430 * zoom, cy);
      ctx.moveTo(cx, cy - 320 * zoom); ctx.lineTo(cx, cy + 320 * zoom);
      ctx.stroke();
    } else if (skin === 'cyber') {
      ctx.fillStyle = '#030508'; ctx.fillRect(0, 0, W, H);
      ctx.strokeStyle = 'rgba(0,245,255,0.06)'; ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = 0; x < W; x += 38) { ctx.moveTo(x, 0); ctx.lineTo(x, H); }
      for (let y = 0; y < H; y += 38) { ctx.moveTo(0, y); ctx.lineTo(W, y); }
      ctx.stroke();
      const cx = W * 0.5 + panX, cy = ((hudTopPx + (H - hudBottomPx)) * 0.5) + panY;
      const ang = (t * 0.55) % (Math.PI * 2);
      ctx.save();
      ctx.beginPath(); ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, Math.max(W, H) * 0.48, ang - 0.35, ang);
      ctx.closePath();
      ctx.fillStyle = 'rgba(0,245,255,0.045)';
      ctx.fill();
      ctx.restore();
    } else if (skin === 'dendrites') {
      const g = ctx.createRadialGradient(W * 0.5, H * 0.5, 24, W * 0.5, H * 0.5, Math.max(W, H) * 0.78);
      g.addColorStop(0, '#091420');
      g.addColorStop(0.58, '#040911');
      g.addColorStop(1, '#020408');
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);

      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      const glowMul = Math.max(0.35, Math.min(1.65, tuneState.glow));
      NODES.filter(n => n.kind === 'wing' && isNodeVisible(n)).forEach(w => {
        const rad = Math.max(68, 140 * Math.min(1.5, w.scale)) * glowMul;
        const spr = getGlowSprite(w.hue || '#2dd4bf', 0.0);
        ctx.globalAlpha = 0.24;
        ctx.drawImage(spr, w.px - rad, w.py - rad, rad * 2, rad * 2);
      });
      ctx.globalAlpha = 1.0;
      STARS.forEach((s, i) => {
        const tw = (0.14 + 0.32 * Math.abs(Math.sin(t * 0.65 + s.phase))) * Math.min(1.3, glowMul);
        const fx = (s.u * W + Math.sin(t * 0.25 + i) * 8 + W) % W;
        const fy = (s.v * H + Math.cos(t * 0.22 + i) * 8 + H) % H;
        ctx.fillStyle = i % 3 === 0 ? `rgba(45,212,191,${tw})` : (i % 3 === 1 ? `rgba(56,189,248,${tw})` : `rgba(192,132,252,${tw * 0.8})`);
        ctx.beginPath(); ctx.arc(fx, fy, s.r * 1.15, 0, Math.PI * 2); ctx.fill();
      });
      ctx.restore();
    } else if (isObsidianSkin()) {
      // Authentic Obsidian Second-Brain tactile dark canvas (Classic Charcoal #1e1e1e / Midnight Cosmos / Slate Graphite)
      const obsStyle = tuneState.obsStyle || 'charcoal';
      const g = ctx.createRadialGradient(W * 0.5, H * 0.5, 24, W * 0.5, H * 0.5, Math.max(W, H) * 0.78);
      if (obsStyle === 'midnight') {
        g.addColorStop(0, '#0f121d');
        g.addColorStop(0.58, '#080a11');
        g.addColorStop(1, '#040509');
      } else if (obsStyle === 'project') {
        g.addColorStop(0, '#1d1f27');
        g.addColorStop(0.62, '#14151b');
        g.addColorStop(1, '#0d0e13');
      } else {
        // Warm neutral Obsidian Classic Charcoal — zero blue cast!
        g.addColorStop(0, '#232428');
        g.addColorStop(0.62, '#1b1c20');
        g.addColorStop(1, '#141518');
      }
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);

      const dotCol = obsStyle === 'midnight'
        ? 'rgba(148, 163, 184, 0.065)'
        : (obsStyle === 'project' ? 'rgba(226, 232, 240, 0.055)' : 'rgba(255, 255, 255, 0.055)');
      const obsPat = getDotGridPattern(26, 0.85, dotCol);
      if (obsPat) {
        const ox = ((panX % 26) + 26) % 26;
        const oy = ((panY % 26) + 26) % 26;
        ctx.save();
        ctx.translate(ox - 26, oy - 26);
        ctx.fillStyle = obsPat;
        ctx.fillRect(0, 0, W + 52, H + 52);
        ctx.restore();
      }
    }

    // Draw Layout-specific subtle structural guides (Timeline lanes/ticks, Radial rings, Tree tiers)
    drawLayoutGuides();
  }

  function drawLayoutGuides() {
    ctx.save();
    const guideStroke = skin === 'astrolabe' ? 'rgba(217,178,108,0.20)' : 'rgba(148,163,184,0.16)';
    const guideText = skin === 'astrolabe' ? 'rgba(229,190,117,0.72)' : 'rgba(148,163,184,0.65)';
    ctx.font = '11px Consolas, ui-monospace, monospace';

    if (layout === 'orbital') {
      (LAYOUT_GUIDES.orbits || []).forEach(orb => {
        let cx = orb.cx, cy = orb.cy;
        if (orb.anchorId) {
          const an = BY_ID.get(orb.anchorId);
          if (!an || !isNodeVisible(an)) return;
          cx = an.x; cy = an.y;
        }
        const p = projectPoint(cx, cy, 0);
        const rr = orb.r * zoom;
        if (rr < 8) return;
        ctx.beginPath();
        ctx.arc(p.px, p.py, rr, 0, Math.PI * 2);
        if (orb.kind === 'macro') {
          ctx.strokeStyle = skin === 'astrolabe' ? 'rgba(217,178,108,0.16)' : 'rgba(148,163,184,0.12)';
          ctx.lineWidth = 1;
          ctx.setLineDash([6, 8]);
          ctx.stroke();
        } else if (orb.kind === 'wing') {
          const isDragWing = draggedGroup && draggedGroup.wingName === orb.label;
          ctx.strokeStyle = skin === 'astrolabe' ? 'rgba(245,208,138,0.34)'
            : (skin === 'blueprint' ? 'rgba(34,211,238,0.38)' : (orb.color + (isDragWing ? 'aa' : '44')));
          ctx.lineWidth = isDragWing ? 2.0 : 1.25;
          ctx.setLineDash([4, 5]);
          ctx.stroke();
          // Subtle inner glow ring for planetary clarity
          ctx.setLineDash([]);
          ctx.fillStyle = skin === 'astrolabe' ? 'rgba(217,178,108,0.03)' : (orb.color + (isDragWing ? '14' : '08'));
          ctx.fill();
        } else if (orb.kind === 'session' && filterState.kinds.has('decision') && filterState.layers.has('decisions')) {
          ctx.strokeStyle = skin === 'astrolabe' ? 'rgba(229,169,92,0.28)' : 'rgba(245,158,11,0.24)';
          ctx.lineWidth = 1;
          ctx.setLineDash([2, 4]);
          ctx.stroke();
        }
        ctx.setLineDash([]);
      });
    } else if (layout === 'timeline') {
      LAYOUT_GUIDES.lanes.forEach(ln => {
        const p = projectPoint(0, ln.y, 0);
        ctx.strokeStyle = guideStroke;
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 6]);
        ctx.beginPath(); ctx.moveTo(24, p.py); ctx.lineTo(W - 24, p.py); ctx.stroke();
      });
      ctx.setLineDash([]);
      LAYOUT_GUIDES.ticks.forEach(tk => {
        const p = projectPoint(tk.x, 0, 0);
        const topY = Math.max(24, hudTopPx + 4);
        const botY = Math.min(H - 24, H - hudBottomPx - 4);
        ctx.strokeStyle = 'rgba(148,163,184,0.10)';
        ctx.beginPath(); ctx.moveTo(p.px, topY); ctx.lineTo(p.px, botY); ctx.stroke();
        if (labelMode !== 'off') {
          ctx.fillStyle = guideText;
          ctx.textAlign = 'center';
          ctx.fillText(tk.label, p.px, topY + 12);
        }
      });
    } else if (layout === 'radial') {
      const c = projectPoint(0, 0, 0);
      LAYOUT_GUIDES.rings.forEach(rg => {
        ctx.strokeStyle = guideStroke;
        ctx.lineWidth = 1;
        ctx.setLineDash([4, 5]);
        ctx.beginPath();
        ctx.ellipse(c.px, c.py, rg.r * zoom, rg.r * 0.84 * zoom, 0, 0, Math.PI * 2);
        ctx.stroke();
        if (labelMode !== 'off') {
          ctx.fillStyle = guideText;
          ctx.textAlign = 'center';
          ctx.fillText(rg.label, c.px, c.py - rg.r * 0.84 * zoom - 4);
        }
      });
    } else if (layout === 'tree') {
      const sp = tuneState.spread || 1.0;
      const tiers = [[-220 * sp, 'WINGS'], [-105 * sp, 'SESSIONS / HANDOFFS / ENTITIES'], [155 * sp, 'SUMMARY DECISIONS']];
      tiers.forEach(([ty, lbl]) => {
        const p = projectPoint(0, ty, 0);
        ctx.strokeStyle = 'rgba(148,163,184,0.08)';
        ctx.beginPath(); ctx.moveTo(24, p.py); ctx.lineTo(W - 24, p.py); ctx.stroke();
        if (labelMode !== 'off') {
          ctx.fillStyle = guideText;
          ctx.textAlign = 'left';
          ctx.fillText(lbl, 24, p.py - 6);
        }
      });
    }
    ctx.restore();
  }

  function drawArrowHead(x, y, angle, size, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.lineTo(-size, -size * 0.48);
    ctx.lineTo(-size, size * 0.48);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawEdgePill(mx, my, lbl, borderCol, textCol) {
    ctx.save();
    ctx.setLineDash([]);
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 0.96;
    ctx.font = '600 10.5px Consolas, ui-monospace, monospace';
    const tw = ctx.measureText(lbl).width + 12;
    ctx.fillStyle = 'rgba(4, 10, 22, 0.88)';
    ctx.strokeStyle = borderCol;
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.roundRect(mx - tw / 2, my - 9, tw, 18, 5); ctx.fill(); ctx.stroke();
    ctx.fillStyle = textCol || '#ffffff';
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText(lbl, mx, my);
    ctx.restore();
  }

  // Contrast-calibrated (>= 5.4:1 on #0d0f17) eye-comfortable Midnight Sphere bouquet palette
  const MIDNIGHT_RANK_PALETTE = ['#f0c674', '#6ad49b', '#4da3ff', '#e2e8f0', '#b497f7', '#86a8c7'];
  const MIDNIGHT_HUB_COLOR = '#6884ff';
  const MIDNIGHT_APEX_COLOR = '#3b82f6';

  // Deterministic, low-fatigue Catppuccin Mocha / Obsidian Minimal Semantic Role Groups for Obsidian Classic (#1e1e1e)
  const OBSIDIAN_CLASSIC_ROLE_GROUPS = [
    { key: 'role:hub', label: 'Wing Hub', color: '#f28b82' },
    { key: 'role:session', label: 'Session', color: '#7aa2f7' },
    { key: 'role:handoff', label: 'Handoff', color: '#7dcfff' },
    { key: 'role:decision', label: 'Decision', color: '#cba6f7' },
    { key: 'role:outcome', label: 'Outcome', color: '#8bd5ca' },
    { key: 'role:task', label: 'Open Task', color: '#f6c177' },
    { key: 'role:entity', label: 'KG Entity', color: '#fab387' },
    { key: 'role:tag', label: 'Tag / Stub', color: '#8c97b3' },
  ];
  const OBSIDIAN_CLASSIC_COLOR_BY_KEY = Object.fromEntries(
    OBSIDIAN_CLASSIC_ROLE_GROUPS.map(g => [g.key, g.color])
  );

  const OBSIDIAN_SOURCE_GROUPS = [
    { key: 'src:antigravity', label: 'Antigravity', color: '#7aa2f7', sources: ['antigravity', 'antigravity-ide', 'antigravity-cli'] },
    { key: 'src:claude', label: 'Claude Code', color: '#fab387', sources: ['claude'] },
    { key: 'src:codex', label: 'OpenAI Codex', color: '#8bd5ca', sources: ['codex'] },
    { key: 'src:shared', label: 'Hub / Shared KG', color: '#94a3b8', sources: [] },
  ];
  const OBSIDIAN_SOURCE_COLOR_BY_KEY = Object.fromEntries(OBSIDIAN_SOURCE_GROUPS.map(g => [g.key, g.color]));

  const OBSIDIAN_STATUS_GROUPS = [
    { key: 'st:backlog', label: 'Open Task / Backlog', color: '#f6c177' },
    { key: 'st:clean', label: 'Completed / Indexed', color: '#8bd5ca' },
    { key: 'st:partial', label: 'Partial / FTS', color: '#cba6f7' },
    { key: 'st:needs_export', label: 'Needs Export', color: '#f28b82' },
    { key: 'st:context', label: 'Hub / Entity / Tag', color: '#8c97b3' },
  ];
  const OBSIDIAN_STATUS_COLOR_BY_KEY = Object.fromEntries(OBSIDIAN_STATUS_GROUPS.map(g => [g.key, g.color]));

  function psIsPartialOk(s) {
    return Boolean(s && s.is_partial && filterState.statuses.has('partial'));
  }

  function normalizeObsSourceGroup(src) {
    const s = String(src || '').toLowerCase();
    if (s.startsWith('antigravity')) return 'src:antigravity';
    if (s === 'claude') return 'src:claude';
    if (s === 'codex') return 'src:codex';
    return 'src:shared';
  }

  function obsidianNodeStatusGroup(n) {
    if (n.kind === 'task') return 'st:backlog';
    if (n.kind === 'outcome' || n.kind === 'decision' || n.kind === 'handoff') return 'st:clean';
    if (n.kind === 'session') {
      if (n.status === 'needs_export' || n.ui_status === 'needs_export') return 'st:needs_export';
      if (n.is_partial) return 'st:partial';
      if (hasOpenItems(n)) return 'st:backlog';
      return 'st:clean';
    }
    return 'st:context';
  }

  function obsidianNodeGroupKey(n) {
    const groupBy = tuneState.obsGroupBy || 'role';
    const style = tuneState.obsStyle || 'charcoal';
    const inSim = layout === 'dandelion' && obsidianSim.active;
    const deg = (inSim && n._simDeg !== undefined) ? n._simDeg : (BASE_ADJ.get(n.id) || []).length;
    if (groupBy === 'role') {
      if (n.kind === 'wing') return 'role:hub';
      if (n.kind === 'session') return 'role:session';
      if (n.kind === 'handoff') return 'role:handoff';
      if (n.kind === 'decision') return 'role:decision';
      if (n.kind === 'outcome') return 'role:outcome';
      if (n.kind === 'task') return 'role:task';
      if (n.kind === 'entity') return 'role:entity';
      return 'role:tag';
    }
    if (groupBy === 'source') {
      if (n.kind === 'wing' || n.kind === 'entity' || !n.source) return 'src:shared';
      return normalizeObsSourceGroup(n.source);
    }
    if (groupBy === 'status') {
      return obsidianNodeStatusGroup(n);
    }
    // groupBy === 'project'
    if (style === 'midnight' && (n.kind === 'wing' || (n.kind === 'session' && deg >= 10))) {
      return 'moc:hub';
    }
    return 'wing:' + (n.wing || 'unknown');
  }

  function obsidianWingBouquetColor(wingName) {
    const style = tuneState.obsStyle || 'midnight';
    const wm = WING_META.get(wingName);
    if (style === 'project') {
      return (wm && wm.color) || '#7aa2f7';
    }
    const rankMap = obsidianSim && obsidianSim.wingRank;
    const wRank = (rankMap && rankMap.has(wingName))
      ? rankMap.get(wingName)
      : (wm && typeof wm.idx === 'number' ? wm.idx : 0);
    return MIDNIGHT_RANK_PALETTE[wRank % MIDNIGHT_RANK_PALETTE.length];
  }

  function obsidianNodeColor(n) {
    const groupBy = tuneState.obsGroupBy || 'role';
    const style = tuneState.obsStyle || 'charcoal';
    const inSim = layout === 'dandelion' && obsidianSim.active;
    const deg = (inSim && n._simDeg !== undefined) ? n._simDeg : (BASE_ADJ.get(n.id) || []).length;

    if (groupBy === 'project') {
      const wm = WING_META.get(n.wing);
      if (style === 'project') {
        return (wm && wm.color) || n.hue || '#7aa2f7';
      }
      const rankMap = obsidianSim && obsidianSim.wingRank;
      const wRank = (rankMap && rankMap.has(n.wing))
        ? rankMap.get(n.wing)
        : (wm && typeof wm.idx === 'number' ? wm.idx : (n.idx || 0));
      if (style === 'midnight') {
        if (obsidianSim && obsidianSim.apexNodeIds && obsidianSim.apexNodeIds.has(n.id)) return MIDNIGHT_APEX_COLOR;
        if (n.kind === 'wing' || (n.kind === 'session' && deg >= 10)) return MIDNIGHT_HUB_COLOR;
        if (wRank === 1 && n.kind === 'entity') return '#f28b82';
      }
      return MIDNIGHT_RANK_PALETTE[wRank % MIDNIGHT_RANK_PALETTE.length];
    }

    if (groupBy === 'source') {
      const sk = obsidianNodeGroupKey(n);
      return OBSIDIAN_SOURCE_COLOR_BY_KEY[sk] || '#94a3b8';
    }

    if (groupBy === 'status') {
      const stk = obsidianNodeGroupKey(n);
      return OBSIDIAN_STATUS_COLOR_BY_KEY[stk] || '#8c97b3';
    }

    // groupBy === 'role' (100% deterministic, eye-comfortable Semantic Role Palette)
    if (isObsidianOrphanNode(n)) {
      return n.kind === 'session' ? '#d29191' : '#a6b1cc';
    }
    const gKey = obsidianNodeGroupKey(n);
    if (n.kind === 'handoff') return '#7dcfff';
    return OBSIDIAN_CLASSIC_COLOR_BY_KEY[gKey] || '#8c97b3';
  }

  function obsidianNodeRadius(n) {
    const inSim = layout === 'dandelion' && obsidianSim.active;
    const deg = (inSim && n._simDeg !== undefined) ? n._simDeg : (BASE_ADJ.get(n.id) || []).length;
    const s = Math.min(1.45, Math.max(0.52, zoom * 0.85 + 0.18));
    const structuredBoost = inSim ? 0 : (n.kind === 'wing' ? 2.4 : (n.kind === 'session' ? 0.85 : 0.35));
    const wingBoost = (n.kind === 'wing' ? 1.45 : (n.kind === 'handoff' ? 1.85 : ((n.kind === 'session' && deg >= 9) ? 0.65 : 0))) + structuredBoost;
    const base = deg === 0 ? 1.8 : (deg >= 80 ? 6.8 : (1.35 + Math.min(4.6, Math.sqrt(deg) * 0.62) + wingBoost));
    return Math.max(1.5, base * tuneState.size * s);
  }

  function drawObsidianEdgesFast(visEdges, activeSet) {
    const style = tuneState.obsStyle || 'charcoal';
    const focusNode = hovered || selected;
    const edgeMul = Math.min(1.85, Math.max(0.25, tuneState.edges || 1.0));
    const dimBuckets = new Map();
    const litEdges = [];
    const drawList = (layout === 'dandelion' && obsidianSim.active && obsidianSim.renderEdges.length > 0)
      ? obsidianSim.renderEdges
      : visEdges;

    for (let i = 0; i < drawList.length; i++) {
      const e = drawList[i];
      const a = e.a || BY_ID.get(e.source);
      const b = e.b || BY_ID.get(e.target);
      if (!a || !b) continue;
      e._cx = (a.px + b.px) * 0.5;
      e._cy = (a.py + b.py) * 0.5;

      const isEndpointFocus = Boolean(focusNode && (a.id === focusNode.id || b.id === focusNode.id));
      const isEdgeHov = hoveredEdge === e;
      const isGroupFocus = Boolean(!focusNode && activeSet && (activeSet.has(a.id) && activeSet.has(b.id)));
      const isLit = !activeSet || (activeSet.has(a.id) && activeSet.has(b.id) && (!focusNode || isEndpointFocus || hopMode > 0));
      const isFocusedHighlight = isEdgeHov || isEndpointFocus || isGroupFocus || Boolean(activeSet && isLit && focusNode);

      if (isFocusedHighlight) {
        litEdges.push({ e, a, b, isEndpointFocus });
        continue;
      }

      let key;
      if (activeSet) {
        key = style === 'midnight' ? 'rgba(88, 112, 214, 0.045)' : 'rgba(176, 183, 198, 0.04)';
      } else if (style === 'midnight') {
        const rankMap = obsidianSim.wingRank;
        const isBlueWing = Boolean(rankMap && (rankMap.get(a.wing) === 2 || rankMap.get(b.wing) === 2));
        const op = Math.min(0.42, (isBlueWing ? 0.27 : 0.18) * edgeMul);
        key = isBlueWing ? `rgba(77, 163, 255, ${op.toFixed(3)})` : `rgba(98, 120, 226, ${op.toFixed(3)})`;
      } else if (style === 'project') {
        const op = Math.min(0.45, 0.165 * edgeMul);
        key = `rgba(160, 170, 190, ${op.toFixed(3)})`;
      } else {
        const op = Math.min(0.42, 0.145 * edgeMul);
        key = `rgba(176, 183, 198, ${op.toFixed(3)})`;
      }

      let arr = dimBuckets.get(key);
      if (!arr) { arr = []; dimBuckets.set(key, arr); }
      arr.push(a.px, a.py, b.px, b.py);
    }

    ctx.save();
    ctx.setLineDash([]);
    ctx.lineWidth = 0.62;
    dimBuckets.forEach((pts, strokeCol) => {
      ctx.strokeStyle = strokeCol;
      ctx.beginPath();
      for (let i = 0; i < pts.length; i += 4) {
        ctx.moveTo(pts[i], pts[i + 1]);
        ctx.lineTo(pts[i + 2], pts[i + 3]);
      }
      ctx.stroke();
    });

    if (litEdges.length > 0) {
      ctx.lineWidth = 1.15;
      ctx.globalAlpha = 0.86;
      ctx.strokeStyle = style === 'charcoal' ? '#8b7cf6' : '#7aa2f7';
      ctx.beginPath();
      for (let i = 0; i < litEdges.length; i++) {
        const { a, b } = litEdges[i];
        ctx.moveTo(a.px, a.py);
        ctx.lineTo(b.px, b.py);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawDandelionSkinEdgesFast(activeSet) {
    const focusNode = hovered || selected;
    const edgeMul = Math.min(1.85, Math.max(0.25, tuneState.edges || 1.0));
    const dimBuckets = new Map();
    const litEdges = [];
    const drawList = obsidianSim.renderEdges;

    for (let i = 0; i < drawList.length; i++) {
      const e = drawList[i];
      const a = e.a || BY_ID.get(e.source);
      const b = e.b || BY_ID.get(e.target);
      if (!a || !b) continue;
      e._cx = (a.px + b.px) * 0.5;
      e._cy = (a.py + b.py) * 0.5;

      const isEndpointFocus = Boolean(focusNode && (a.id === focusNode.id || b.id === focusNode.id));
      const isLit = !activeSet || (activeSet.has(a.id) && activeSet.has(b.id) && (!focusNode || isEndpointFocus || hopMode > 0));
      const isFocusedHighlight = isEndpointFocus || Boolean(activeSet && isLit && focusNode);
      if (isFocusedHighlight) {
        litEdges.push({ a, b });
        continue;
      }

      let baseHex = a.hue || '#38bdf8';
      if (skin === 'astrolabe') baseHex = '#d9b26c';
      else if (skin === 'blueprint') baseHex = '#22d3ee';
      else if (skin === 'cyber') baseHex = a.neon || '#00f5ff';
      else if (skin === 'brain') baseHex = ((a.wing_idx || 0) % 2 === 0) ? '#38bdf8' : '#c084fc';
      const [r, g, bl] = parseHexRgb(baseHex);
      const op = activeSet ? 0.045 : Math.min(0.40, 0.19 * edgeMul);
      const key = `rgba(${r},${g},${bl},${op.toFixed(3)})`;
      let arr = dimBuckets.get(key);
      if (!arr) { arr = []; dimBuckets.set(key, arr); }
      arr.push(a.px, a.py, b.px, b.py);
    }

    ctx.save();
    ctx.setLineDash([]);
    ctx.lineWidth = 0.72;
    dimBuckets.forEach((pts, strokeCol) => {
      ctx.strokeStyle = strokeCol;
      ctx.beginPath();
      for (let i = 0; i < pts.length; i += 4) {
        ctx.moveTo(pts[i], pts[i + 1]);
        ctx.lineTo(pts[i + 2], pts[i + 3]);
      }
      ctx.stroke();
    });

    if (litEdges.length > 0) {
      ctx.lineWidth = 1.3;
      ctx.globalAlpha = 0.9;
      ctx.strokeStyle = skin === 'astrolabe' ? '#f5d08a' : (skin === 'cyber' ? '#00f5ff' : '#e0f2fe');
      ctx.beginPath();
      for (let i = 0; i < litEdges.length; i++) {
        ctx.moveTo(litEdges[i].a.px, litEdges[i].a.py);
        ctx.lineTo(litEdges[i].b.px, litEdges[i].b.py);
      }
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawEdges(visEdges, activeSet) {
    if (isObsidianMode()) {
      drawObsidianEdgesFast(visEdges, activeSet);
      return;
    }
    if (layout === 'dandelion' && obsidianSim.active && obsidianSim.renderEdges.length > 0) {
      drawDandelionSkinEdgesFast(activeSet);
      return;
    }
    const denseEdges = visEdges.length > 220;
    let kgPillsDrawn = 0;
    const maxUnfocusedKgPills = labelMode === 'all' ? 36 : ((labelMode === 'minimal' || labelMode === 'off') ? 0 : (zoom > 1.2 ? 20 : 9));
    const kgAvoidBoxes = layout === 'kg'
      ? NODES.filter(n => n.kind === 'wing' && isNodeVisible(n)).map(w => ({ x: w.px - 66, y: w.py - 20, w: 132, h: 44 }))
      : [];

    visEdges.forEach((e, eIdx) => {
      const a = BY_ID.get(e.source), b = BY_ID.get(e.target);
      if (!a || !b) return;
      const expired = isEdgeExpired(e);
      const focusNode = hovered || selected;
      const isSim = e.layer === 'similarity';
      const isKg = e.layer === 'kg';
      const isCrossWing = a.wing !== b.wing;
      const isEndpointFocus = Boolean(focusNode && (a.id === focusNode.id || b.id === focusNode.id));
      const isEdgeHov = hoveredEdge === e;
      const isLit = !activeSet || (activeSet.has(a.id) && activeSet.has(b.id) && (!focusNode || isEndpointFocus || hopMode > 0));
      const isFocusedHighlight = isEdgeHov || isEndpointFocus || Boolean(activeSet && isLit && focusNode);
      const actBoost = Math.max(activated.get(a.id) || 0, activated.get(b.id) || 0);

      let defaultIdleAlpha;
      const isDendriteMode = skin === 'dendrites' || layout === 'dendrites';
      if (isKg) {
        defaultIdleAlpha = layout === 'kg' ? 0.54 : (layout === 'dendrites' ? (isCrossWing ? 0.035 : 0.11) : (isCrossWing ? 0.055 : 0.22));
      } else if (e.layer === 'tunnels') {
        defaultIdleAlpha = isDendriteMode ? 0.28 : (denseEdges ? 0.11 : 0.30);
      } else if (isSim) {
        defaultIdleAlpha = isDendriteMode ? (isCrossWing ? 0.26 : 0.16) : (denseEdges ? 0.16 : 0.32);
      } else if (isDendriteMode && e.layer === 'structure' && b.kind !== 'entity') {
        defaultIdleAlpha = 0.62;
      } else if (isDendriteMode && e.layer === 'decisions') {
        defaultIdleAlpha = 0.52;
      } else if (isDendriteMode && b.kind === 'entity') {
        defaultIdleAlpha = 0.16;
      } else {
        defaultIdleAlpha = 0.28;
      }

      let baseAlpha = activeSet
        ? (isLit ? (isSim ? 0.76 : 0.84) : 0.035)
        : Math.min(0.92, defaultIdleAlpha * tuneState.edges);
      if (isEdgeHov || isEndpointFocus) baseAlpha = 0.92;
      if (expired) baseAlpha *= 0.36;
      const alpha = Math.min(0.96, baseAlpha + actBoost * 0.45);
      if (alpha < 0.025) return;

      let col = a.hue || '#38bdf8';
      if (skin === 'astrolabe') col = isKg ? '#f5d08a' : (isSim ? '#e5a95c' : '#c9ab72');
      else if (skin === 'blueprint') col = e.layer === 'decisions' ? '#fbbf24' : (isKg ? '#f472b6' : (isSim ? '#a78bfa' : '#22d3ee'));
      else if (skin === 'cyber') col = e.layer === 'tunnels' ? '#ff2bd6' : (isKg ? '#39ff14' : (e.layer === 'decisions' ? '#ffb800' : (isSim ? '#a855f7' : '#00f5ff')));
      else if (e.layer === 'decisions') col = '#f59e0b';
      else if (isKg) col = expired ? '#94a3b8' : '#34d399';
      else if (e.layer === 'tunnels') col = '#c084fc';
      else if (isSim) col = '#a78bfa';

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = col;
      const baseLw = isFocusedHighlight ? 1.85 : ((isKg && layout === 'kg') ? 1.45 : (denseEdges && isCrossWing ? 0.75 : 1.0));
      ctx.lineWidth = baseLw + actBoost * 0.85;

      const isDashed = expired || isSim || (e.layer === 'tunnels' && (skin === 'supermemory' || skin === 'blueprint' || layout === 'timeline'));
      if (isSim) ctx.setLineDash([2, 5]);
      else if (isDashed) ctx.setLineDash([5, 5]);

      let cx = (a.px + b.px) * 0.5, cy = (a.py + b.py) * 0.5;
      const isOrganicDendrite = (skin === 'dendrites' || layout === 'dendrites') && !isKg;
      if (skin === 'cyber' && layout !== 'timeline' && !isSim) {
        const midX = (a.px + b.px) * 0.5;
        ctx.beginPath();
        ctx.moveTo(a.px, a.py); ctx.lineTo(midX, a.py); ctx.lineTo(midX, b.py); ctx.lineTo(b.px, b.py);
        ctx.stroke();
        cx = midX; cy = (a.py + b.py) * 0.5;
      } else if (isOrganicDendrite && e.layer === 'structure' && b.kind !== 'entity') {
        // Tapering organic Dendrite Trunk emerging from Neuron Soma -> Session/Handoff
        ctx.setLineDash([]);
        ctx.lineCap = 'round';
        const dx = b.px - a.px, dy = b.py - a.py;
        const bend = (b._dendriteBend !== undefined ? b._dendriteBend : ((eIdx % 2 === 0 ? 1 : -1) * 0.18));
        cx = (a.px + b.px) * 0.5 - dy * bend;
        cy = (a.py + b.py) * 0.5 + dx * bend;
        e._cx = cx; e._cy = cy;

        // Soft outer bioluminescent myelin sheath glow
        const zClamp = Math.max(0.65, Math.min(1.45, zoom));
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = alpha * 0.28 * Math.min(1.4, tuneState.glow);
        ctx.lineWidth = (4.6 + actBoost * 1.6) * zClamp;
        ctx.beginPath(); ctx.moveTo(a.px, a.py); ctx.quadraticCurveTo(cx, cy, b.px, b.py); ctx.stroke();
        ctx.restore();

        // Split quadratic Bezier at t=0.5 so proximal trunk is thicker than distal tip
        const q0x = (a.px + cx) * 0.5, q0y = (a.py + cy) * 0.5;
        const q1x = (cx + b.px) * 0.5, q1y = (cy + b.py) * 0.5;
        const mx = (q0x + q1x) * 0.5, my = (q0y + q1y) * 0.5;
        ctx.lineWidth = (2.65 + (isFocusedHighlight ? 0.9 : 0) + actBoost * 0.8) * zClamp;
        ctx.beginPath(); ctx.moveTo(a.px, a.py); ctx.quadraticCurveTo(q0x, q0y, mx, my); ctx.stroke();
        ctx.lineWidth = (1.35 + (isFocusedHighlight ? 0.6 : 0) + actBoost * 0.5) * zClamp;
        ctx.beginPath(); ctx.moveTo(mx, my); ctx.quadraticCurveTo(q1x, q1y, b.px, b.py); ctx.stroke();

        // Action-potential spark climbing dendrite
        if (!motionPaused && tuneState.speed > 0.001 && tuneState.glow > 0.22 && (isFocusedHighlight || actBoost > 0.12 || eIdx % 2 === 0)) {
          const p = (t * e.speed * 1.15 + e.offset) % 1;
          const inv = 1 - p;
          const px = inv * inv * a.px + 2 * inv * p * cx + p * p * b.px;
          const py = inv * inv * a.py + 2 * inv * p * cy + p * p * b.py;
          ctx.globalCompositeOperation = 'lighter';
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.arc(px, py, (1.85 + actBoost * 1.2) * Math.sqrt(Math.max(0.3, tuneState.glow)), 0, Math.PI * 2); ctx.fill();
        }
      } else {
        const dx = b.px - a.px, dy = b.py - a.py;
        const bend = isSim ? -0.16 : (e.layer === 'tunnels' ? (layout === 'timeline' ? -0.26 : 0.18) : (isKg ? 0.12 : (b._dendriteBend || 0.07)));
        if (isOrganicDendrite && isCrossWing && (e.layer === 'tunnels' || isSim) && layout === 'dendrites') {
          // Sweep long-range inter-neuron axons smoothly through the open central neural plexus!
          const plexus = projectPoint(0, 0, 0);
          const midX = (a.px + b.px) * 0.5, midY = (a.py + b.py) * 0.5;
          cx = midX * 0.44 + plexus.px * 0.56 + Math.sin(t * 0.55 + eIdx) * 8;
          cy = midY * 0.44 + plexus.py * 0.56 + Math.cos(t * 0.50 + eIdx) * 8;
          ctx.setLineDash([]);
        } else {
          cx = (a.px + b.px) * 0.5 - dy * bend;
          cy = (a.py + b.py) * 0.5 + dx * bend;
        }
        e._cx = cx; e._cy = cy;
        ctx.beginPath();
        ctx.moveTo(a.px, a.py);
        ctx.quadraticCurveTo(cx, cy, b.px, b.py);
        ctx.stroke();

        // Directional arrowhead for focused KG triples or KG layout
        if ((isKg && (layout === 'kg' || isFocusedHighlight)) || (layout === 'kg' && isLit && !isSim)) {
          ctx.setLineDash([]);
          const ang = Math.atan2(b.py - cy, b.px - cx);
          const pad = 11 * Math.min(1.4, b.scale);
          drawArrowHead(b.px - Math.cos(ang) * pad, b.py - Math.sin(ang) * pad, ang, 7.2, col);
        }

        // Animated light packet / synaptic action potential
        const allowSpark = !motionPaused && tuneState.speed > 0.001 && tuneState.glow > 0.22 && alpha >= 0.14 && (
          isFocusedHighlight || actBoost > 0.15 ||
          ((skin === 'nebula' || skin === 'brain' || skin === 'dendrites' || layout === 'dendrites') && (!denseEdges || (eIdx % 3 === 0)))
        );
        if (allowSpark) {
          const p = (t * e.speed + e.offset) % 1;
          const inv = 1 - p;
          const px = inv * inv * a.px + 2 * inv * p * cx + p * p * b.px;
          const py = inv * inv * a.py + 2 * inv * p * cy + p * p * b.py;
          ctx.globalCompositeOperation = 'lighter';
          const spR = (1.7 + actBoost * 1.4) * Math.sqrt(Math.max(0.25, tuneState.glow));
          if (skin === 'dendrites' || layout === 'dendrites') {
            ctx.fillStyle = col;
            ctx.globalAlpha = Math.min(1, alpha * 0.75);
            ctx.beginPath(); ctx.arc(px, py, spR * 2.1, 0, Math.PI * 2); ctx.fill();
            ctx.globalAlpha = 0.96;
          }
          ctx.fillStyle = skin === 'astrolabe' ? '#fff3d6' : '#ffffff';
          ctx.beginPath(); ctx.arc(px, py, spR, 0, Math.PI * 2); ctx.fill();
        }
      }

      // Explicit KG predicate pill label (suppressed completely when labelMode === 'off' and collision-checked against Wing cards)
      const showKgPill = labelMode !== 'off' && isKg && e.predicate && (
        isFocusedHighlight ||
        (layout === 'kg' && !focusNode && kgPillsDrawn < maxUnfocusedKgPills && (eIdx % Math.max(1, Math.floor(visEdges.length / 26)) === 0))
      );
      if (showKgPill) {
        const mx = 0.25 * a.px + 0.5 * cx + 0.25 * b.px;
        const my = 0.25 * a.py + 0.5 * cy + 0.25 * b.py;
        const pillTxt = e.predicate + (expired ? ' (expired)' : '');
        const pw = pillTxt.length * 6.4 + 16, ph = 20;
        const px0 = mx - pw * 0.5, py0 = my - ph * 0.5;
        const hitsBox = !isFocusedHighlight && kgAvoidBoxes.some(bx => !(px0 + pw < bx.x || px0 > bx.x + bx.w || py0 + ph < bx.y || py0 > bx.y + bx.h));
        if (!hitsBox) {
          if (!isFocusedHighlight) {
            kgPillsDrawn++;
            kgAvoidBoxes.push({ x: px0 - 4, y: py0 - 3, w: pw + 8, h: ph + 6 });
          }
          drawEdgePill(mx, my, pillTxt, col, expired ? '#cbd5e1' : '#ffffff');
        }
      } else if (isSim && e.label && (isEdgeHov || isEndpointFocus) && alpha > 0.12) {
        const mx = 0.25 * a.px + 0.5 * cx + 0.25 * b.px;
        const my = 0.25 * a.py + 0.5 * cy + 0.25 * b.py;
        drawEdgePill(mx, my, e.label, col, skin === 'astrolabe' ? '#fef3d6' : '#ede9fe');
      }

      ctx.restore();
    });
  }

  function nodeRadius(n) {
    if (isObsidianMode()) {
      return obsidianNodeRadius(n);
    }
    if (layout === 'dandelion') {
      const baseObs = obsidianNodeRadius(n);
      return baseObs * (n.kind === 'wing' ? 1.24 : (n.kind === 'handoff' ? 1.12 : 1.04));
    }
    const base = n.kind === 'wing' ? 12.5
      : (n.kind === 'entity' ? 8.8
      : (n.kind === 'handoff' ? 9.0
      : (n.kind === 'session' ? 6.8 : 5.2)));
    return Math.max(2.6, base * tuneState.size * Math.min(1.6, Math.max(0.55, n.scale)));
  }

  function drawNodes(visNodes, activeSet) {
    const isObs = isObsidianMode();
    const sorted = isObs ? visNodes : [...visNodes].sort((a, b) => b.pz - a.pz);
    const pendingLabels = [];
    const wingCardBoxes = [];
    sorted.forEach(n => {
      const isHov = hovered && hovered.id === n.id;
      const isSel = selected && selected.id === n.id;
      const isMatch = searchMatchMap.has(n.id);
      const isNeighbor = !activeSet || activeSet.has(n.id);
      const act = Math.max(activated.get(n.id) || 0, isMatch ? 0.65 : 0);
      const depthAlpha = (is3DMode() && (skin === 'nebula' || skin === 'brain'))
        ? Math.max(0.42, Math.min(1, n.scale * 0.96)) : 1;
      let alpha = (isNeighbor || isMatch ? 1 : (isObs ? 0.11 : 0.14)) * depthAlpha;
      if (!isObs && n.status === 'needs_export' && !isHov && !isSel) alpha *= 0.72;

      const col = isObs ? obsidianNodeColor(n) : nodeColor(n);
      const r = nodeRadius(n) * (isHov || isSel ? 1.25 : 1.0);

      ctx.save();
      ctx.globalAlpha = alpha;

      // Selection / search highlight halo
      if (isSel || isMatch) {
        ctx.save();
        ctx.strokeStyle = isSel ? '#ffffff' : col;
        ctx.lineWidth = isSel ? (isObs ? 1.8 : 2.2) : 1.5;
        if (isMatch && !isSel) ctx.setLineDash([3, 3]);
        ctx.beginPath(); ctx.arc(n.px, n.py, r + (isObs ? 4 : 6), 0, Math.PI * 2); ctx.stroke();
        ctx.restore();
      }

      if (skin === 'blueprint') {
        if (is3DMode()) {
          const pad = LAYOUT_GUIDES.padByWing && LAYOUT_GUIDES.padByWing.get(n.wing);
          const wOff = getNodeOffset('wing:' + n.wing);
          const floorY = pad ? (pad.deckY + wOff.dy) : (n.y + 45);
          const deckP = projectPoint(n.x, Math.max(n.y + 8, floorY), n.z);
          ctx.save();
          ctx.strokeStyle = 'rgba(56, 189, 248, 0.28)';
          ctx.lineWidth = 1;
          ctx.setLineDash([2, 3]);
          ctx.beginPath();
          ctx.moveTo(n.px, n.py + r * 0.6);
          ctx.lineTo(deckP.px, deckP.py);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = 'rgba(103, 232, 249, 0.85)';
          ctx.strokeStyle = 'rgba(34, 211, 238, 0.55)';
          ctx.lineWidth = 1;
          ctx.beginPath(); ctx.arc(deckP.px, deckP.py, 2.4, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.arc(deckP.px, deckP.py, 4.6, 0, Math.PI * 2); ctx.stroke();
          ctx.restore();
        }
        if (n.kind === 'wing') {
          const ms = r * 1.25;
          drawIsoCube(
            n.px, n.py + ms * 0.34, ms * 1.05,
            'rgba(34, 211, 238, 0.28)', 'rgba(14, 116, 144, 0.44)', 'rgba(6, 182, 212, 0.26)', '#22d3ee'
          );
          ctx.save();
          ctx.shadowColor = '#22d3ee';
          ctx.shadowBlur = isHov || isSel ? 16 : 9;
          drawIsoCube(
            n.px, n.py - ms * 0.12, ms * 0.86,
            '#e0f2fe', 'rgba(14, 116, 144, 0.62)', 'rgba(34, 211, 238, 0.36)', '#22d3ee'
          );
          ctx.restore();
          const br = ms * 1.48;
          const arm = Math.max(5, ms * 0.42);
          ctx.save();
          ctx.strokeStyle = '#67e8f9';
          ctx.lineWidth = 1.4;
          [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([sx, sy]) => {
            const cx = n.px + sx * br, cy = n.py + sy * br * 0.92;
            ctx.beginPath();
            ctx.moveTo(cx - sx * arm, cy);
            ctx.lineTo(cx, cy);
            ctx.lineTo(cx, cy - sy * arm);
            ctx.stroke();
          });
          ctx.restore();
        } else if (n.kind === 'decision') {
          const ds = r * 1.15;
          ctx.save();
          ctx.strokeStyle = '#fbbf24';
          ctx.lineWidth = 1.2;
          ctx.beginPath();
          ctx.moveTo(n.px, n.py - ds * 1.15);
          ctx.lineTo(n.px, n.py + ds * 0.2);
          ctx.lineTo(n.px - ds * 0.95, n.py);
          ctx.closePath();
          ctx.fillStyle = 'rgba(251, 191, 36, 0.36)'; ctx.fill(); ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(n.px, n.py - ds * 1.15);
          ctx.lineTo(n.px + ds * 0.95, n.py);
          ctx.lineTo(n.px, n.py + ds * 0.2);
          ctx.closePath();
          ctx.fillStyle = 'rgba(245, 158, 11, 0.22)'; ctx.fill(); ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(n.px - ds * 0.95, n.py);
          ctx.lineTo(n.px, n.py + ds * 0.2);
          ctx.lineTo(n.px + ds * 0.95, n.py);
          ctx.lineTo(n.px, n.py + ds * 1.12);
          ctx.closePath();
          ctx.fillStyle = 'rgba(180, 83, 9, 0.42)'; ctx.fill(); ctx.stroke();
          ctx.restore();
        } else if (n.kind === 'entity') {
          ctx.save();
          drawHex(n.px, n.py, r * 1.12);
          ctx.fillStyle = 'rgba(244, 114, 182, 0.24)'; ctx.fill();
          ctx.strokeStyle = '#f472b6'; ctx.lineWidth = 1.4; ctx.stroke();
          drawHex(n.px, n.py, r * 0.46);
          ctx.fillStyle = 'rgba(244, 114, 182, 0.78)'; ctx.fill();
          ctx.restore();
        } else if (n.kind === 'handoff') {
          const hs = r * 1.12;
          ctx.save();
          ctx.strokeStyle = '#34d399';
          ctx.lineWidth = 1.3;
          ctx.beginPath();
          ctx.moveTo(n.px, n.py - hs * 1.2);
          ctx.lineTo(n.px, n.py + hs * 0.95);
          ctx.lineTo(n.px - hs * 0.88, n.py + hs * 0.2);
          ctx.closePath();
          ctx.fillStyle = 'rgba(52, 211, 153, 0.34)'; ctx.fill(); ctx.stroke();
          ctx.beginPath();
          ctx.moveTo(n.px, n.py - hs * 1.2);
          ctx.lineTo(n.px + hs * 0.88, n.py + hs * 0.2);
          ctx.lineTo(n.px, n.py + hs * 0.95);
          ctx.closePath();
          ctx.fillStyle = 'rgba(16, 185, 129, 0.20)'; ctx.fill(); ctx.stroke();
          ctx.restore();
        } else {
          drawIsoCube(
            n.px, n.py, r,
            'rgba(103, 232, 249, 0.34)', 'rgba(14, 116, 144, 0.46)', 'rgba(6, 182, 212, 0.22)', '#22d3ee'
          );
        }
      } else if (skin === 'supermemory') {
        const smGlowSpr = getGlowSprite(col, 0.30);
        const drawSmGlow = (rad, op) => {
          const gr = rad * Math.max(0.4, Math.min(1.5, tuneState.glow));
          ctx.save();
          ctx.globalCompositeOperation = 'lighter';
          ctx.globalAlpha = alpha * op;
          ctx.drawImage(smGlowSpr, n.px - gr, n.py - gr, gr * 2, gr * 2);
          ctx.restore();
        };
        if (n.kind === 'wing') {
          if (labelMode === 'off' || layout === 'dandelion') {
            drawSmGlow(r * (isHov || isSel ? 2.6 : 2.0), isHov || isSel ? 0.65 : 0.42);
            ctx.fillStyle = 'rgba(17,20,30,0.92)'; ctx.strokeStyle = col;
            ctx.lineWidth = isHov || isSel ? 2.2 : 1.5;
            ctx.beginPath(); ctx.arc(n.px, n.py, r * 1.15, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
            ctx.fillStyle = col;
            ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.52, 0, Math.PI * 2); ctx.fill();
            if (layout === 'dandelion' && labelMode !== 'off') {
              pendingLabels.push({ n, r: r * 1.2, alpha, isHov, isSel, prio: isHov ? 100 : (isSel ? 95 : 78) });
            }
            ctx.restore();
            return;
          }
          ctx.font = '600 12px "Segoe UI", system-ui, sans-serif';
          const tw = ctx.measureText(n.label).width;
          const bw = tw + 22, bh = 26;
          wingCardBoxes.push({ x: n.px - bw / 2, y: n.py - bh / 2, w: bw, h: bh });
          drawSmGlow(Math.max(bw * 0.55, 24), isHov || isSel ? 0.55 : 0.30);
          ctx.fillStyle = 'rgba(17,20,30,0.94)'; ctx.strokeStyle = col;
          ctx.lineWidth = isHov || isSel ? 2 : 1.35;
          ctx.beginPath(); ctx.roundRect(n.px - bw / 2, n.py - bh / 2, bw, bh, 7);
          ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#f8fafc';
          ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.fillText(n.label, n.px, n.py);
          ctx.restore();
          return;
        } else if (n.kind === 'decision' || n.kind === 'entity') {
          drawSmGlow(r * (isHov || isSel ? 2.4 : 1.85), isHov || isSel ? 0.62 : 0.36);
          drawHex(n.px, n.py, r * 1.16);
          ctx.fillStyle = 'rgba(15,23,42,0.92)'; ctx.fill();
          ctx.strokeStyle = col; ctx.lineWidth = 1.6; ctx.stroke();
          drawHex(n.px, n.py, r * 0.48);
          ctx.fillStyle = col; ctx.fill();
        } else if (n.kind === 'handoff') {
          drawSmGlow(r * 2.2, 0.5);
          drawDiamond(n.px, n.py, r);
          ctx.fillStyle = 'rgba(15,23,42,0.92)'; ctx.fill();
          ctx.strokeStyle = col; ctx.lineWidth = 1.8; ctx.stroke();
        } else {
          drawSmGlow(r * (isHov || isSel ? 2.3 : 1.75), isHov || isSel ? 0.58 : 0.34);
          ctx.fillStyle = col;
          ctx.beginPath(); ctx.arc(n.px, n.py, r, 0, Math.PI * 2); ctx.fill();
        }
      } else if (skin === 'dendrites') {
        const glowScale = Math.max(0.28, 0.35 + tuneState.glow * 0.65);
        if (n.kind === 'wing') {
          // Pyramidal Multipolar Neuron Soma: radiant bioluminescent corona + 6-hillock concave cell membrane + nucleus
          const somaR = r * 1.35;
          ctx.save();
          ctx.globalCompositeOperation = 'lighter';
          const haloR = somaR * (2.8 + act * 1.2 + (isHov || isSel ? 0.8 : 0)) * glowScale;
          const sg = ctx.createRadialGradient(n.px, n.py, 1, n.px, n.py, haloR);
          sg.addColorStop(0, '#ffffff');
          sg.addColorStop(0.26, col);
          sg.addColorStop(0.65, col + '44');
          sg.addColorStop(1, 'transparent');
          ctx.fillStyle = sg;
          ctx.beginPath(); ctx.arc(n.px, n.py, haloR, 0, Math.PI * 2); ctx.fill();
          ctx.restore();

          // Multipolar concave soma membrane
          const cusps = 6;
          const rot0 = n.idx * 0.65 + (motionPaused ? 0 : Math.sin(t * 0.6 + n.idx) * 0.08);
          ctx.save();
          ctx.beginPath();
          for (let k = 0; k < cusps; k++) {
            const a1 = rot0 + (k / cusps) * Math.PI * 2;
            const aMid = rot0 + ((k + 0.5) / cusps) * Math.PI * 2;
            const a2 = rot0 + ((k + 1) / cusps) * Math.PI * 2;
            const tipX = n.px + Math.cos(a1) * somaR * 1.22;
            const tipY = n.py + Math.sin(a1) * somaR * 1.22;
            const ctrlX = n.px + Math.cos(aMid) * somaR * 0.66;
            const ctrlY = n.py + Math.sin(aMid) * somaR * 0.66;
            const nextX = n.px + Math.cos(a2) * somaR * 1.22;
            const nextY = n.py + Math.sin(a2) * somaR * 1.22;
            if (k === 0) ctx.moveTo(tipX, tipY);
            ctx.quadraticCurveTo(ctrlX, ctrlY, nextX, nextY);
          }
          ctx.closePath();
          ctx.fillStyle = col + '40';
          ctx.fill();
          ctx.strokeStyle = isHov || isSel ? '#ffffff' : col;
          ctx.lineWidth = isHov || isSel ? 2.0 : 1.4;
          ctx.stroke();

          // Cell Nucleus & Nucleolus
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.arc(n.px, n.py, somaR * 0.46, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        } else if (n.kind === 'decision') {
          // Synaptic Spine Terminal Bouton (warm bioluminescent amber-gold bulb)
          const bCol = '#fbbf24';
          ctx.save();
          ctx.globalCompositeOperation = 'lighter';
          const gR = r * (2.3 + act) * glowScale;
          const bg = ctx.createRadialGradient(n.px, n.py, 0.4, n.px, n.py, gR);
          bg.addColorStop(0, '#fef3c7');
          bg.addColorStop(0.38, bCol);
          bg.addColorStop(1, 'transparent');
          ctx.fillStyle = bg;
          ctx.beginPath(); ctx.arc(n.px, n.py, gR, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
          ctx.fillStyle = '#fef3c7';
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.62, 0, Math.PI * 2); ctx.fill();
        } else if (n.kind === 'entity') {
          drawHex(n.px, n.py, r * 0.92);
          ctx.fillStyle = 'rgba(244, 114, 182, 0.25)'; ctx.fill();
          ctx.strokeStyle = col; ctx.lineWidth = 1.3; ctx.stroke();
          ctx.fillStyle = '#fdf2f8';
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.34, 0, Math.PI * 2); ctx.fill();
        } else if (n.kind === 'handoff') {
          drawDiamond(n.px, n.py, r * 1.05);
          ctx.fillStyle = 'rgba(52, 211, 153, 0.32)'; ctx.fill();
          ctx.strokeStyle = '#34d399'; ctx.lineWidth = 1.6; ctx.stroke();
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.38, 0, Math.PI * 2); ctx.fill();
        } else {
          // Dendritic Branch Node (Session): luminous colored aura + crisp white pearl core
          ctx.save();
          ctx.globalCompositeOperation = 'lighter';
          const gR = r * (2.4 + act * 1.3 + (isHov || isSel ? 0.8 : 0)) * glowScale;
          const dg = ctx.createRadialGradient(n.px, n.py, 0.5, n.px, n.py, gR);
          dg.addColorStop(0, '#ffffff');
          dg.addColorStop(0.32, col);
          dg.addColorStop(1, 'transparent');
          ctx.fillStyle = dg;
          ctx.beginPath(); ctx.arc(n.px, n.py, gR, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.64, 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = col;
          ctx.lineWidth = 1.15;
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.96, 0, Math.PI * 2); ctx.stroke();
        }
      } else if (isObs) {
        // Pure flat matte Obsidian circle (zero neon bloom, subtle dark separator ring on Wing Hubs & checkpoint ring on Handoffs)
        ctx.fillStyle = col;
        ctx.beginPath();
        ctx.arc(n.px, n.py, r, 0, Math.PI * 2);
        ctx.fill();
        if (isHov || isSel) {
          ctx.strokeStyle = '#ffffff';
          ctx.lineWidth = 1.4;
          ctx.stroke();
        } else if (n.kind === 'handoff') {
          ctx.save();
          ctx.strokeStyle = col;
          ctx.lineWidth = 1.15;
          ctx.beginPath();
          ctx.arc(n.px, n.py, r + 2.6, 0, Math.PI * 2);
          ctx.stroke();
          ctx.restore();
        } else if (n.kind === 'wing' && r >= 4.2) {
          ctx.strokeStyle = 'rgba(255, 255, 255, 0.22)';
          ctx.lineWidth = 0.9;
          ctx.stroke();
        }
      } else if (skin === 'astrolabe') {
        const astSpr = getGlowSprite(col, 0.25);
        const astR = r * (isHov || isSel ? 2.8 : (layout === 'dandelion' ? 1.65 : 2.05));
        ctx.save();
        ctx.globalAlpha = alpha * 0.55;
        ctx.drawImage(astSpr, n.px - astR, n.py - astR, astR * 2, astR * 2);
        ctx.restore();
        ctx.strokeStyle = col; ctx.lineWidth = layout === 'dandelion' ? 1.0 : 1.2;
        if (n.kind === 'entity' || n.kind === 'decision') {
          drawHex(n.px, n.py, r * 1.15); ctx.stroke();
        } else {
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 1.15, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.fillStyle = '#fff9ec';
        ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.5, 0, Math.PI * 2); ctx.fill();
      } else {
        // Nebula 3D, Synaptic Brain, Cyber Telemetry — high-FPS cached soft glow sprite (zero glare washout & zero flat discs)
        const isEntityHex = n.kind === 'entity' || (layout === 'kg' && n.kind === 'decision');
        const isDand = layout === 'dandelion';
        const glowScale = Math.max(0.28, 0.34 + tuneState.glow * 0.62) * (isDand ? 0.68 : (isEntityHex ? 0.76 : 1.0));
        const glowR = r * (2.25 + act * 1.35 + (isHov || isSel ? 0.85 : 0)) * glowScale;
        const spr = getGlowSprite(col, n.kind === 'wing' ? 0.52 : (isEntityHex ? 0.22 : 0.38));
        ctx.save();
        ctx.globalCompositeOperation = 'lighter';
        ctx.globalAlpha = Math.min(1, alpha * (isEntityHex ? 0.64 : 0.86) * Math.min(1.3, 0.45 + tuneState.glow * 0.52));
        ctx.drawImage(spr, n.px - glowR, n.py - glowR, glowR * 2, glowR * 2);
        ctx.restore();

        if (isEntityHex) {
          drawHex(n.px, n.py, r * 0.96);
          ctx.fillStyle = 'rgba(12, 16, 32, 0.82)'; ctx.fill();
          ctx.strokeStyle = isHov || isSel ? '#ffffff' : col;
          ctx.lineWidth = isHov || isSel ? 1.85 : 1.45;
          ctx.stroke();
          ctx.fillStyle = '#fdf2f8';
          ctx.beginPath(); ctx.arc(n.px, n.py, Math.max(1.2, r * 0.34), 0, Math.PI * 2); ctx.fill();
        } else if (n.kind === 'handoff') {
          drawDiamond(n.px, n.py, r * 0.98);
          ctx.fillStyle = 'rgba(10, 28, 28, 0.84)'; ctx.fill();
          ctx.strokeStyle = isHov || isSel ? '#ffffff' : col;
          ctx.lineWidth = 1.65; ctx.stroke();
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.arc(n.px, n.py, Math.max(1.3, r * 0.36), 0, Math.PI * 2); ctx.fill();
        } else if (n.kind === 'wing') {
          ctx.fillStyle = '#ffffff';
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.58, 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = col;
          ctx.lineWidth = 1.35;
          ctx.beginPath(); ctx.arc(n.px, n.py, r * 0.96, 0, Math.PI * 2); ctx.stroke();
        } else {
          ctx.fillStyle = isDand && n._atomicLeaf ? col : '#ffffff';
          ctx.beginPath(); ctx.arc(n.px, n.py, r * (isDand && n._atomicLeaf ? 0.78 : 0.52), 0, Math.PI * 2); ctx.fill();
        }

        // Cyber target-lock reticle on hover, selected, or wing
        if (skin === 'cyber' && (isHov || isSel || n.kind === 'wing')) {
          const rr = r + (isHov || isSel ? 10 : 6);
          ctx.strokeStyle = col; ctx.lineWidth = isHov || isSel ? 1.6 : 1;
          ctx.save();
          ctx.translate(n.px, n.py);
          ctx.rotate(t * (isHov || isSel ? 1.8 : 0.4));
          for (let k = 0; k < 4; k++) {
            ctx.rotate(Math.PI / 2);
            ctx.beginPath(); ctx.arc(0, 0, rr, -0.35, 0.35); ctx.stroke();
          }
          ctx.restore();
        }
      }

      // Partial / Needs-Export tiny indicator ring (suppressed in clean Obsidian overview)
      if (!isObs && n.kind === 'session' && (n.is_partial || n.status === 'needs_export')) {
        ctx.strokeStyle = n.status === 'needs_export' ? '#fb7185' : '#f59e0b';
        ctx.lineWidth = 1.2;
        ctx.setLineDash([2, 2]);
        ctx.beginPath(); ctx.arc(n.px, n.py, r + 3, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
      }

      // Open Tasks amber arc & count badge:
      // - In all 7 structured layouts (any skin, including Obsidian): shown deterministically on every open-task session whenever Open: On.
      // - In Second Brain (dandelion), open tasks expand into individual amber leaf dots, so session badges appear when Backlog solo mode is active.
      // - Completely hidden (0 hover/selection ghosts) whenever Open: Off.
      const showOpenBadge = filterState.kinds.has('task')
        && n.kind === 'session'
        && hasOpenItems(n)
        && (layout !== 'dandelion' || openItemsOnly);
      if (showOpenBadge) {
        ctx.save();
        const arcR = r + ((n.is_partial || n.status === 'needs_export') ? 5.2 : 3.6);
        ctx.strokeStyle = '#f59e0b';
        ctx.lineWidth = isObs ? 1.35 : 1.6;
        ctx.setLineDash([3, 2]);
        ctx.beginPath();
        ctx.arc(n.px, n.py, arcR, -Math.PI * 0.88, -Math.PI * 0.12);
        ctx.stroke();
        ctx.setLineDash([]);
        const bx = n.px + (r + 3.5) * 0.72;
        const by = n.py - (r + 3.5) * 0.72;
        const cntTxt = String(n.open_items.length);
        const br = cntTxt.length > 1 ? 6.8 : 5.6;
        ctx.fillStyle = isObs ? 'rgba(26, 22, 14, 0.96)' : 'rgba(28, 20, 6, 0.94)';
        ctx.strokeStyle = '#f59e0b';
        ctx.lineWidth = 1.1;
        ctx.beginPath(); ctx.arc(bx, by, br, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#fde68a';
        ctx.font = '700 8.5px Consolas, ui-monospace, monospace';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(cntTxt, bx, by + 0.5);
        ctx.restore();
      }

      // Queue labels for priority collision-free pass (labelMode === 'off' suppresses ALL canvas text labels)
      const isSameNameWingEntity = n.kind === 'entity' && n.label === n.wing && layout !== 'kg';
      const isDenseSphere = isObs || layout === 'dandelion';
      const showLbl = labelMode === 'off'
        ? false
        : (isDenseSphere
          ? (labelMode === 'all'
            || isHov || isSel || isMatch || act > 0.35
            || (!isObs && n.kind === 'wing')
            || ((hovered || selected) && activeSet && activeSet.has(n.id))
            || (labelMode === 'auto' && n.kind === 'handoff' && zoom >= 1.38)
            || (labelMode === 'auto' && zoom >= 1.52 && (n.kind === 'wing' || n.kind === 'session' || n.kind === 'entity')))
          : (labelMode === 'all'
            || isHov || isSel || isMatch || act > 0.35
            || n.kind === 'wing'
            || (n.kind === 'handoff' && (layout === 'kg' || (labelMode === 'auto' && zoom >= 1.45)))
            || (!isSameNameWingEntity && n.kind === 'entity' && (layout === 'kg' || (labelMode === 'auto' && zoom >= 1.56)))
            || (labelMode === 'auto' && ((activeSet && activeSet.has(n.id) && !isSameNameWingEntity) || (n.kind === 'session' && zoom >= 1.48)))));

      if (showLbl) {
        const prio = isHov ? 100 : (isSel ? 95 : (isMatch ? 85 : (n.kind === 'wing' ? 75 : (n.kind === 'entity' || n.kind === 'handoff' ? 65 : (n.kind === 'session' ? 45 : 25)))));
        pendingLabels.push({ n, r, alpha, isHov, isSel, prio });
      }

      ctx.restore();
    });

    // Draw labels highest-priority first with screen-space bounding-box collision check
    pendingLabels.sort((a, b) => b.prio - a.prio);
    const placed = [...wingCardBoxes];
    pendingLabels.forEach(({ n, r, alpha, isHov, isSel, prio }) => {
      const dispTxt = (isHov || isSel) ? n.label : (n._canvasLabel || n.label);
      const isBold = n.kind === 'wing' || n.kind === 'entity' || isHov || isSel;
      ctx.save();
      ctx.globalAlpha = Math.max(0.55, alpha);
      ctx.shadowBlur = 0;
      ctx.font = (isBold ? '600 ' : '400 ') + (n.kind === 'wing' ? '12.5px ' : '11.5px ')
        + (skin === 'blueprint' || skin === 'cyber' ? 'Consolas, ui-monospace, monospace' : '"Segoe UI", system-ui, sans-serif');
      const tw = ctx.measureText(dispTxt).width;
      const lx = n.px - tw * 0.5 - 4;
      const ly = n.py + r + 4;
      const lw = tw + 8;
      const lh = 16;
      const collides = labelMode !== 'all' && prio < 90 && placed.some(b => !(lx + lw < b.x || lx > b.x + b.w || ly + lh < b.y || ly > b.y + b.h));
      if (!collides) {
        placed.push({ x: lx, y: ly, w: lw, h: lh });
        ctx.fillStyle = isHov || isSel ? '#ffffff' : (skin === 'astrolabe' ? '#f3e5c8' : '#e2e8f0');
        ctx.textAlign = 'center'; ctx.textBaseline = 'top';
        ctx.fillText(dispTxt, n.px, ly + 1);
      }
      ctx.restore();
    });
  }

  function drawPulses() {
    pulses = pulses.filter(p => p.alpha > 0.02);
    pulses.forEach(p => {
      p.r += 6.5;
      p.alpha *= 0.945;
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      ctx.strokeStyle = p.color;
      ctx.globalAlpha = p.alpha;
      ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    });
    for (const [k, v] of activated.entries()) {
      if (v <= 0.02) activated.delete(k);
      else activated.set(k, v * 0.962);
    }
  }

  function firePulse(node, extraMaxR) {
    const n = node || BY_ID.get(egoCenterId) || NODES[0];
    if (!n) return;
    const col = nodeColor(n);
    pulses.push({ x: n.px, y: n.py, r: 8, maxR: extraMaxR || Math.max(W, H) * 0.5, alpha: 0.95, color: col });
    const nb = hopNeighborhood(n.id, 1, null);
    nb.forEach(id => activated.set(id, 1.0));
  }

  function focusNode(n) {
    if (!n) return;
    if (is3DMode()) {
      // Smoothly pan toward node screen offset relative to viewport center
      const cur = projectPoint(n.x, n.y, n.z);
      const cyMid = (hudTopPx + (H - hudBottomPx)) * 0.5;
      targetPanX += (W * 0.5 - cur.px) * 0.65;
      targetPanY += (cyMid - cur.py) * 0.65;
      targetZoom = Math.max(targetZoom, 1.15);
    } else {
      targetPanX = -n.tx * Math.max(zoom, 1.1);
      targetPanY = -n.ty * Math.max(zoom, 1.1);
      targetZoom = Math.max(targetZoom, 1.15);
    }
  }

  // ---------------------------------------------------------------------------
  // CLIPBOARD & CONTINUATION BRIEF BUILDER
  // ---------------------------------------------------------------------------
  async function copyTextSafely(text) {
    const str = String(text || '');
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(str);
        return true;
      } catch (_) {}
    }
    try {
      const ta = document.createElement('textarea');
      ta.value = str;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      ta.style.top = '0';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return Boolean(ok);
    } catch (_) {
      return false;
    }
  }

  function buildNodeBrief(n) {
    if (!n) return '';
    const lines = [];
    lines.push('# Continuation Brief: ' + (n.title || n.label || n.id));
    lines.push('');
    lines.push('- **Kind:** `' + n.kind + '`');
    if (n.wing) lines.push('- **Wing:** `' + n.wing + '`');
    if (n.session_key) lines.push('- **Session Key:** `' + n.session_key + '`');
    if (n.source && n.kind !== 'wing') lines.push('- **Source:** `' + n.source + '`');
    if (n.started_at || n.last_activity_at || n.date) {
      const sDate = n.started_at || n.date || '—';
      const eDate = n.last_activity_at || '—';
      lines.push('- **Date Range:** `' + sDate + '` -> `' + eDate + '`');
    }
    if (n.status) {
      const partialNote = n.is_partial ? ' (partial: ' + (n.partial_reason || n.extraction_mode || 'yes') + ')' : '';
      lines.push('- **Status:** `' + n.status + '`' + partialNote);
    }
    if (n.kind === 'wing' && n.stats) {
      lines.push('- **Stats:** ' + (n.stats.sessions || 0) + ' sessions (' + (n.stats.indexed || 0) + ' indexed), ' + (n.stats.decisions || 0) + ' decisions, ' + (n.stats.handoffs || 0) + ' handoffs');
      if (n.stats.sources && n.stats.sources.length) {
        lines.push('- **Clients:** ' + n.stats.sources.join(', '));
      }
    }

    if (n.summary) {
      lines.push('', '## Summary', '', String(n.summary).trim());
    }
    if (Array.isArray(n.outcomes) && n.outcomes.length) {
      lines.push('', '## Outcomes', '');
      n.outcomes.forEach(o => lines.push('- ' + o));
    }
    if (Array.isArray(n.decisions) && n.decisions.length) {
      lines.push('', '## Decisions', '');
      n.decisions.forEach(d => {
        if (!d || !d.decision) return;
        lines.push('- **' + d.decision + '**');
        if (d.reason) lines.push('  - Reason: ' + d.reason);
        if (Array.isArray(d.source_turns) && d.source_turns.length) {
          lines.push('  - Cited turns: ' + d.source_turns.map(t => '#' + t).join(', '));
        }
      });
    } else if (n.kind === 'decision' && n.decision) {
      lines.push('', '## Decision', '', '- **' + n.decision + '**');
      if (n.reason) lines.push('  - Reason: ' + n.reason);
    }
    if (Array.isArray(n.open_items) && n.open_items.length) {
      lines.push('', '## Open Items', '');
      n.open_items.forEach(o => lines.push('- [ ] ' + o));
    }
    if (Array.isArray(n.source_turns) && n.source_turns.length) {
      lines.push('', '## Cited Source Turns', '', n.source_turns.map(t => 'turn #' + t).join(', '));
    }
    if (n.kind === 'entity' && Array.isArray(n.triples) && n.triples.length) {
      lines.push('', '## Temporal KG Triples', '');
      n.triples.forEach(tr => {
        lines.push('- `' + tr.subject + '` —[' + tr.predicate + ']→ `' + tr.object + '` (' + (tr.active ? 'ACTIVE' : 'EXPIRED') + ')');
      });
    }
    if (n.open_cmd) {
      lines.push('', '## Local CLI Command', '', '```bash', n.open_cmd, '```');
    }
    return lines.join('\n');
  }

  async function copyBrief(targetNode) {
    const node = targetNode || selected;
    if (!node) return '';
    const brief = buildNodeBrief(node);
    await copyTextSafely(brief);
    if (inspCopyBriefBtn) {
      inspCopyBriefBtn.textContent = 'Copied ✓';
      clearTimeout(inspCopyBriefBtn._resetTimer);
      inspCopyBriefBtn._resetTimer = setTimeout(() => {
        inspCopyBriefBtn.textContent = '📋 Copy Brief';
      }, 1600);
    }
    return brief;
  }

  function formatNeedsExportReason(reason, fallback) {
    const map = {
      summary_metadata_only: "Only summary metadata was found in this client store's conversation_summaries.db (0 local transcript messages in this folder). If this session was run via Antigravity CLI, check the antigravity-cli store record with the same UUID; otherwise export the transcript from the client UI.",
      binary_pb_only: "Conversation steps are stored only in an opaque binary .pb trajectory file without plaintext transcript logs or FTS excerpts.",
      sqlite_protobuf_steps_only: "Conversation steps exist only as binary protobuf blobs inside conversations/<id>.db without plaintext logs.",
      empty_transcript_sqlite_steps_only: "Conversation steps exist only as binary protobuf blobs inside conversations/<id>.db without plaintext logs.",
    };
    return map[reason] || reason || fallback || 'Transcript requires manual export from the client UI.';
  }

  // ---------------------------------------------------------------------------
  // INSPECTOR & ON-DEMAND TRANSCRIPT VIEWER (RTL-FRIENDLY)
  // ---------------------------------------------------------------------------
  function openInspector(n) {
    selected = n;
    inspectorEl.classList.remove('closed');
    syncObsCornerBar();
    if (inspCopyBriefBtn) {
      inspCopyBriefBtn.disabled = false;
      inspCopyBriefBtn.textContent = '📋 Copy Brief';
    }

    // Badges
    const kindLabel = n.kind === 'task' ? 'OPEN TASK' : (n.kind === 'tag' ? 'CONCEPT TAG' : n.kind.toUpperCase());
    const badges = [`<span class="badge badge-accent">${escHtml(kindLabel)}</span>`];
    if (n.wing) badges.push(`<span class="badge">wing: ${escHtml(n.wing)}</span>`);
    if (n.source && n.kind !== 'wing') badges.push(`<span class="badge">${escHtml(n.source)}</span>`);
    if (n.title_source) badges.push(`<span class="badge">${escHtml(n.title_source)}</span>`);
    if (n.kind === 'session') {
      const cls = n.status === 'indexed' ? 'badge-ok' : (n.status === 'needs_export' ? 'badge-danger' : 'badge-warn');
      badges.push(`<span class="badge ${cls}">${escHtml(n.status)}</span>`);
      if (n.is_partial) badges.push(`<span class="badge badge-warn">PARTIAL</span>`);
      if (n.is_pilot) badges.push(`<span class="badge">PILOT</span>`);
    }
    inspBadges.innerHTML = badges.join('');
    inspTitle.textContent = n.title || n.label || n.id;

    const blocks = [];

    if (n.kind === 'session' && (n.is_partial || n.status === 'needs_export' || n.ui_status === 'needs_export')) {
      const reason = n.partial_reason || n.extraction_mode || '';
      const isNeedsExport = n.ui_status === 'needs_export' || n.status === 'needs_export';
      const detail = isNeedsExport
        ? formatNeedsExportReason(reason, n.extraction_mode)
        : (reason || 'Partial transcript extraction.');
      blocks.push(`<div class="insp-alert">
        <div><strong>⚠ ${isNeedsExport ? 'Needs export' : 'Partial extraction'}</strong>${reason ? ` · <code>${escHtml(reason)}</code>` : ''}</div>
        <div style="margin-top:4px;">${escHtml(detail)}</div>
      </div>`);
    }

    // Metadata grid
    const metaCells = [];
    if (n.started_at || n.last_activity_at || n.date) {
      const sDate = (n.started_at || n.date || '—').replace('T', ' ').replace('Z', ' UTC');
      const eDate = (n.last_activity_at || '—').replace('T', ' ').replace('Z', ' UTC');
      metaCells.push(['Dates', `${sDate}\n→ ${eDate}`]);
    }
    if (n.kind === 'session') {
      metaCells.push(['Turns', `${n.turn_count || 0} (user ${n.user_turns || 0} / asst ${n.assistant_turns || 0})`]);
      metaCells.push(['Session Key', n.session_key || '—']);
      if (n.drawer_id) metaCells.push(['MemPalace Drawer', n.drawer_id]);
    } else if (n.drawer_id) {
      metaCells.push(['MemPalace Drawer', n.drawer_id]);
    }
    if (n.source_file) metaCells.push(['Source File', n.source_file]);
    if (n.kind === 'wing' && n.stats) {
      metaCells.push(['Sessions', `${n.stats.sessions} (${n.stats.indexed} indexed)`]);
      metaCells.push(['Decisions / Handoffs', `${n.stats.decisions} / ${n.stats.handoffs}`]);
      metaCells.push(['Partial / Needs Export', `${n.stats.partial} / ${n.stats.needs_export}`]);
      metaCells.push(['Clients', (n.stats.sources || []).join(', ') || '—']);
    }
    if (metaCells.length) {
      blocks.push(`<div class="insp-meta-grid">${metaCells.map(([k, v]) => `
        <div class="meta-box"><div class="meta-k">${escHtml(k)}</div><div class="meta-v">${escHtml(v)}</div></div>`).join('')}</div>`);
    }

    // Summary
    if (n.summary) {
      blocks.push(`<div><h3 class="insp-sec-h">Summary</h3><div class="prose-box" dir="auto">${escHtml(n.summary)}</div></div>`);
    }

    // Outcomes
    if (n.outcomes && n.outcomes.length) {
      blocks.push(`<div><h3 class="insp-sec-h">Outcomes (${n.outcomes.length})</h3>
        <ul class="item-list">${n.outcomes.map(o => `<li class="item-card" dir="auto">${escHtml(o)}</li>`).join('')}</ul></div>`);
    }

    // Decisions (with clickable source_turns chips)
    if (n.decisions && n.decisions.length) {
      blocks.push(`<div><h3 class="insp-sec-h">Decisions (${n.decisions.length})</h3>
        <ul class="item-list">${n.decisions.map(d => `
          <li class="item-card" dir="auto">
            <div>${escHtml(d.decision)}</div>
            ${d.reason ? `<div class="item-reason">السبب: ${escHtml(d.reason)}</div>` : ''}
            ${(d.source_turns && d.source_turns.length) ? `<div class="turn-chips" dir="ltr">${d.source_turns.map(tn =>
              `<button class="turn-chip" data-jump-turn="${escHtml(tn)}" data-jump-key="${escHtml(n.session_key || '')}">turn #${escHtml(tn)}</button>`).join('')}</div>` : ''}
          </li>`).join('')}</ul></div>`);
    }

    // Decision node single reason + cited turns
    if (n.kind === 'decision' && n.origin === 'summary' && n.source_turns && n.source_turns.length) {
      blocks.push(`<div><h3 class="insp-sec-h">Cited Source Turns</h3>
        <div class="turn-chips">${n.source_turns.map(tn =>
          `<button class="turn-chip" data-jump-turn="${escHtml(tn)}" data-jump-key="${escHtml(n.session_key || '')}">turn #${escHtml(tn)}</button>`).join('')}</div></div>`);
    }

    // Open items
    if (n.open_items && n.open_items.length) {
      blocks.push(`<div><h3 class="insp-sec-h">Open Items (${n.open_items.length})</h3>
        <ul class="item-list">${n.open_items.map(o => `<li class="item-card" dir="auto">${escHtml(o)}</li>`).join('')}</ul></div>`);
    }

    // KG Entity Triples
    if (n.kind === 'entity' && n.triples && n.triples.length) {
      blocks.push(`<div><h3 class="insp-sec-h">Temporal KG Triples (${n.triples.length})</h3>
        <ul class="item-list">${n.triples.map(tr => `
          <li class="item-card">
            <div style="font-family:var(--font-mono);font-size:11.5px;">
              <strong>${escHtml(tr.subject)}</strong> —[${escHtml(tr.predicate)}]→ <strong>${escHtml(tr.object)}</strong>
            </div>
            <div class="item-reason">
              ${tr.active ? '<span class="badge badge-ok">ACTIVE</span>' : '<span class="badge badge-warn">EXPIRED</span>'}
              valid_from: ${escHtml(tr.valid_from || '—')} · valid_to: ${escHtml(tr.valid_to || 'present')}
            </div>
          </li>`).join('')}</ul></div>`);
    }

    // Connected Neighbors (plus explicit parent session shortcut for atomic leaf nodes)
    if (n._atomicLeaf && n._parentSessionId && BY_ID.has(n._parentSessionId)) {
      const parentS = BY_ID.get(n._parentSessionId);
      blocks.push(`<div><h3 class="insp-sec-h">Parent Session</h3><div class="neighbor-list">
        <button class="neighbor-btn" data-jump-node="${escHtml(parentS.id)}" dir="auto">[session] ${escHtml(parentS.title || parentS.label)} <span style="color:var(--text-dim)">(open parent)</span></button>
      </div></div>`);
    }
    const adj = ADJ.get(n.id) || [];
    if (adj.length) {
      const seenNb = new Set();
      const items = [];
      adj.forEach(({ neighbor, edge }) => {
        if (seenNb.has(neighbor)) return;
        seenNb.add(neighbor);
        const target = BY_ID.get(neighbor);
        if (!target) return;
        items.push(`<button class="neighbor-btn" data-jump-node="${escHtml(target.id)}" dir="auto">[${escHtml(target.kind)}] ${escHtml(target.label)} <span style="color:var(--text-dim)">(${escHtml(edge.relation || edge.layer)})</span></button>`);
      });
      blocks.push(`<div><h3 class="insp-sec-h">Connected Neighbors (${items.length})</h3><div class="neighbor-list">${items.slice(0, 30).join('')}</div></div>`);
    }

    // Transcript Viewer section (for session & summary decision nodes)
    const tKey = n.session_key;
    if (tKey && (n.kind === 'session' || (n.kind === 'decision' && n.origin === 'summary'))) {
      if (isLive && (n.has_transcript !== false)) {
        const citedList = (n.source_turns || []).join(',');
        blocks.push(`<div><h3 class="insp-sec-h">Transcript (On-Demand Read-Only)</h3>
          <div class="transcript-box">
            <div class="transcript-controls">
              <button class="btn btn-sm" id="btn-load-transcript" data-key="${escHtml(tKey)}">Load Transcript</button>
              ${citedList ? `<button class="btn btn-sm" id="btn-load-cited" data-key="${escHtml(tKey)}" data-turns="${escHtml(citedList)}">Cited Turns (${escHtml(citedList)})</button>` : ''}
              <input id="turn-range-input" placeholder="e.g. 1-5,12" value="${escHtml(citedList)}" />
              <button class="btn btn-sm" id="btn-load-range" data-key="${escHtml(tKey)}">Go</button>
            </div>
            <div id="transcript-output" style="display:flex;flex-direction:column;gap:6px;">
              <span style="color:var(--text-dim);font-size:11.5px;">Click Load Transcript or any turn chip above to read turns on demand.</span>
            </div>
          </div></div>`);
      } else {
        blocks.push(`<div><h3 class="insp-sec-h">Local Transcript Reference</h3>
          <div class="transcript-box">
            <div style="font-size:11.5px;color:var(--text-muted);">Raw transcripts are never embedded in offline HTML exports. Open locally via CLI:</div>
            <div class="cmd-box" id="open-cmd-text">${escHtml(n.open_cmd || '')}</div>
            ${n.transcript_ref ? `<div style="font-family:var(--font-mono);font-size:10.5px;color:var(--text-dim);word-break:break-all;">${escHtml(n.transcript_ref)}</div>` : ''}
            <div><button class="btn btn-sm" id="btn-copy-cmd">Copy Open Command</button></div>
          </div></div>`);
      }
    }

    inspBody.innerHTML = blocks.join('');

    // Wire inspector clicks
    inspBody.querySelectorAll('[data-jump-node]').forEach(btn => {
      btn.addEventListener('click', () => {
        const target = BY_ID.get(btn.dataset.jumpNode);
        if (target) {
          openInspector(target);
          firePulse(target);
          focusNode(target);
          if (layout === 'radial') { egoCenterId = target.id; computeLayoutTargets(false); }
        }
      });
    });

    inspBody.querySelectorAll('[data-jump-turn]').forEach(btn => {
      btn.addEventListener('click', () => {
        const k = btn.dataset.jumpKey;
        const tn = btn.dataset.jumpTurn;
        if (isLive && k) loadTranscriptIntoInspector(k, tn, new Set([tn]));
      });
    });

    const btnLoadT = document.getElementById('btn-load-transcript');
    if (btnLoadT) btnLoadT.addEventListener('click', () => loadTranscriptIntoInspector(btnLoadT.dataset.key, '', new Set(n.source_turns || [])));
    const btnLoadC = document.getElementById('btn-load-cited');
    if (btnLoadC) btnLoadC.addEventListener('click', () => loadTranscriptIntoInspector(btnLoadC.dataset.key, btnLoadC.dataset.turns, new Set(n.source_turns || [])));
    const btnLoadR = document.getElementById('btn-load-range');
    if (btnLoadR) btnLoadR.addEventListener('click', () => {
      const val = (document.getElementById('turn-range-input') || {}).value || '';
      loadTranscriptIntoInspector(btnLoadR.dataset.key, val.trim(), new Set(n.source_turns || []));
    });
    const btnCopy = document.getElementById('btn-copy-cmd');
    if (btnCopy) btnCopy.addEventListener('click', () => {
      const txt = (document.getElementById('open-cmd-text') || {}).textContent || '';
      copyTextSafely(txt).then(ok => { if (ok) btnCopy.textContent = 'Copied ✓'; });
    });
    if (!isBooting) scheduleSaveState();
  }

  async function loadTranscriptIntoInspector(sessionKey, turnsSpec, citedSet) {
    const out = document.getElementById('transcript-output');
    if (!out) return;
    if (transcriptAbortCtrl) {
      try { transcriptAbortCtrl.abort(); } catch (_) {}
    }
    const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
    transcriptAbortCtrl = ctrl;
    const seq = ++transcriptReqSeq;
    out.innerHTML = '<span style="color:var(--accent);font-size:11.5px;">Loading transcript turns...</span>';
    try {
      const qs = new URLSearchParams({ key: sessionKey });
      if (turnsSpec) qs.set('turns', turnsSpec);
      const resp = await fetch('/api/transcript?' + qs.toString(), ctrl ? { signal: ctrl.signal } : undefined);
      const data = await resp.json();
      if (seq !== transcriptReqSeq || (selected && selected.session_key && selected.session_key !== sessionKey)) return;
      const curOut = document.getElementById('transcript-output');
      if (!curOut) return;
      if (!resp.ok) {
        curOut.innerHTML = `<span style="color:var(--danger-text);font-size:11.5px;">${escHtml(data.error || 'Failed to load transcript')}</span>`;
        return;
      }
      const header = `<div style="font-family:var(--font-mono);font-size:10.5px;color:var(--text-muted);">Showing ${data.returned_turns} of ${data.total_turns} turns${data.truncated ? ' (capped)' : ''}</div>`;
      const cards = (data.turns || []).map(tr => {
        const isCited = citedSet && citedSet.has(String(tr.turn));
        return `<div class="turn-card ${isCited ? 'cited' : ''}">
          <div class="turn-card-head">
            <span>#${tr.turn} · ${escHtml(tr.role)}</span>
            <span>${escHtml(tr.time || '')}</span>
          </div>
          <div class="turn-card-text" dir="auto">${escHtml(tr.text)}</div>
        </div>`;
      });
      curOut.innerHTML = header + cards.join('');
    } catch (err) {
      if (err && err.name === 'AbortError') return;
      if (seq !== transcriptReqSeq) return;
      const curOut = document.getElementById('transcript-output');
      if (curOut) curOut.innerHTML = `<span style="color:var(--danger-text);font-size:11.5px;">Network error: ${escHtml(err.message)}</span>`;
    }
  }

  // ---------------------------------------------------------------------------
  // LIVE SEARCH & GROUPED COMMAND POPOVER (/ OR CTRL+K)
  // ---------------------------------------------------------------------------
  function scoreAndExtractSnippet(node, ql, qNorm, tokens, normTokens) {
    const fields = [
      { key: 'title', val: node.title, w: 3.2 },
      { key: 'label', val: node.label, w: 2.5 },
      { key: 'summary', val: node.summary, w: 2.0 },
      { key: 'decision', val: node.decision, w: 2.2 },
      { key: 'reason', val: node.reason, w: 1.4 },
      { key: 'outcomes', val: Array.isArray(node.outcomes) ? node.outcomes.join(' · ') : '', w: 1.6 },
      { key: 'open_items', val: Array.isArray(node.open_items) ? node.open_items.join(' · ') : '', w: 1.5 },
      { key: 'session_key', val: node.session_key, w: 2.4 },
      { key: 'wing', val: node.wing, w: 1.1 },
      { key: 'source', val: node.source, w: 0.9 },
    ];
    let score = 0;
    let bestSnippet = '';
    let bestFieldScore = -1;

    let exact = false;
    const exactKeys = new Set(['title', 'label', 'session_key']);

    for (let i = 0; i < fields.length; i++) {
      const f = fields[i];
      if (!f.val) continue;
      const raw = String(f.val).replace(/\s+/g, ' ').trim();
      if (!raw) continue;
      const rawLow = raw.toLowerCase();
      const rawNorm = normalizeBilingual(raw);
      let fs = 0;
      let matchIdx = -1;

      if (rawLow.includes(ql)) {
        fs = f.w * 1.6;
        matchIdx = rawLow.indexOf(ql);
        if (exactKeys.has(f.key)) exact = true;
      } else if (qNorm && rawNorm.includes(qNorm)) {
        fs = f.w * 1.45;
        matchIdx = rawNorm.indexOf(qNorm);
        if (exactKeys.has(f.key) && qNorm.length >= 3) exact = true;
      } else if (normTokens.length) {
        let hits = 0;
        for (let k = 0; k < normTokens.length; k++) {
          const idx = rawNorm.indexOf(normTokens[k]);
          if (idx !== -1) {
            hits++;
            if (matchIdx === -1) matchIdx = idx;
          }
        }
        if (hits > 0) fs = f.w * (hits / normTokens.length);
      }

      if (fs > 0) {
        score += fs;
        if (fs > bestFieldScore && f.key !== 'title' && f.key !== 'label') {
          bestFieldScore = fs;
          const start = Math.max(0, matchIdx - 28);
          const end = Math.min(raw.length, Math.max(start + 96, matchIdx + 68));
          bestSnippet = (start > 0 ? '…' : '') + raw.slice(start, end).trim() + (end < raw.length ? '…' : '');
        }
      }
    }

    if (!bestSnippet && node.summary) {
      const clean = String(node.summary).replace(/\s+/g, ' ').trim();
      bestSnippet = clean.length > 96 ? clean.slice(0, 95) + '…' : clean;
    }
    return { score, snippet: bestSnippet, exact };
  }

  function searchLocalAll(q) {
    searchMatchMap.clear();
    const ql = String(q || '').trim().toLowerCase();
    if (!ql) {
      searchCountEl.textContent = '';
      return [];
    }
    const qNorm = normalizeBilingual(ql);
    const tokens = ql.split(/\s+/).filter(Boolean);
    const normTokens = qNorm.split(/\s+/).filter(Boolean);
    const ranked = [];

    NODES.forEach(n => {
      if (n._atomicLeaf && !n._parentSessionId && !isAtomicAllowed()) return;
      const res = scoreAndExtractSnippet(n, ql, qNorm, tokens, normTokens);
      if (res.score > 0.35) {
        const vis = isNodeVisible(n);
        const rankScore = res.score + (vis ? 0.35 : 0);
        if (vis) searchMatchMap.set(n.id, rankScore);
        ranked.push({
          node: n,
          score: rankScore,
          rankScore,
          localScore: res.score,
          rawSem: null,
          exactMatch: Boolean(res.exact),
          viaLocal: true,
          viaSemantic: false,
          snippet: res.snippet,
          hiddenByFilter: !vis,
        });
      }
    });

    ranked.sort((a, b) => b.rankScore - a.rankScore);
    searchCountEl.textContent = `${ranked.length} hit${ranked.length === 1 ? '' : 's'}`;
    return ranked;
  }

  function positionSearchDropdown() {
    if (!searchWrap || !searchDropdown) return;
    const wrapRect = searchWrap.getBoundingClientRect();
    const width = Math.min(window.innerWidth - 24, Math.max(wrapRect.width, 420));
    const left = Math.round(Math.max(12, Math.min(wrapRect.left, window.innerWidth - width - 12)));
    const top = Math.round(wrapRect.bottom + 6);
    const maxHeight = Math.max(180, window.innerHeight - wrapRect.bottom - 20);
    searchDropdown.style.top = top + 'px';
    searchDropdown.style.left = left + 'px';
    searchDropdown.style.width = Math.round(width) + 'px';
    searchDropdown.style.maxHeight = Math.round(maxHeight) + 'px';
  }

  function closeSearchDropdown() {
    if (!searchDropdown) return;
    searchDropdown.style.display = 'none';
    dropdownActiveIdx = -1;
    dropdownItems = [];
  }

  function isSearchDropdownOpen() {
    return Boolean(searchDropdown && searchDropdown.style.display !== 'none');
  }

  function highlightDropdownRow(nextIdx, previewCanvas) {
    if (!dropdownItems.length) {
      dropdownActiveIdx = -1;
      return;
    }
    dropdownActiveIdx = Math.max(0, Math.min(dropdownItems.length - 1, nextIdx));
    const rows = searchDropdown.querySelectorAll('.sd-row');
    rows.forEach(r => r.classList.toggle('active', Number(r.dataset.idx) === dropdownActiveIdx));
    const activeRow = searchDropdown.querySelector('.sd-row.active');
    if (activeRow) activeRow.scrollIntoView({ block: 'nearest' });

    if (previewCanvas) {
      const target = dropdownItems[dropdownActiveIdx].node;
      if (target) {
        hovered = target;
        activated.set(target.id, 0.9);
      }
    }
  }

  function renderSearchDropdown(matches, q) {
    if (!searchDropdown) return;
    const trimmed = String(q || '').trim();
    if (!trimmed) {
      closeSearchDropdown();
      return;
    }

    const topMatches = matches.slice(0, 14);
    if (!topMatches.length) {
      dropdownItems = [];
      dropdownActiveIdx = -1;
      searchDropdown.innerHTML = `<div class="sd-empty">No matching sessions, decisions, handoffs, or entities for "${escHtml(trimmed)}".</div>`;
      searchDropdown.style.display = 'block';
      positionSearchDropdown();
      return;
    }

    const groupOrder = [
      ['session', 'Sessions'],
      ['decision', 'Decisions'],
      ['outcome', 'Outcomes'],
      ['task', 'Open Tasks'],
      ['handoff', 'Handoffs'],
      ['entity', 'Entities'],
      ['tag', 'Vault Tags'],
      ['wing', 'Projects'],
    ];
    const buckets = new Map(groupOrder.map(([k]) => [k, []]));
    topMatches.forEach(item => {
      const k = buckets.has(item.node.kind) ? item.node.kind : 'session';
      buckets.get(k).push(item);
    });

    const prevSelectedId = (dropdownActiveIdx >= 0 && dropdownItems[dropdownActiveIdx])
      ? dropdownItems[dropdownActiveIdx].node.id : null;
    dropdownItems = [];
    const html = [];

    groupOrder.forEach(([kind, label]) => {
      const list = buckets.get(kind) || [];
      if (!list.length) return;
      html.push(`<div class="sd-group"><span>${escHtml(label)}</span><span>${list.length}</span></div>`);
      list.forEach(item => {
        const idx = dropdownItems.length;
        dropdownItems.push(item);
        const n = item.node;
        const dotCol = nodeColor(n);
        let scoreLabel = '';
        if (item.viaLocal && item.viaSemantic && item.rawSem) {
          const pct = Math.round(Math.min(0.99, Math.max(0.01, item.rawSem)) * 100);
          scoreLabel = item.exactMatch ? ('Exact · ' + pct + '% sem') : ('Hybrid · ' + pct + '%');
        } else if (item.viaLocal) {
          scoreLabel = item.exactMatch ? 'Exact' : 'Keyword';
        } else if (item.viaSemantic && item.rawSem !== null) {
          scoreLabel = Math.round(Math.min(0.99, Math.max(0.01, item.rawSem)) * 100) + '% sem';
        } else {
          scoreLabel = Number(item.rankScore || item.score || 0).toFixed(1);
        }
        const metaParts = [];
        if (n.wing) metaParts.push(`<span class="sd-wing-pill">${escHtml(n.wing)}</span>`);
        if (n.source && n.kind !== 'wing') metaParts.push(`<span>${escHtml(n.source)}</span>`);
        if (n.date) metaParts.push(`<span>${escHtml(n.date)}</span>`);
        if (item.hiddenByFilter) metaParts.push(`<span class="sd-pill-dim">filtered</span>`);
        if (item.viaLocal && item.viaSemantic) {
          metaParts.push(`<span class="sd-wing-pill" style="border-color:var(--glass-border-hi);color:var(--accent-text);">hybrid</span>`);
        } else if (item.viaSemantic && !item.viaLocal) {
          metaParts.push(`<span class="sd-wing-pill" style="border-color:var(--glass-border-hi);color:var(--accent-text);">semantic</span>`);
        } else if (item.viaLocal && !item.viaSemantic) {
          metaParts.push(`<span class="sd-wing-pill">keyword</span>`);
        }

        html.push(`<div class="sd-row" role="option" data-idx="${idx}" data-node-id="${escHtml(n.id)}">
          <div class="sd-row-top">
            <div class="sd-title-wrap">
              <span class="sd-dot" style="background:${dotCol};box-shadow:0 0 8px ${dotCol};"></span>
              <span class="sd-title" dir="auto">${escHtml(n.title || n.label || n.id)}</span>
            </div>
            <span class="sd-score">${escHtml(scoreLabel)}</span>
          </div>
          ${metaParts.length ? `<div class="sd-meta">${metaParts.join('')}</div>` : ''}
          ${item.snippet ? `<div class="sd-snippet" dir="auto">${escHtml(item.snippet)}</div>` : ''}
        </div>`);
      });
    });

    searchDropdown.innerHTML = html.join('');
    searchDropdown.style.display = 'block';
    positionSearchDropdown();

    if (prevSelectedId) {
      const foundIdx = dropdownItems.findIndex(it => it.node.id === prevSelectedId);
      dropdownActiveIdx = foundIdx;
      if (foundIdx >= 0) highlightDropdownRow(foundIdx, false);
    } else {
      dropdownActiveIdx = -1;
    }

    searchDropdown.querySelectorAll('.sd-row').forEach(row => {
      row.addEventListener('mousedown', ev => {
        ev.preventDefault();
      });
      row.addEventListener('click', () => {
        const idx = Number(row.dataset.idx);
        const chosen = dropdownItems[idx];
        if (chosen && chosen.node) selectSearchResult(chosen.node);
      });
    });
  }

  function resolveJumpNode(n) {
    if (!n) return null;
    if (n._atomicLeaf && !isAtomicAllowed()) {
      if (n._parentSessionId && BY_ID.has(n._parentSessionId)) return BY_ID.get(n._parentSessionId);
      if (n.wing && BY_ID.has('wing:' + n.wing)) return BY_ID.get('wing:' + n.wing);
    }
    return n;
  }

  function ensureNodeVisibleForJump(n) {
    if (!n) return;
    let changed = false;
    if ((!n._atomicLeaf || isAtomicAllowed()) && !filterState.kinds.has(n.kind)) {
      filterState.kinds.add(n.kind);
      changed = true;
    }
    if (n.wing && filterState.wings.size > 0 && !filterState.wings.has(n.wing)) {
      filterState.wings.add(n.wing);
      changed = true;
    }
    const sNode = n.kind === 'session' ? n : (n._parentSessionId ? BY_ID.get(n._parentSessionId) : null);
    if (sNode) {
      if (sNode.source && filterState.sources.size > 0 && !filterState.sources.has(sNode.source)) {
        filterState.sources.add(sNode.source);
        changed = true;
      }
      if (sNode.ui_status && !filterState.statuses.has(sNode.ui_status)) {
        filterState.statuses.add(sNode.ui_status);
        changed = true;
      }
    } else if (n.source && filterState.sources.size > 0 && !filterState.sources.has(n.source)) {
      filterState.sources.add(n.source);
      changed = true;
    }
    if (openItemsOnly && !isNodeVisible(n)) {
      setOpenItemsOnly(false, { skipFit: true, skipSave: true });
      if (recentOpen && recentOpenedByBacklog) {
        recentOpenedByBacklog = false;
        toggleRecent(false);
      }
      changed = true;
    }
    if ((timelineStart || timelineCutoff) && n.kind !== 'wing' && !isNodeInDateRange(n)) {
      if (timelineStart && (!n.date || n.date < timelineStart)) timelineStart = null;
      if (timelineCutoff && (!n.date || n.date > timelineCutoff)) timelineCutoff = null;
      activeDatePreset = null;
      syncDateControlsUI();
      changed = true;
    }
    if (changed) {
      obsLegendSig = '';
      syncEntitiesBtn();
      syncTasksBtn();
      buildProjectPills();
      buildFilterUI();
      computeLayoutTargets(false);
    }
  }

  function selectSearchResult(rawNode) {
    const node = resolveJumpNode(rawNode);
    if (!node) return;
    ensureNodeVisibleForJump(node);
    openInspector(node);
    focusNode(node);
    firePulse(node, Math.max(W, H) * 0.48);
    // Cascade pulse to 1-hop neighbors
    const nbs = hopNeighborhood(node.id, 1, null);
    let delay = 70;
    nbs.forEach(nbId => {
      if (nbId !== node.id) {
        activated.set(nbId, 1.0);
        const nbNode = BY_ID.get(nbId);
        if (nbNode && delay <= 280) {
          const d = delay;
          setTimeout(() => firePulse(nbNode, Math.max(W, H) * 0.28), d);
          delay += 70;
        }
      }
    });
    if (layout === 'radial') {
      egoCenterId = node.id;
      computeLayoutTargets(false);
    }
    closeSearchDropdown();
    scheduleSaveState();
  }

  function mergeServerSearchMatches(localMatches, serverMatches) {
    const byNode = new Map((localMatches || []).map(it => [it.node.id, { ...it }]));
    (serverMatches || []).forEach(m => {
      const node = BY_ID.get(m.node_id);
      if (!node) return;
      const vis = isNodeVisible(node);
      const existing = byNode.get(node.id);
      const rawSem = (m.semantic_score !== undefined && m.semantic_score !== null)
        ? Number(m.semantic_score)
        : (Array.isArray(m.via) && m.via.includes('semantic') ? Number(m.score || 0) : null);
      const serverHasLocal = Array.isArray(m.via) && m.via.includes('local');

      if (existing) {
        if (m.exact) existing.exactMatch = true;
        if (rawSem !== null && Number.isFinite(rawSem)) {
          existing.viaSemantic = true;
          existing.rawSem = rawSem;
          existing.rankScore = Math.max(existing.rankScore, 2.2 + rawSem);
          existing.score = existing.rankScore;
        }
      } else {
        if (rawSem !== null && rawSem < 0.575) return;
        const cleanSum = node.summary ? String(node.summary).replace(/\s+/g, ' ').trim() : '';
        const snippet = cleanSum.length > 96 ? cleanSum.slice(0, 95) + '…' : cleanSum;
        if (rawSem !== null && Number.isFinite(rawSem)) {
          const rankScore = serverHasLocal ? (2.2 + rawSem) : (rawSem * 2.4 + (vis ? 0.15 : 0));
          byNode.set(node.id, {
            node,
            score: rankScore,
            rankScore,
            localScore: serverHasLocal ? Number(m.local_score || m.score || 0) : null,
            rawSem,
            exactMatch: Boolean(m.exact),
            viaLocal: serverHasLocal,
            viaSemantic: true,
            snippet,
            hiddenByFilter: !vis,
          });
        } else if (serverHasLocal || (m.score !== undefined && m.score !== null)) {
          const localS = Number((m.local_score !== undefined && m.local_score !== null) ? m.local_score : (m.score || 0));
          const rankScore = localS + (vis ? 0.35 : 0);
          byNode.set(node.id, {
            node,
            score: rankScore,
            rankScore,
            localScore: localS,
            rawSem: null,
            exactMatch: Boolean(m.exact),
            viaLocal: true,
            viaSemantic: false,
            snippet,
            hiddenByFilter: !vis,
          });
        }
      }
    });

    const merged = Array.from(byNode.values()).sort((a, b) => b.rankScore - a.rankScore);
    searchMatchMap.clear();
    merged.forEach(item => {
      if (!item.hiddenByFilter) searchMatchMap.set(item.node.id, item.rankScore);
    });
    return merged;
  }

  function handleSearchInputChange() {
    const q = searchInput.value;
    const trimmed = q.trim();
    clearTimeout(searchDebounceTimer);
    if (searchAbortCtrl) {
      try { searchAbortCtrl.abort(); } catch (_) {}
      searchAbortCtrl = null;
    }
    const seq = ++searchReqSeq;
    if (!trimmed) {
      searchMatchMap.clear();
      searchCountEl.textContent = '';
      closeSearchDropdown();
      return;
    }

    const mode = isLive ? searchModeEl.value : 'local';
    const localMatches = searchLocalAll(trimmed);
    if (document.activeElement === searchInput) {
      renderSearchDropdown(localMatches, trimmed);
    }

    if (isLive && (mode === 'hybrid' || mode === 'semantic') && trimmed.length >= 2) {
      searchDebounceTimer = setTimeout(async () => {
        const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
        searchAbortCtrl = ctrl;
        try {
          const qs = new URLSearchParams({ q: trimmed, mode });
          const resp = await fetch('/api/search?' + qs.toString(), ctrl ? { signal: ctrl.signal } : undefined);
          if (!resp.ok) return;
          const data = await resp.json();
          if (seq !== searchReqSeq || searchInput.value.trim() !== trimmed) return;

          const baseLocal = (mode === 'semantic' && data.mempalace_available !== false) ? [] : localMatches;
          const merged = mergeServerSearchMatches(baseLocal, data.matches || []);
          searchCountEl.textContent = `${merged.length} hit${merged.length === 1 ? '' : 's'}`;
          if (document.activeElement === searchInput) {
            renderSearchDropdown(merged, trimmed);
          }
        } catch (_) {}
      }, 220);
    }
  }

  async function executeSearchPulse() {
    clearTimeout(searchDebounceTimer);
    if (searchAbortCtrl) {
      try { searchAbortCtrl.abort(); } catch (_) {}
      searchAbortCtrl = null;
    }
    const seq = ++searchReqSeq;
    const q = searchInput.value.trim();
    if (!q) {
      searchMatchMap.clear();
      searchCountEl.textContent = '';
      closeSearchDropdown();
      return;
    }
    const mode = isLive ? searchModeEl.value : 'local';
    let ranked = [];
    if (isLive && (mode === 'hybrid' || mode === 'semantic')) {
      searchCountEl.textContent = '…';
      const ctrl = typeof AbortController !== 'undefined' ? new AbortController() : null;
      searchAbortCtrl = ctrl;
      try {
        const localMatches = mode === 'semantic' ? [] : searchLocalAll(q);
        const qs = new URLSearchParams({ q, mode });
        const resp = await fetch('/api/search?' + qs.toString(), ctrl ? { signal: ctrl.signal } : undefined);
        if (!resp.ok) throw new Error('Search request failed');
        const data = await resp.json();
        if (seq !== searchReqSeq || searchInput.value.trim() !== q) return;
        const baseLocal = (mode === 'semantic' && data.mempalace_available !== false) ? [] : (localMatches.length ? localMatches : searchLocalAll(q));
        ranked = mergeServerSearchMatches(baseLocal, data.matches || []);
        searchCountEl.textContent = `${ranked.length} hit${ranked.length === 1 ? '' : 's'}`;
      } catch (err) {
        if (err && err.name === 'AbortError') return;
        if (seq !== searchReqSeq) return;
        ranked = searchLocalAll(q);
      }
    } else {
      ranked = searchLocalAll(q);
    }
    if (seq !== searchReqSeq) return;

    if (ranked.length) {
      ranked.slice(0, 4).forEach((item, i) => {
        const pNode = resolveJumpNode(item.node);
        if (!pNode) return;
        setTimeout(() => firePulse(pNode, Math.max(W, H) * 0.45), i * 95);
        activated.set(pNode.id, 1.0);
      });
      const top = resolveJumpNode(ranked[0].node);
      if (top) {
        ensureNodeVisibleForJump(top);
        openInspector(top);
        focusNode(top);
        if (layout === 'radial') { egoCenterId = top.id; computeLayoutTargets(false); }
      }
    }
    closeSearchDropdown();
  }

  // ---------------------------------------------------------------------------
  // SKIN, LAYOUT, DOCK, OPEN ITEMS & PERSISTENCE
  // ---------------------------------------------------------------------------
  function closeAllTopMenus(exceptPop) {
    [popSkin, popLayout, popProj, popView].forEach(p => {
      if (p && p !== exceptPop) p.classList.remove('open');
    });
    [
      [btnSkinMenu, popSkin],
      [btnLayoutMenu, popLayout],
      [btnProjMenu, popProj],
      [btnViewMenu, popView],
    ].forEach(([btn, pop]) => {
      if (btn && pop) btn.classList.toggle('active', pop.classList.contains('open'));
    });
  }

  function toggleTopMenu(popEl) {
    if (!popEl) return;
    const willOpen = !popEl.classList.contains('open');
    closeAllTopMenus(willOpen ? popEl : null);
    if (willOpen) {
      closeSearchDropdown();
      if (tuneOpen) toggleTune(false);
    }
    popEl.classList.toggle('open', willOpen);
    [
      [btnSkinMenu, popSkin],
      [btnLayoutMenu, popLayout],
      [btnProjMenu, popProj],
      [btnViewMenu, popView],
    ].forEach(([btn, pop]) => {
      if (btn && pop) btn.classList.toggle('active', pop.classList.contains('open'));
    });
  }

  function syncTopMenus() {
    const skinEntry = SKIN_CATALOG.find(s => s[0] === skin) || SKIN_CATALOG[0];
    if (lblSkinCur && skinEntry) lblSkinCur.textContent = skinEntry[2];
    if (popSkin) {
      popSkin.innerHTML = SKIN_CATALOG.map(([id, full, , swatch]) => `
        <button type="button" class="menu-opt ${skin === id ? 'active' : ''}" data-menu-skin="${id}">
          <span style="display:inline-flex;align-items:center;gap:8px;"><span class="swatch" style="background:${swatch}"></span><span>${escHtml(full)}</span></span>
          <span class="menu-check">✓</span>
        </button>`).join('');
      popSkin.querySelectorAll('[data-menu-skin]').forEach(btn => {
        btn.addEventListener('click', () => {
          closeAllTopMenus();
          selectUserSkin(btn.dataset.menuSkin);
        });
      });
    }

    const layoutEntry = LAYOUT_CATALOG.find(l => l[0] === layout) || LAYOUT_CATALOG[0];
    if (lblLayoutCur && layoutEntry) lblLayoutCur.textContent = layoutEntry[2];
    if (popLayout) {
      popLayout.innerHTML = LAYOUT_CATALOG.map(([id, full]) => `
        <button type="button" class="menu-opt ${layout === id ? 'active' : ''}" data-menu-layout="${id}">
          <span>${escHtml(full)}</span>
          <span class="menu-check">✓</span>
        </button>`).join('');
      popLayout.querySelectorAll('[data-menu-layout]').forEach(btn => {
        btn.addEventListener('click', () => {
          closeAllTopMenus();
          selectUserLayout(btn.dataset.menuLayout);
        });
      });
    }

    const wings = RAW.wings || [];
    const allWings = wings.map(w => w.wing);
    const allSelected = allWings.length === 0 || allWings.every(w => filterState.wings.has(w));
    if (lblProjCur) {
      if (allSelected) lblProjCur.textContent = `All (${allWings.length})`;
      else if (filterState.wings.size === 1) lblProjCur.textContent = Array.from(filterState.wings)[0];
      else lblProjCur.textContent = `${filterState.wings.size}/${allWings.length} Projects`;
    }
    if (popProj) {
      const rows = [
        `<button type="button" class="menu-opt ${allSelected ? 'active' : ''}" data-proj-all="1">
          <span>Show All Projects (${allWings.length})</span>
          <span class="menu-check">✓</span>
        </button>`,
        `<div class="pop-sec-lbl">Click name to solo · Box to multi-select</div>`,
        ...wings.map(w => {
          const on = filterState.wings.has(w.wing);
          const cnt = w.stats ? w.stats.sessions : 0;
          return `<div class="proj-pop-row">
            <input type="checkbox" data-proj-cb="${escHtml(w.wing)}" ${on ? 'checked' : ''} style="accent-color:var(--accent);cursor:pointer;" />
            <button type="button" class="proj-pop-solo ${on ? '' : 'dimmed'}" data-proj-solo="${escHtml(w.wing)}">
              <span class="swatch" style="background:${w.color}"></span>
              <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${escHtml(w.wing)}</span>
            </button>
            <span class="flt-cnt">${cnt}</span>
          </div>`;
        }),
      ];
      popProj.innerHTML = rows.join('');
      const allBtn = popProj.querySelector('[data-proj-all]');
      if (allBtn) {
        allBtn.addEventListener('click', () => {
          filterState.wings = new Set(allWings);
          buildProjectPills();
          buildFilterUI();
          computeLayoutTargets(false);
          fitVisibleCamera();
          if (recentOpen) renderRecentPanel();
          scheduleSaveState();
          closeAllTopMenus();
        });
      }
      popProj.querySelectorAll('[data-proj-solo]').forEach(btn => {
        btn.addEventListener('click', () => {
          const val = btn.dataset.projSolo;
          if (filterState.wings.size === 1 && filterState.wings.has(val)) {
            filterState.wings = new Set(allWings);
          } else {
            filterState.wings = new Set([val]);
          }
          buildProjectPills();
          buildFilterUI();
          computeLayoutTargets(false);
          fitVisibleCamera();
          if (filterState.wings.size === 1) {
            const wNode = BY_ID.get('wing:' + val);
            if (wNode) firePulse(wNode);
          }
          if (recentOpen) renderRecentPanel();
          scheduleSaveState();
          closeAllTopMenus();
        });
      });
      popProj.querySelectorAll('[data-proj-cb]').forEach(cb => {
        cb.addEventListener('change', () => {
          const val = cb.dataset.projCb;
          if (cb.checked) filterState.wings.add(val);
          else if (filterState.wings.size > 1) filterState.wings.delete(val);
          else cb.checked = true;
          buildProjectPills();
          buildFilterUI();
          computeLayoutTargets(false);
          fitVisibleCamera();
          if (recentOpen) renderRecentPanel();
          scheduleSaveState();
        });
      });
    }

    if (btnViewMenu) {
      const hasCustomView = labelMode !== 'auto'
        || hopMode > 0
        || filterState.layers.size < VALID_LAYERS_LIST.length;
      btnViewMenu.classList.toggle('has-dot', hasCustomView);
    }
    const hasDateFilter = Boolean(timelineStart || timelineCutoff);
    if (bottomHudEl) {
      const expandTime = timelineExpanded || (!timelineUserCollapsed && (layout === 'timeline' || hasDateFilter || timelinePlaying));
      bottomHudEl.classList.toggle('time-expanded', expandTime);
    }
    if (timePillLbl) {
      timePillLbl.textContent = formatDateRangeLabel();
    }
    if (btnTimelineToggle) {
      btnTimelineToggle.classList.toggle('active', hasDateFilter || timelineExpanded || layout === 'timeline');
    }
  }

  function syncObsCornerBar() {
    const isObs = isObsidianMode();
    const inspOpen = Boolean(inspectorEl && !inspectorEl.classList.contains('closed'));
    if (canvasDockEl) {
      canvasDockEl.classList.toggle('insp-shifted', inspOpen);
    }
    if (bottomHudEl) {
      bottomHudEl.classList.toggle('insp-shifted', inspOpen);
    }
    if (obsCornerBar) {
      const showCorner = isObs && !tuneOpen && !inspOpen;
      obsCornerBar.classList.toggle('visible', showCorner);
    }
    if (btnObsTimelapseHud) {
      btnObsTimelapseHud.style.display = layout === 'dandelion' ? 'inline-flex' : 'none';
    }
    const curStyle = tuneState.obsStyle || 'charcoal';
    obsPresetBtns.forEach(btn => {
      btn.classList.toggle('active', btn.dataset.obsPreset === curStyle);
    });
    if (obsLegendEl) {
      obsLegendEl.classList.toggle('visible', isObs);
      obsLegendEl.classList.toggle('collapsed', obsLegendCollapsed);
      const recentVis = !recentPanel.classList.contains('collapsed');
      const fltVis = !filtersPanel.classList.contains('collapsed');
      obsLegendEl.classList.toggle('shifted', fltVis && !recentVis);
      obsLegendEl.classList.toggle('shifted-wide', recentVis);
    }
    if (!isObs) {
      obsHoverGroup = null;
      obsPinnedGroup = null;
    }
  }

  const ROLE_KINDS_BY_GROUP = {
    'role:hub': ['wing'],
    'role:session': ['session'],
    'role:handoff': ['handoff'],
    'role:decision': ['decision'],
    'role:outcome': ['outcome'],
    'role:task': ['task'],
    'role:entity': ['entity'],
    'role:tag': ['tag'],
  };

  function isObsGroupVisible(gKey) {
    if (ROLE_KINDS_BY_GROUP[gKey]) {
      return ROLE_KINDS_BY_GROUP[gKey].some(k => filterState.kinds.has(k));
    }
    if (gKey && gKey.startsWith('wing:')) {
      return filterState.wings.has(gKey.slice(5));
    }
    if (gKey && gKey.startsWith('src:')) {
      const sg = OBSIDIAN_SOURCE_GROUPS.find(g => g.key === gKey);
      if (!sg || !sg.sources.length) return true;
      return sg.sources.some(s => filterState.sources.has(s));
    }
    if (gKey === 'moc:hub') {
      return filterState.kinds.has('wing') || filterState.kinds.has('session');
    }
    return true;
  }

  function toggleObsGroupVisibility(gKey) {
    if (gKey === 'role:task') {
      toggleOpenTasks(!filterState.kinds.has('task'));
      return;
    }
    if (gKey === 'role:entity') {
      toggleEntities(!filterState.kinds.has('entity'));
      return;
    }
    if (gKey === 'role:tag') {
      toggleConceptTags(!filterState.kinds.has('tag'));
      return;
    }
    if (ROLE_KINDS_BY_GROUP[gKey]) {
      const ks = ROLE_KINDS_BY_GROUP[gKey];
      const currentlyOn = ks.some(k => filterState.kinds.has(k));
      ks.forEach(k => {
        if (currentlyOn) filterState.kinds.delete(k);
        else filterState.kinds.add(k);
      });
      if (currentlyOn && obsPinnedGroup === gKey) obsPinnedGroup = null;
      obsLegendSig = '';
      buildFilterUI();
      computeLayoutTargets(false);
      if (recentOpen) renderRecentPanel();
      scheduleSaveState();
      return;
    }
    if (gKey && gKey.startsWith('src:')) {
      const sg = OBSIDIAN_SOURCE_GROUPS.find(g => g.key === gKey);
      if (!sg || !sg.sources.length) return;
      const currentlyOn = sg.sources.some(s => filterState.sources.has(s));
      sg.sources.forEach(s => {
        if (currentlyOn) filterState.sources.delete(s);
        else filterState.sources.add(s);
      });
      if (filterState.sources.size === 0) {
        (RAW.sources || ['antigravity', 'antigravity-ide', 'antigravity-cli', 'codex', 'claude']).forEach(s => filterState.sources.add(s));
      } else if (currentlyOn && obsPinnedGroup === gKey) {
        obsPinnedGroup = null;
      }
      obsLegendSig = '';
      buildFilterUI();
      computeLayoutTargets(false);
      fitVisibleCamera();
      if (recentOpen) renderRecentPanel();
      scheduleSaveState();
      return;
    }
    if (gKey && gKey.startsWith('wing:')) {
      const wName = gKey.slice(5);
      if (filterState.wings.has(wName) && filterState.wings.size > 1) {
        filterState.wings.delete(wName);
        if (obsPinnedGroup === gKey) obsPinnedGroup = null;
      } else {
        filterState.wings.add(wName);
      }
      obsLegendSig = '';
      buildFilterUI();
      buildProjectPills();
      computeLayoutTargets(false);
      fitVisibleCamera();
      if (recentOpen) renderRecentPanel();
      scheduleSaveState();
    }
  }

  function renderObsidianLegend(visNodes) {
    if (!obsLegendEl || !obsLegendListEl) return;
    if (!isObsidianMode()) {
      if (obsLegendEl.classList.contains('visible')) obsLegendEl.classList.remove('visible');
      return;
    }
    const recentVis = !recentPanel.classList.contains('collapsed');
    const fltVis = !filtersPanel.classList.contains('collapsed');
    obsLegendEl.classList.toggle('shifted', fltVis && !recentVis);
    obsLegendEl.classList.toggle('shifted-wide', recentVis);
    obsLegendEl.classList.add('visible');

    const style = tuneState.obsStyle || 'charcoal';
    const groupBy = tuneState.obsGroupBy || 'role';
    if (obsGroupByEl && obsGroupByEl.value !== groupBy) obsGroupByEl.value = groupBy;

    const counts = new Map();
    for (let i = 0; i < visNodes.length; i++) {
      const gk = obsidianNodeGroupKey(visNodes[i]);
      counts.set(gk, (counts.get(gk) || 0) + 1);
    }

    let groups = [];
    if (groupBy === 'role') {
      const atomicOn = isAtomicAllowed();
      groups = OBSIDIAN_CLASSIC_ROLE_GROUPS
        .filter(g => atomicOn || (g.key !== 'role:outcome' && g.key !== 'role:task' && g.key !== 'role:tag'))
        .map(g => ({
          ...g,
          count: counts.get(g.key) || 0,
          visible: isObsGroupVisible(g.key),
          canToggle: true,
        }));
    } else if (groupBy === 'source') {
      groups = OBSIDIAN_SOURCE_GROUPS.map(g => ({
        ...g,
        count: counts.get(g.key) || 0,
        visible: isObsGroupVisible(g.key),
        canToggle: g.sources.length > 0,
      })).filter(g => g.count > 0 || !g.visible);
    } else if (groupBy === 'status') {
      groups = OBSIDIAN_STATUS_GROUPS.map(g => ({
        ...g,
        count: counts.get(g.key) || 0,
        visible: true,
        canToggle: false,
      })).filter(g => g.count > 0);
    } else {
      if (style === 'midnight' && (counts.get('moc:hub') || 0) > 0) {
        groups.push({ key: 'moc:hub', label: 'MOC Hub', color: MIDNIGHT_HUB_COLOR, count: counts.get('moc:hub') || 0, visible: true, canToggle: false });
      }
      const rankMap = obsidianSim && obsidianSim.wingRank;
      const wingsOrdered = (RAW.wings || []).slice().sort((a, b) => {
        const ra = rankMap && rankMap.has(a.wing) ? rankMap.get(a.wing) : 99;
        const rb = rankMap && rankMap.has(b.wing) ? rankMap.get(b.wing) : 99;
        return ra - rb;
      });
      wingsOrdered.forEach(w => {
        const key = 'wing:' + w.wing;
        const cnt = counts.get(key) || 0;
        const vis = isObsGroupVisible(key);
        if (cnt > 0 || !vis) {
          groups.push({
            key,
            label: w.wing,
            color: obsidianWingBouquetColor(w.wing),
            count: cnt,
            visible: vis,
            canToggle: true,
          });
        }
      });
    }

    if (obsPinnedGroup && !groups.some(g => g.key === obsPinnedGroup && g.visible)) {
      obsPinnedGroup = null;
    }
    if (btnObsLegClear) {
      btnObsLegClear.style.display = obsPinnedGroup ? 'inline-flex' : 'none';
    }

    const sig = style + '|' + groupBy + '|' + (obsPinnedGroup || '') + '|' + groups.map(g => `${g.key}:${g.count}:${g.visible ? 1 : 0}:${g.color}`).join(',');
    if (sig === obsLegendSig) return;
    obsLegendSig = sig;

    obsLegendListEl.innerHTML = groups.map(g => `
      <div class="obs-leg-row-wrap">
        <button type="button" class="obs-leg-row ${obsPinnedGroup === g.key ? 'active' : ''} ${g.visible ? '' : 'is-hidden'}" data-leg-key="${escHtml(g.key)}" title="${g.visible ? `Click to spotlight ${escHtml(g.label)} (${g.count} nodes)` : `${escHtml(g.label)} is hidden — click 👁 to show`}">
          <span class="obs-leg-left">
            <span class="obs-leg-dot" style="background:${g.color}"></span>
            <span class="obs-leg-name">${escHtml(g.label)}</span>
          </span>
          <span class="obs-leg-cnt">${g.count}</span>
        </button>
        ${g.canToggle ? `<button type="button" class="obs-leg-eye ${g.visible ? '' : 'is-off'}" data-leg-eye="${escHtml(g.key)}" title="${g.visible ? `Hide ${escHtml(g.label)}` : `Show ${escHtml(g.label)}`}" aria-label="Toggle ${escHtml(g.label)} visibility">👁</button>` : ''}
      </div>`).join('');

    obsLegendListEl.querySelectorAll('.obs-leg-row').forEach(btn => {
      const gk = btn.dataset.legKey;
      btn.addEventListener('mouseenter', () => { if (isObsGroupVisible(gk)) obsHoverGroup = gk; });
      btn.addEventListener('mouseleave', () => { if (obsHoverGroup === gk) obsHoverGroup = null; });
      btn.addEventListener('click', () => {
        if (!isObsGroupVisible(gk)) {
          toggleObsGroupVisibility(gk);
          return;
        }
        obsPinnedGroup = (obsPinnedGroup === gk) ? null : gk;
        obsLegendSig = '';
      });
    });
    obsLegendListEl.querySelectorAll('.obs-leg-eye').forEach(eyeBtn => {
      eyeBtn.addEventListener('click', ev => {
        ev.stopPropagation();
        toggleObsGroupVisibility(eyeBtn.dataset.legEye);
      });
    });
  }

  function applySkin(nextSkin, opts) {
    const normSkin = nextSkin === 'obsidian_classic' ? 'obsidian' : nextSkin;
    if (!VALID_SKINS_SET.has(normSkin)) return;
    skin = normSkin;
    obsPinnedGroup = null;
    obsHoverGroup = null;
    obsLegendSig = '';
    document.body.setAttribute('data-skin', skin);
    document.body.setAttribute('data-obs-style', tuneState.obsStyle || 'charcoal');
    document.querySelectorAll('#skin-pills .pill').forEach(b => b.classList.toggle('active', b.dataset.skin === skin));
    syncTuneUI();
    syncTopMenus();
    if (!isBooting && !(opts && opts.skipSave)) scheduleSaveState();
  }

  function fitNodesIn2D(nodeList, minZ, maxZ, pad) {
    if (!nodeList || !nodeList.length) return;
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    nodeList.forEach(n => {
      const off = getNodeOffset(n.id);
      const nx = n.tx + off.dx, ny = n.ty + off.dy;
      if (nx < minX) minX = nx;
      if (nx > maxX) maxX = nx;
      if (ny < minY) minY = ny;
      if (ny > maxY) maxY = ny;
    });
    const spanX = Math.max(180, maxX - minX) + (pad || 84);
    const spanY = Math.max(180, maxY - minY) + (pad || 84);
    const availW = Math.max(320, W - 76);
    const availH = Math.max(260, H - hudTopPx - hudBottomPx - 32);
    const fitZ = Math.max(minZ || 0.45, Math.min(maxZ || 1.08, availW / spanX, availH / spanY));
    const midX = (minX + maxX) * 0.5;
    const midY = (minY + maxY) * 0.5;
    targetZoom = fitZ;
    targetPanX = -midX * fitZ;
    targetPanY = -midY * fitZ;
  }

  function fitVisibleCamera(opts) {
    const vis = NODES.filter(isNodeVisible);
    if (!vis.length) return;
    if (!is3DMode()) {
      fitNodesIn2D(vis, (opts && opts.minZoom) || 0.16, (opts && opts.maxZoom) || 1.32, (opts && opts.pad) || 96);
      return;
    }
    const cy = Math.cos(targetRotY), sy = Math.sin(targetRotY);
    const cx = Math.cos(targetRotX), sx = Math.sin(targetRotX);
    const fov = 680;
    let minPX = Infinity, maxPX = -Infinity, minPY = Infinity, maxPY = -Infinity;
    vis.forEach(n => {
      const off = getNodeOffset(n.id);
      const wx = n.tx + off.dx, wy = n.ty + off.dy, wz = n.tz + off.dz;
      const x1 = wx * cy - wz * sy;
      const z1 = wx * sy + wz * cy;
      const y2 = wy * cx - z1 * sx;
      const z2 = wy * sx + z1 * cx;
      const depth = Math.max(180, fov + z2);
      const s = fov / depth;
      const px = x1 * s;
      const py = y2 * s;
      if (px < minPX) minPX = px;
      if (px > maxPX) maxPX = px;
      if (py < minPY) minPY = py;
      if (py > maxPY) maxPY = py;
    });
    const spanX = Math.max(180, maxPX - minPX) + ((opts && opts.pad) || 110);
    const spanY = Math.max(180, maxPY - minPY) + ((opts && opts.pad) || 110);
    const availW = Math.max(300, W - 80);
    const availH = Math.max(240, H - hudTopPx - hudBottomPx - 36);
    const fitZ = Math.max((opts && opts.minZoom) || 0.28, Math.min((opts && opts.maxZoom) || 1.35, availW / spanX, availH / spanY));
    const midPX = (minPX + maxPX) * 0.5;
    const midPY = (minPY + maxPY) * 0.5;
    targetZoom = fitZ;
    targetPanX = -midPX * fitZ;
    targetPanY = -midPY * fitZ;
  }

  function fitOrbitalCamera() {
    fitNodesIn2D(NODES.filter(isNodeVisible), 0.16, 1.08, 96);
  }

  function fitClusterCamera(wingName) {
    const clusterNodes = NODES.filter(n => n.wing === wingName && isNodeVisible(n));
    if (is3DMode()) {
      fitVisibleCamera({ minZoom: 0.48, maxZoom: 1.55, pad: 100 });
    } else {
      fitNodesIn2D(clusterNodes, 0.65, 1.85, 84);
    }
  }

  function applyLayout(nextLayout, opts) {
    if (!VALID_LAYOUTS_SET.has(nextLayout)) return;
    const prevLayout = layout;
    layout = nextLayout;
    if (layout !== 'dandelion' && obsidianSim.timelapseActive) stopObsidianTimelapse();
    if (layout === 'dandelion' && prevLayout !== 'dandelion') obsidianSimForceFresh = true;
    if ((prevLayout === 'dandelion') !== (layout === 'dandelion')) {
      obsLegendSig = '';
      buildFilterUI();
    }
    document.querySelectorAll('#layout-pills .pill').forEach(b => b.classList.toggle('active', b.dataset.layout === layout));
    computeLayoutTargets(false);
    if (!(opts && opts.skipFit)) {
      if (layout === 'orbital') fitOrbitalCamera();
      else fitVisibleCamera();
    }
    syncStageCursorClass();
    syncTagsBtn();
    syncTuneUI();
    syncTopMenus();
    if (!isBooting && !(opts && opts.skipSave)) scheduleSaveState();
  }

  function syncStageCursorClass() {
    canvas.classList.toggle('pan-ready', !moveMode && !hovered && !hoveredEdge && (panMode || spacePressed || !is3DMode()));
  }

  function setPanMode(on) {
    panMode = Boolean(on);
    if (btnPan) {
      btnPan.textContent = '🖐 Pan';
      btnPan.classList.toggle('active', panMode);
      btnPan.setAttribute('aria-pressed', panMode ? 'true' : 'false');
    }
    syncStageCursorClass();
  }

  function setMoveMode(on) {
    moveMode = Boolean(on);
    if (btnMove) {
      btnMove.textContent = '✋ Move';
      btnMove.classList.toggle('active', moveMode);
      btnMove.setAttribute('aria-pressed', moveMode ? 'true' : 'false');
    }
    syncStageCursorClass();
  }

  function setOpenItemsOnly(on, opts) {
    openItemsOnly = Boolean(on);
    if (openItemsOnly && !filterState.kinds.has('task')) {
      filterState.kinds.add('task');
      syncTasksBtn();
      buildFilterUI();
    }
    if (btnOpenItems) {
      btnOpenItems.classList.toggle('active', openItemsOnly);
      btnOpenItems.setAttribute('aria-pressed', openItemsOnly ? 'true' : 'false');
    }
    obsLegendSig = '';
    if (!(opts && opts.skipFit)) {
      computeLayoutTargets(false);
      fitVisibleCamera();
      // Auto-open the readable Open Tasks Backlog drawer on user click so tasks are immediately understandable!
      if (openItemsOnly && !recentOpen) {
        recentOpenedByBacklog = true;
        toggleRecent(true);
      } else if (!openItemsOnly && recentOpen && recentOpenedByBacklog) {
        recentOpenedByBacklog = false;
        toggleRecent(false);
      }
    }
    if (recentOpen) renderRecentPanel();
    syncObsCornerBar();
    if (!isBooting && !(opts && opts.skipSave)) scheduleSaveState();
  }

  function toggleDock(forceState, opts) {
    dockCollapsed = typeof forceState === 'boolean' ? forceState : !dockCollapsed;
    if (pillDock) pillDock.classList.toggle('dock-collapsed', dockCollapsed);
    if (btnDockToggle) {
      btnDockToggle.textContent = '⊞ Bar';
      btnDockToggle.classList.toggle('active', !dockCollapsed);
    }
    syncHudBounds();
    if (isSearchDropdownOpen()) positionSearchDropdown();
    if (!isBooting && !(opts && opts.skipSave)) scheduleSaveState();
  }

  function pushDiveSnapshot() {
    diveHistory.push({
      prevWings: new Set(filterState.wings),
      panX: targetPanX,
      panY: targetPanY,
      zoom: targetZoom,
      rotX: targetRotX,
      rotY: targetRotY,
    });
  }

  function popDiveHistory() {
    if (diveHistory.length > 0) {
      const prev = diveHistory.pop();
      filterState.wings = new Set(prev.prevWings);
      buildProjectPills();
      buildFilterUI();
      computeLayoutTargets(false);
      targetPanX = prev.panX;
      targetPanY = prev.panY;
      targetZoom = prev.zoom;
      targetRotX = prev.rotX;
      targetRotY = prev.rotY;
      scheduleSaveState();
      return true;
    }
    if (selected) {
      selected = null;
      inspectorEl.classList.add('closed');
      if (inspCopyBriefBtn) inspCopyBriefBtn.disabled = true;
      syncObsCornerBar();
      scheduleSaveState();
      return true;
    }
    return false;
  }

  function serializeOffsets() {
    const out = {};
    userOffsets.forEach((m, lName) => {
      if (!m || !m.size) return;
      const sub = {};
      m.forEach((v, nid) => {
        if (v && (Math.abs(v.dx) > 0.01 || Math.abs(v.dy) > 0.01 || Math.abs(v.dz) > 0.01)) {
          sub[nid] = {
            dx: Number(v.dx.toFixed(2)),
            dy: Number(v.dy.toFixed(2)),
            dz: Number(v.dz.toFixed(2)),
          };
        }
      });
      if (Object.keys(sub).length) out[lName] = sub;
    });
    return out;
  }

  function restoreOffsets(raw) {
    userOffsets.clear();
    if (!raw || typeof raw !== 'object') return;
    Object.keys(raw).forEach(lName => {
      if (!VALID_LAYOUTS_SET.has(lName)) return;
      const entries = raw[lName];
      if (!entries || typeof entries !== 'object') return;
      const m = new Map();
      Object.keys(entries).forEach(nid => {
        const v = entries[nid];
        if (!v || typeof v !== 'object') return;
        const dx = Number(v.dx), dy = Number(v.dy), dz = Number(v.dz || 0);
        if (Number.isFinite(dx) && Number.isFinite(dy) && Number.isFinite(dz)) {
          m.set(nid, { dx, dy, dz });
        }
      });
      if (m.size) userOffsets.set(lName, m);
    });
  }

  function buildHashString() {
    const allWings = (RAW.wings || []).map(w => w.wing);
    const isAllWings = allWings.length === 0 || allWings.every(w => filterState.wings.has(w));
    const projVal = isAllWings
      ? 'all'
      : Array.from(filterState.wings).map(encodeURIComponent).join(',');
    const parts = [
      'skin=' + encodeURIComponent(skin),
      'layout=' + encodeURIComponent(layout),
      'project=' + projVal,
      'open=' + (openItemsOnly ? '1' : '0'),
    ];
    if (timelineStart) {
      parts.push('from=' + encodeURIComponent(timelineStart));
    }
    if (timelineCutoff) {
      parts.push('to=' + encodeURIComponent(timelineCutoff));
    }
    if (selected && selected.id) {
      parts.push('node=' + encodeURIComponent(selected.id));
    }
    return '#' + parts.join('&');
  }

  function savePersistedState() {
    const allWings = (RAW.wings || []).map(w => w.wing);
    const isAllWings = allWings.length === 0 || allWings.every(w => filterState.wings.has(w));
    const payload = {
      uiVersion: 7,
      skin,
      layout,
      labelMode,
      hopMode,
      openItemsOnly,
      dockCollapsed,
      selectedWings: isAllWings ? '__all__' : Array.from(filterState.wings),
      layers: Array.from(filterState.layers),
      kinds: Array.from(filterState.kinds),
      userOffsets: serializeOffsets(),
      tune: { ...tuneState },
      syncPrefs: { ...syncPrefs },
    };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
    } catch (_) {}
    try {
      const nextHash = buildHashString();
      if (window.location.hash !== nextHash) {
        history.replaceState(null, '', nextHash);
      }
    } catch (_) {}
  }

  function scheduleSaveState() {
    if (isBooting) return;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(savePersistedState, 180);
  }

  function parseHashState() {
    const raw = (window.location.hash || '').replace(/^#/, '');
    if (!raw) return { hasHash: false };
    try {
      const params = new URLSearchParams(raw);
      const hSkinRaw = params.get('skin');
      const hSkin = hSkinRaw === 'obsidian_classic' ? 'obsidian' : hSkinRaw;
      const hLayout = params.get('layout');
      const hProj = params.get('project');
      const hOpen = params.get('open');
      const hNode = params.get('node');
      const hFrom = params.get('from');
      const hTo = params.get('to');
      return {
        hasHash: true,
        skin: hSkin && VALID_SKINS_SET.has(hSkin) ? hSkin : null,
        layout: hLayout && VALID_LAYOUTS_SET.has(hLayout) ? hLayout : null,
        project: hProj,
        open: hOpen === null ? null : (hOpen === '1' || hOpen === 'true'),
        node: hNode || null,
        from: hFrom && isValidIsoDate(hFrom) ? hFrom : null,
        to: hTo && isValidIsoDate(hTo) ? hTo : null,
      };
    } catch (_) {
      return { hasHash: false };
    }
  }

  function loadSavedState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      return (parsed && typeof parsed === 'object') ? parsed : null;
    } catch (_) {
      return null;
    }
  }

  function applyRestoredState(fromHashChange) {
    const hash = parseHashState();
    const saved = fromHashChange ? null : loadSavedState();

    const explicitBootSkin = Boolean(BOOT.defaultSkin && BOOT.defaultSkin !== 'nebula' && VALID_SKINS_SET.has(BOOT.defaultSkin));
    const explicitBootLayout = Boolean(BOOT.defaultLayout && BOOT.defaultLayout !== 'force3d' && VALID_LAYOUTS_SET.has(BOOT.defaultLayout));

    const savedV6 = Boolean(saved && (Number(saved.uiVersion || 0) >= 6 || saved.hasCleanGraphV5));
    const savedV7 = Boolean(saved && Number(saved.uiVersion || 0) >= 7);
    if (!fromHashChange && saved) {
      if (typeof saved.labelMode === 'string' && ['off', 'minimal', 'auto', 'all'].includes(saved.labelMode)) {
        labelMode = saved.labelMode;
      }
      if (typeof saved.hopMode === 'number' && [0, 1, 2].includes(saved.hopMode)) {
        hopMode = saved.hopMode;
        btnHop.textContent = hopMode === 0 ? 'Hop: Off' : `Hop: ${hopMode}-hop`;
        btnHop.classList.toggle('active', hopMode > 0);
      }
      if (savedV6 && typeof saved.dockCollapsed === 'boolean') {
        toggleDock(saved.dockCollapsed, { skipSave: true });
      } else {
        toggleDock(true, { skipSave: true });
      }
      if (savedV6 && Array.isArray(saved.layers)) {
        const nextLayers = saved.layers.filter(l => VALID_LAYERS_LIST.includes(l));
        if (nextLayers.length || saved.layers.length === 0) {
          filterState.layers = new Set(nextLayers);
        }
      }
      if (savedV6 && Array.isArray(saved.kinds)) {
        const nextKinds = saved.kinds.filter(k => VALID_KINDS_LIST.includes(k));
        if (nextKinds.length || saved.kinds.length === 0) {
          filterState.kinds = new Set(nextKinds);
          if (!savedV7) filterState.kinds.delete('tag');
        }
      }
      if (saved.userOffsets) {
        restoreOffsets(saved.userOffsets);
      }
      if (saved.tune && typeof saved.tune === 'object') {
        const st = saved.tune;
        if (Number.isFinite(Number(st.speed))) tuneState.speed = Math.max(0, Math.min(2.5, Number(st.speed)));
        if (Number.isFinite(Number(st.spread))) tuneState.spread = Math.max(0.55, Math.min(1.85, Number(st.spread)));
        if (Number.isFinite(Number(st.size))) tuneState.size = Math.max(0.6, Math.min(1.75, Number(st.size)));
        if (Number.isFinite(Number(st.glow))) tuneState.glow = Math.max(0.2, Math.min(1.85, Number(st.glow)));
        if (Number.isFinite(Number(st.edges))) tuneState.edges = Math.max(0.2, Math.min(1.9, Number(st.edges)));
        if (typeof st.order === 'string' && VALID_TUNE_ORDERS.has(st.order)) tuneState.order = st.order;
        if (typeof st.geometry === 'string' && VALID_TUNE_GEOMS.has(st.geometry)) tuneState.geometry = st.geometry;
        if (Number.isFinite(Number(st.seed)) && Number(st.seed) >= 0) tuneState.seed = Math.floor(Number(st.seed)) % 999;
        if (savedV6) {
          if (typeof st.obsStyle === 'string' && VALID_OBS_STYLES.has(st.obsStyle)) {
            tuneState.obsStyle = st.obsStyle;
          }
          if (typeof st.obsGroupBy === 'string' && VALID_OBS_GROUPBY.has(st.obsGroupBy)) {
            tuneState.obsGroupBy = st.obsGroupBy;
          }
          if (typeof st.obsOrphans === 'boolean') tuneState.obsOrphans = st.obsOrphans;
        } else {
          tuneState.obsStyle = 'charcoal';
          tuneState.obsGroupBy = 'role';
          tuneState.obsOrphans = true;
        }
        if (Number.isFinite(Number(st.obsCenter))) tuneState.obsCenter = Math.max(0.25, Math.min(2.2, Number(st.obsCenter)));
        if (Number.isFinite(Number(st.obsRepel))) tuneState.obsRepel = Math.max(0.35, Math.min(2.2, Number(st.obsRepel)));
        if (Number.isFinite(Number(st.obsDist))) tuneState.obsDist = Math.max(0.5, Math.min(1.9, Number(st.obsDist)));
      }
      if (saved.syncPrefs && typeof saved.syncPrefs === 'object') {
        const sp = saved.syncPrefs;
        const spV2 = Number(sp.syncPrefsVersion || 0) >= 2;
        if (typeof sp.summarizer === 'string' && VALID_SYNC_ENGINES.has(sp.summarizer)) syncPrefs.summarizer = sp.summarizer;
        if (spV2 && typeof sp.agyModel === 'string' && VALID_AGY_MODELS.has(sp.agyModel)) syncPrefs.agyModel = sp.agyModel;
        if (typeof sp.scanStores === 'boolean') syncPrefs.scanStores = sp.scanStores;
        if (Number.isFinite(Number(sp.maxSummarize))) {
          // Snap to a value the "Up to N chats" menu offers, so the menu never shows a blank choice.
          const want = Number(sp.maxSummarize);
          syncPrefs.maxSummarize = MAX_SUMMARIZE_CHOICES.reduce((best, c) => (Math.abs(c - want) < Math.abs(best - want) ? c : best), MAX_SUMMARIZE_CHOICES[0]);
        }
      }
    }
    syncSyncPrefsUI();
    syncTuneUI();
    syncLabelsBtn();
    syncEntitiesBtn();
    syncTasksBtn();
    syncTagsBtn();

    const allWings = (RAW.wings || []).map(w => w.wing);
    if (hash.project !== undefined && hash.project !== null) {
      if (hash.project === 'all') {
        filterState.wings = new Set(allWings);
      } else {
        const picked = hash.project.split(',').map(s => s.trim()).filter(w => allWings.includes(w));
        if (picked.length) filterState.wings = new Set(picked);
      }
    } else if (!fromHashChange && saved && saved.selectedWings) {
      if (saved.selectedWings === '__all__') {
        filterState.wings = new Set(allWings);
      } else if (Array.isArray(saved.selectedWings)) {
        const picked = saved.selectedWings.filter(w => allWings.includes(w));
        if (picked.length) filterState.wings = new Set(picked);
      }
    }

    if (hash.open !== null && hash.open !== undefined) {
      setOpenItemsOnly(hash.open, { skipFit: true, skipSave: true });
    } else if (!fromHashChange && saved && typeof saved.openItemsOnly === 'boolean') {
      setOpenItemsOnly(saved.openItemsOnly, { skipFit: true, skipSave: true });
    }

    // Precedence: URL hash > explicit non-default CLI BOOT > localStorage > defaults
    const savedSkinNorm = saved && saved.skin === 'obsidian_classic' ? 'obsidian' : (saved && saved.skin);
    if (hash.skin) {
      skin = hash.skin;
    } else if (explicitBootSkin) {
      skin = BOOT.defaultSkin;
    } else if (!fromHashChange && savedSkinNorm && VALID_SKINS_SET.has(savedSkinNorm)) {
      skin = savedSkinNorm;
    } else {
      skin = BOOT.defaultSkin || 'nebula';
    }

    if (hash.layout) {
      layout = hash.layout;
    } else if (explicitBootLayout) {
      layout = BOOT.defaultLayout;
    } else if (!fromHashChange && saved && VALID_LAYOUTS_SET.has(saved.layout)) {
      if (!savedV6 && !isObsidianSkin(skin) && skin !== 'dendrites' && (saved.layout === 'dandelion' || saved.layout === 'dendrites')) {
        layout = BOOT.defaultLayout || 'force3d';
      } else {
        layout = saved.layout;
      }
    } else {
      layout = BOOT.defaultLayout || 'force3d';
    }

    if (hash.hasHash && (hash.from !== null || hash.to !== null || fromHashChange)) {
      let fVal = hash.from || null;
      let tVal = hash.to || null;
      if (fVal && tVal && fVal > tVal) tVal = fVal;
      timelineStart = fVal;
      timelineCutoff = tVal;
      activeDatePreset = null;
      syncDateControlsUI();
    }

    if (hash.node && BY_ID.has(hash.node)) {
      const target = BY_ID.get(hash.node);
      if (!hash.project && target.wing && !filterState.wings.has(target.wing)) {
        filterState.wings.add(target.wing);
      }
      if (hash.open === null && openItemsOnly && !isNodeVisible(target)) {
        setOpenItemsOnly(false, { skipFit: true, skipSave: true });
      }
      if (!hash.from && !hash.to && (timelineStart || timelineCutoff) && target.kind !== 'wing' && !isNodeInDateRange(target)) {
        timelineStart = null;
        timelineCutoff = null;
        activeDatePreset = null;
        syncDateControlsUI();
      }
    }

    buildFilterUI();
    buildProjectPills();
    applySkin(skin, { skipSave: true });
    applyLayout(layout, { skipSave: true });
    NODES.forEach(n => {
      const off = getNodeOffset(n.id);
      n.x = n.tx + off.dx;
      n.y = n.ty + off.dy;
      n.z = n.tz + off.dz;
    });

    if (hash.node && BY_ID.has(hash.node)) {
      const target = BY_ID.get(hash.node);
      openInspector(target);
      focusNode(target);
      if (layout === 'radial') {
        egoCenterId = target.id;
        computeLayoutTargets(true);
      }
      firePulse(target);
    } else if (fromHashChange) {
      selected = null;
      inspectorEl.classList.add('closed');
      if (inspCopyBriefBtn) inspCopyBriefBtn.disabled = true;
    } else {
      panX = targetPanX;
      panY = targetPanY;
      zoom = targetZoom;
    }
  }

  function resolveDragGroup(anchor) {
    // Dragging a Wing moves the entire project cluster; dragging a Session moves it + its child summary decisions!
    let members = [anchor];
    let wingName = null;
    if (anchor.kind === 'wing') {
      wingName = anchor.wing;
      members = NODES.filter(n => n.wing === anchor.wing);
    } else if (anchor.kind === 'session') {
      const decIds = new Set(EDGES.filter(e => e.layer === 'decisions' && e.source === anchor.id).map(e => e.target));
      members = [anchor, ...NODES.filter(n => decIds.has(n.id))];
    }
    return { anchorNode: anchor, members, memberSet: new Set(members.map(m => m.id)), wingName };
  }

  function screenDeltaToWorld(dx, dy, anchorNode) {
    if (!is3DMode()) {
      return { ddx: dx / Math.max(0.25, zoom), ddy: dy / Math.max(0.25, zoom), ddz: 0 };
    }
    // Inverse camera rotation (Rx^-1 * Ry^-1) scaled by anchor perspective factor so 3D dragging tracks cursor 1:1!
    const s = Math.max(0.25, anchorNode.scale || zoom);
    const vx = dx / s, vy = dy / s;
    const cy = Math.cos(rotY), sy = Math.sin(rotY);
    const cx = Math.cos(rotX), sx = Math.sin(rotX);
    // Reverse X rotation (vy, 0) -> (y1, z1)
    const y1 = vy * cx;
    const z1 = -vy * sx;
    // Reverse Y rotation (vx, z1) -> (x0, z0)
    const ddx = vx * cy + z1 * sy;
    const ddz = -vx * sy + z1 * cy;
    return { ddx, ddy: y1, ddz };
  }

  // ---------------------------------------------------------------------------
  // RENDER LOOP & FPS COUNTER
  // ---------------------------------------------------------------------------
  let fpsFrames = 0, fpsLast = performance.now();

  function render(now) {
    if (!motionPaused) {
      const spd = tuneState.speed;
      t += 0.016 * spd;
      if (!dragging && is3DMode() && spd > 0.001) targetRotY += 0.0022 * spd;
      if (timelinePlaying && datesList.length > 0) {
        timelineTimer += 0.016 * Math.max(0.25, spd);
        if (timelineTimer >= 0.45) {
          timelineTimer = 0;
          const maxIdx = Math.max(0, datesList.length - 1);
          const startIdx = timelineStart ? findStartSliderIndex(timelineStart) : 0;
          let nextIdx;
          if (!timelineCutoff) {
            nextIdx = startIdx;
          } else {
            const curIdx = findEndSliderIndex(timelineCutoff);
            nextIdx = curIdx + 1;
          }
          if (nextIdx >= maxIdx) {
            setDateRange(timelineStart, null, { skipSave: true, keepPreset: false, fromPlayback: true });
          } else {
            setDateRange(timelineStart, datesList[Math.max(startIdx, nextIdx)], { skipSave: true, keepPreset: false, fromPlayback: true });
          }
        }
      }
      if (layout === 'dandelion' && obsidianSim.active) {
        if (obsidianSim.timelapseActive) {
          const prevCut = obsidianSim.visibleAtTime ? obsidianSim.visibleAtTime.size : 0;
          obsidianSim.timelapseProgress = Math.min(1.0, obsidianSim.timelapseProgress + (0.016 * Math.max(0.25, spd)) / 5.6);
          const nextCut = Math.max(1, Math.ceil(obsidianSim.timelapseProgress * obsidianSim.timelapseOrder.length));
          if (nextCut !== prevCut) {
            obsidianSim.visibleAtTime = new Set(obsidianSim.timelapseOrder.slice(0, nextCut));
            rebuildObsidianSim(true, 2);
            obsidianSim.alpha = Math.max(obsidianSim.alpha, 0.45);
          }
          if (obsidianSim.timelapseProgress >= 1.0) {
            stopObsidianTimelapse();
          }
        }
        if (obsidianSim.alpha > 0.002 || obsidianSim.alphaTarget > 0 || obsidianSim.dragIdx >= 0) {
          stepObsidianSim(1);
        }
      }
    }

    rotY += (targetRotY - rotY) * 0.12;
    rotX += (targetRotX - rotX) * 0.12;
    panX += (targetPanX - panX) * 0.14;
    panY += (targetPanY - panY) * 0.14;
    zoom += (targetZoom - zoom) * 0.14;

    updateNodePositions();

    const visNodes = NODES.filter(isNodeVisible);
    const visSet = new Set(visNodes.map(n => n.id));
    const visEdges = EDGES.filter(e => isEdgeVisible(e, visSet));

    let activeSet = null;
    const activeObsGroup = isObsidianMode() ? (obsHoverGroup || obsPinnedGroup) : null;
    if (hopMode > 0 && (selected || hovered)) {
      activeSet = hopNeighborhood((selected || hovered).id, hopMode, visSet);
    } else if (hovered) {
      activeSet = hopNeighborhood(hovered.id, 1, visSet);
    } else if (activeObsGroup) {
      activeSet = new Set(visNodes.filter(n => obsidianNodeGroupKey(n) === activeObsGroup).map(n => n.id));
    }
    renderObsidianLegend(visNodes);

    ctx.save();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    drawBackground();
    drawEdges(visEdges, activeSet);
    drawNodes(visNodes, activeSet);
    drawPulses();
    ctx.restore();

    statNodes.textContent = visNodes.length;
    statEdges.textContent = (layout === 'dandelion' && obsidianSim.active && obsidianSim.renderEdges.length > 0)
      ? obsidianSim.renderEdges.length
      : visEdges.length;
    fpsFrames++;
    if (now - fpsLast >= 600) {
      statFps.textContent = `${Math.round((fpsFrames * 1000) / (now - fpsLast))} FPS`;
      fpsFrames = 0; fpsLast = now;
    }

    requestAnimationFrame(render);
  }

  // ---------------------------------------------------------------------------
  // EVENTS & CONTROLS
  // ---------------------------------------------------------------------------
  function resize() {
    W = window.innerWidth; H = window.innerHeight;
    dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = Math.floor(W * dpr);
    canvas.height = Math.floor(H * dpr);
    canvas.style.width = W + 'px';
    canvas.style.height = H + 'px';
    if (layout === 'timeline' || layout === 'tree') computeLayoutTargets(false);
  }

  function hitTest(px, py) {
    const isObs = isObsidianMode();
    let best = null, bestD = isObs ? 13 : 20;
    for (let i = NODES.length - 1; i >= 0; i--) {
      const n = NODES[i];
      if (!isNodeVisible(n)) continue;
      const d = Math.hypot(px - n.px, py - n.py);
      const thr = isObs ? Math.max(9, nodeRadius(n) + 5) : Math.max(14, nodeRadius(n) + 8);
      if (d < thr && d < bestD) { bestD = d; best = n; }
    }
    return best;
  }

  function clearCanvasHover() {
    hovered = null;
    hoveredEdge = null;
    hoverTip.style.display = 'none';
    canvas.classList.remove('pointer', 'move-ready');
  }

  function distToSegmentSq(px, py, x1, y1, x2, y2) {
    const dx = x2 - x1, dy = y2 - y1;
    const l2 = dx * dx + dy * dy;
    if (l2 === 0) return (px - x1) * (px - x1) + (py - y1) * (py - y1);
    let u = ((px - x1) * dx + (py - y1) * dy) / l2;
    u = Math.max(0, Math.min(1, u));
    const qx = x1 + u * dx, qy = y1 + u * dy;
    return (px - qx) * (px - qx) + (py - qy) * (py - qy);
  }

  function hitTestSimilarityEdge(px, py) {
    if (!filterState.layers.has('similarity')) return null;
    let best = null;
    let bestD2 = 11 * 11;
    for (let i = 0; i < EDGES.length; i++) {
      const e = EDGES[i];
      if (e.layer !== 'similarity') continue;
      const a = BY_ID.get(e.source), b = BY_ID.get(e.target);
      if (!a || !b || !isNodeVisible(a) || !isNodeVisible(b)) continue;
      const cx = e._cx !== undefined ? e._cx : (a.px + b.px) * 0.5;
      const cy = e._cy !== undefined ? e._cy : (a.py + b.py) * 0.5;
      let prevX = a.px, prevY = a.py;
      for (let s = 1; s <= 4; s++) {
        const p = s / 4;
        const inv = 1 - p;
        const qx = inv * inv * a.px + 2 * inv * p * cx + p * p * b.px;
        const qy = inv * inv * a.py + 2 * inv * p * cy + p * p * b.py;
        const d2 = distToSegmentSq(px, py, prevX, prevY, qx, qy);
        if (d2 < bestD2) {
          bestD2 = d2;
          best = e;
        }
        prevX = qx; prevY = qy;
      }
    }
    return best;
  }

  canvas.addEventListener('pointerleave', clearCanvasHover);
  ['.top-hud', '.bottom-hud', '#filters-panel', '#recent-panel', '#tune-panel', '#inspector'].forEach(sel => {
    const el = document.querySelector(sel);
    if (el) el.addEventListener('pointerenter', clearCanvasHover);
  });

  let obsDragNode = null;
  canvas.addEventListener('pointerdown', ev => {
    if (ev.button === 1) ev.preventDefault();
    dragging = true; moved = false;
    lastX = ev.clientX; lastY = ev.clientY;
    draggedGroup = null;
    obsDragNode = null;
    const h = hitTest(ev.clientX, ev.clientY);
    if (h && layout === 'dandelion' && obsidianSim.active && !spacePressed && ev.button === 0) {
      const idx = obsidianSim.indexById.get(h.id);
      if (idx !== undefined) {
        obsDragNode = h;
        obsidianSim.dragIdx = idx;
        obsidianSim.fx[idx] = obsidianSim.px[idx];
        obsidianSim.fy[idx] = obsidianSim.py[idx];
        obsidianSim.alphaTarget = 0.28;
        obsidianSim.alpha = Math.max(obsidianSim.alpha, 0.36);
        panDragging = false;
        canvas.classList.add('move-dragging');
      }
    } else if (h && (moveMode || ev.altKey)) {
      draggedGroup = resolveDragGroup(h);
      panDragging = false;
      canvas.classList.add('move-dragging');
    } else {
      panDragging = !is3DMode()
        || spacePressed
        || ev.shiftKey
        || ev.button === 1
        || (panMode ? ev.button !== 2 : ev.button === 2);
      canvas.classList.add('dragging');
    }
    try { canvas.setPointerCapture(ev.pointerId); } catch (_) {}
  });

  canvas.addEventListener('pointermove', ev => {
    const px = ev.clientX, py = ev.clientY;
    if (dragging) {
      const dx = px - lastX, dy = py - lastY;
      if (Math.hypot(dx, dy) > 2.5) moved = true;
      if (obsDragNode && obsidianSim.dragIdx >= 0) {
        const idx = obsidianSim.dragIdx;
        const wdx = dx / Math.max(0.15, zoom);
        const wdy = dy / Math.max(0.15, zoom);
        obsidianSim.fx[idx] += wdx;
        obsidianSim.fy[idx] += wdy;
        obsidianSim.px[idx] = obsidianSim.fx[idx];
        obsidianSim.py[idx] = obsidianSim.fy[idx];
        obsidianSim.alpha = Math.max(obsidianSim.alpha, 0.32);
        syncObsidianNodeCoords();
      } else if (draggedGroup) {
        const wd = screenDeltaToWorld(dx, dy, draggedGroup.anchorNode);
        draggedGroup.members.forEach(m => addNodeOffset(m.id, wd.ddx, wd.ddy, wd.ddz));
      } else if (panDragging) {
        targetPanX += dx;
        targetPanY += dy;
      } else {
        targetRotY += dx * 0.0065;
        targetRotX = Math.max(-1.25, Math.min(1.25, targetRotX + dy * 0.0065));
      }
      lastX = px; lastY = py;
      hoverTip.style.display = 'none';
      return;
    }
    const h = hitTest(px, py);
    hovered = h;
    hoveredEdge = h ? null : hitTestSimilarityEdge(px, py);
    canvas.classList.toggle('pointer', Boolean(h || hoveredEdge) && !moveMode);
    canvas.classList.toggle('move-ready', Boolean(h) && moveMode);
    syncStageCursorClass();
    if (h) {
      const dragCue = moveMode ? (h.kind === 'wing' ? ' · Drag to move entire project' : ' · Drag to move') : '';
      const openBadge = (h.kind === 'session' && hasOpenItems(h)) ? ` · ${h.open_items.length} open` : '';
      hoverTip.innerHTML = `<div class="ht-title" dir="auto">${escHtml(h.title || h.label)}</div>
        <div class="ht-meta">${escHtml(h.kind)} · ${escHtml(h.wing || '')}${h.source ? ' · ' + escHtml(h.source) : ''}${h.date ? ' · ' + escHtml(h.date) : ''}${openBadge}${dragCue}</div>`;
      hoverTip.style.left = Math.min(W - 320, px + 14) + 'px';
      hoverTip.style.top = Math.min(H - 90, py + 14) + 'px';
      hoverTip.style.display = 'block';
    } else if (hoveredEdge) {
      const a = BY_ID.get(hoveredEdge.source), b = BY_ID.get(hoveredEdge.target);
      hoverTip.innerHTML = `<div class="ht-title" dir="auto">${escHtml(hoveredEdge.label || 'Semantic Similarity')}</div>
        <div class="ht-meta">${escHtml(a ? a.label : '')} ↔ ${escHtml(b ? b.label : '')}</div>`;
      hoverTip.style.left = Math.min(W - 320, px + 14) + 'px';
      hoverTip.style.top = Math.min(H - 90, py + 14) + 'px';
      hoverTip.style.display = 'block';
    } else {
      hoverTip.style.display = 'none';
    }
  });

  canvas.addEventListener('pointerup', ev => {
    if (obsDragNode && obsidianSim.dragIdx >= 0) {
      const idx = obsidianSim.dragIdx;
      if (!moveMode && !ev.altKey) {
        obsidianSim.fx[idx] = NaN;
        obsidianSim.fy[idx] = NaN;
      }
      obsidianSim.dragIdx = -1;
      obsidianSim.alphaTarget = 0;
    }
    if (!moved) {
      const h = hitTest(ev.clientX, ev.clientY);
      if (h) {
        openInspector(h);
        firePulse(h);
        if (layout === 'radial') { egoCenterId = h.id; computeLayoutTargets(false); }
      }
    } else if (draggedGroup) {
      scheduleSaveState();
    }
    dragging = false; panDragging = false; draggedGroup = null; obsDragNode = null;
    canvas.classList.remove('dragging', 'move-dragging');
    try { canvas.releasePointerCapture(ev.pointerId); } catch (_) {}
  });

  canvas.addEventListener('dblclick', ev => {
    const h = hitTest(ev.clientX, ev.clientY);
    if (h && h.kind === 'wing') {
      pushDiveSnapshot();
      if (filterState.wings.size > 1 || !filterState.wings.has(h.wing)) {
        filterState.wings = new Set([h.wing]);
        buildProjectPills();
        buildFilterUI();
        computeLayoutTargets(false);
      }
      fitClusterCamera(h.wing);
      firePulse(h);
      scheduleSaveState();
    } else if (h && h.kind === 'session') {
      pushDiveSnapshot();
      const childDecs = NODES.filter(n => n._parentSessionId === h.id && isNodeVisible(n));
      const group = [h, ...childDecs];
      if (is3DMode()) {
        focusNode(h);
        targetZoom = Math.max(targetZoom, 1.55);
      } else {
        let sx = 0, sy = 0;
        group.forEach(m => {
          const off = getNodeOffset(m.id);
          sx += m.tx + off.dx;
          sy += m.ty + off.dy;
        });
        const cx = sx / group.length, cy = sy / group.length;
        const nextZ = Math.max(targetZoom, 1.55);
        targetZoom = nextZ;
        targetPanX = -cx * nextZ;
        targetPanY = -cy * nextZ;
      }
      openInspector(h);
      firePulse(h);
      scheduleSaveState();
    } else if (!h) {
      popDiveHistory();
    }
  });

  canvas.addEventListener('contextmenu', ev => ev.preventDefault());
  canvas.addEventListener('wheel', ev => {
    ev.preventDefault();
    const factor = ev.deltaY < 0 ? 1.11 : 0.90;
    const prevZ = targetZoom;
    const nextZ = Math.max(0.16, Math.min(3.8, prevZ * factor));
    const cyMid = (hudTopPx + (H - hudBottomPx)) * 0.5;
    const wx = (ev.clientX - W * 0.5 - targetPanX) / prevZ;
    const wy = (ev.clientY - cyMid - targetPanY) / prevZ;
    targetPanX = ev.clientX - W * 0.5 - wx * nextZ;
    targetPanY = ev.clientY - cyMid - wy * nextZ;
    targetZoom = nextZ;
  }, { passive: false });

  function selectUserSkin(nextSkin) {
    const prevSkin = skin;
    applySkin(nextSkin, { fromSkinPill: true });
    if (isObsidianSkin(skin)) {
      if (layout !== 'dandelion') {
        if (!autoSwitchedLayout) prevLayoutBeforeAuto = layout;
        autoSwitchedLayout = 'dandelion';
        applyLayout('dandelion');
      } else {
        computeLayoutTargets(false);
        fitVisibleCamera();
      }
    } else if (skin === 'dendrites') {
      if (layout !== 'dendrites') {
        if (!autoSwitchedLayout) prevLayoutBeforeAuto = layout;
        autoSwitchedLayout = 'dendrites';
        applyLayout('dendrites');
      } else {
        computeLayoutTargets(false);
        fitVisibleCamera();
      }
    } else if (autoSwitchedLayout && layout === autoSwitchedLayout) {
      const restoreL = (prevLayoutBeforeAuto && prevLayoutBeforeAuto !== 'dandelion' && prevLayoutBeforeAuto !== 'dendrites')
        ? prevLayoutBeforeAuto
        : 'force3d';
      autoSwitchedLayout = null;
      applyLayout(restoreL);
    } else if (isObsidianSkin(prevSkin) || prevSkin === 'brain' || skin === 'brain') {
      computeLayoutTargets(false);
      fitVisibleCamera();
    }
  }

  function selectUserLayout(nextLayout) {
    autoSwitchedLayout = null;
    applyLayout(nextLayout);
  }

  // HUD wiring
  document.querySelectorAll('#skin-pills .pill').forEach(b => b.addEventListener('click', () => selectUserSkin(b.dataset.skin)));
  document.querySelectorAll('#layout-pills .pill').forEach(b => b.addEventListener('click', () => selectUserLayout(b.dataset.layout)));
  if (btnSkinMenu) btnSkinMenu.addEventListener('click', ev => { ev.stopPropagation(); toggleTopMenu(popSkin); });
  if (btnLayoutMenu) btnLayoutMenu.addEventListener('click', ev => { ev.stopPropagation(); toggleTopMenu(popLayout); });
  if (btnProjMenu) btnProjMenu.addEventListener('click', ev => { ev.stopPropagation(); toggleTopMenu(popProj); });
  if (btnViewMenu) btnViewMenu.addEventListener('click', ev => { ev.stopPropagation(); toggleTopMenu(popView); });
  if (btnTimelineToggle) {
    btnTimelineToggle.addEventListener('click', () => {
      const isOpen = Boolean(bottomHudEl && bottomHudEl.classList.contains('time-expanded'));
      timelineExpanded = !isOpen;
      timelineUserCollapsed = isOpen;
      syncTopMenus();
    });
  }
  document.addEventListener('pointerdown', ev => {
    const tEl = ev.target;
    if (tEl && tEl.closest && tEl.closest('.hud-menu-wrap')) return;
    closeAllTopMenus();
  });

  searchInput.addEventListener('input', handleSearchInputChange);
  searchInput.addEventListener('search', handleSearchInputChange);
  searchInput.addEventListener('focus', () => {
    if (searchInput.value.trim().length >= 1) handleSearchInputChange();
  });
  searchModeEl.addEventListener('change', () => {
    if (searchInput.value.trim().length >= 1) handleSearchInputChange();
  });
  searchInput.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowDown') {
      if (!searchInput.value.trim()) return;
      ev.preventDefault();
      if (!isSearchDropdownOpen()) handleSearchInputChange();
      if (dropdownItems.length) {
        const next = dropdownActiveIdx < 0 ? 0 : (dropdownActiveIdx + 1) % dropdownItems.length;
        highlightDropdownRow(next, true);
      }
    } else if (ev.key === 'ArrowUp') {
      if (!searchInput.value.trim() || !dropdownItems.length) return;
      ev.preventDefault();
      const prev = dropdownActiveIdx <= 0 ? dropdownItems.length - 1 : dropdownActiveIdx - 1;
      highlightDropdownRow(prev, true);
    } else if (ev.key === 'Enter') {
      ev.preventDefault();
      if (isSearchDropdownOpen() && dropdownActiveIdx >= 0 && dropdownItems[dropdownActiveIdx]) {
        selectSearchResult(dropdownItems[dropdownActiveIdx].node);
      } else {
        executeSearchPulse();
      }
    } else if (ev.key === 'Escape') {
      if (isSearchDropdownOpen()) {
        ev.preventDefault();
        ev.stopPropagation();
        closeSearchDropdown();
        searchInput.blur();
      }
    }
  });
  document.addEventListener('pointerdown', ev => {
    if (searchWrap && !searchWrap.contains(ev.target) && (!searchDropdown || !searchDropdown.contains(ev.target))) {
      closeSearchDropdown();
    }
    if (tuneOpen && tunePanel && !tunePanel.contains(ev.target) && (!btnTune || !btnTune.contains(ev.target)) && (!btnObsGearHud || !btnObsGearHud.contains(ev.target))) {
      toggleTune(false);
    }
  });

  // ---------------------------------------------------------------------------
  // CHRONOLOGICAL RECENT SESSIONS FEED & 1-CLICK JUMP TO LATEST
  // ---------------------------------------------------------------------------
  function sessionTimestampMs(n) {
    const raw = n.last_activity_at || n.started_at || n.date || '';
    if (!raw) return -1;
    const ms = Date.parse(raw);
    return Number.isFinite(ms) ? ms : -1;
  }

  function formatShortDateTime(n) {
    const raw = n.last_activity_at || n.started_at || n.date || '';
    if (!raw) return 'No date';
    const clean = String(raw).replace('T', ' ').replace(/\.\d+/, '').replace('Z', '');
    return clean.length >= 16 ? clean.slice(0, 16) : clean.slice(0, 10);
  }

  function getSortedVisibleSessions(newestFirst) {
    const list = NODES.filter(n => n.kind === 'session' && isNodeVisible(n));
    list.sort((a, b) => {
      const ta = sessionTimestampMs(a);
      const tb = sessionTimestampMs(b);
      if (ta < 0 && tb < 0) return (a.title || a.id).localeCompare(b.title || b.id);
      if (ta < 0) return 1;
      if (tb < 0) return -1;
      return newestFirst ? (tb - ta) : (ta - tb);
    });
    return list;
  }

  function renderRecentPanel() {
    if (!recentListEl) return;
    const sessions = getSortedVisibleSessions(recentNewestFirst);
    const openTaskTotal = sessions.reduce((acc, s) => acc + (hasOpenItems(s) ? s.open_items.length : 0), 0);
    if (recentPanelTitleEl) {
      recentPanelTitleEl.textContent = openItemsOnly ? '📋 Open Tasks Backlog' : '🕒 Latest Sessions';
    }
    if (recentCountEl) {
      recentCountEl.textContent = openItemsOnly
        ? `${openTaskTotal} task${openTaskTotal === 1 ? '' : 's'} · ${sessions.length}s`
        : `${sessions.length} session${sessions.length === 1 ? '' : 's'}`;
    }

    const allWings = (RAW.wings || []).map(w => w.wing);
    const isAllProj = allWings.length === 0 || allWings.every(w => filterState.wings.has(w));
    const scopeProj = isAllProj ? `All ${allWings.length} projects` : Array.from(filterState.wings).join(', ');
    const dateTag = (timelineStart || timelineCutoff) ? ` · ${formatDateRangeLabel()}` : '';
    if (recentScopeNoteEl) {
      recentScopeNoteEl.textContent = openItemsOnly
        ? `Unfinished tasks across ${scopeProj}${dateTag} — click any card to inspect or copy brief`
        : `Scope: ${scopeProj}${dateTag}`;
    }

    if (!sessions.length) {
      recentListEl.innerHTML = '<div class="sd-empty">No visible sessions match the current filters.</div>';
      return;
    }

    const newestOverall = getSortedVisibleSessions(true)[0] || null;
    const newestMs = newestOverall ? sessionTimestampMs(newestOverall) : -1;
    const latestDay = newestOverall ? String(newestOverall.last_activity_at || newestOverall.started_at || newestOverall.date || '').slice(0, 10) : '';
    const dayMs = 86400000;

    const groups = new Map();
    sessions.forEach(s => {
      const ms = sessionTimestampMs(s);
      const sDay = String(s.last_activity_at || s.started_at || s.date || '').slice(0, 10);
      let bucket;
      if (ms < 0) {
        bucket = 'No Timestamp (Needs Export)';
      } else if (recentNewestFirst) {
        if (sDay && sDay === latestDay) bucket = `Latest Day (${latestDay})`;
        else if (newestMs > 0 && (newestMs - ms) <= 7 * dayMs) bucket = 'Last 7 Days';
        else if (newestMs > 0 && (newestMs - ms) <= 30 * dayMs) bucket = 'Last 30 Days';
        else bucket = sDay ? `Older (${sDay.slice(0, 7)})` : 'Older';
      } else {
        bucket = sDay ? sDay.slice(0, 7) : 'Dated';
      }
      if (!groups.has(bucket)) groups.set(bucket, []);
      groups.get(bucket).push(s);
    });

    const html = [];
    if (!openItemsOnly) {
      const visHandoffs = NODES.filter(n => n.kind === 'handoff' && isNodeVisible(n))
        .sort((a, b) => sessionTimestampMs(b) - sessionTimestampMs(a));
      if (visHandoffs.length > 0) {
        html.push(`<div class="rec-group-hdr"><span>📌 Project Handoffs</span><span>${visHandoffs.length}</span></div>`);
        visHandoffs.forEach(h => {
          const isSel = selected && selected.id === h.id;
          const cleanSum = h.summary ? String(h.summary).replace(/\s+/g, ' ').trim() : '';
          const snip = cleanSum.length > 96 ? cleanSum.slice(0, 95) + '…' : cleanSum;
          html.push(`<div class="rec-card ${isSel ? 'active' : ''}" data-rec-id="${escHtml(h.id)}" style="border-color:rgba(125,207,255,0.34)">
            <div class="rec-card-top">
              <div class="rec-title-wrap">
                <span class="sd-dot" style="background:#7dcfff;box-shadow:0 0 8px #7dcfff;"></span>
                <span class="rec-title" dir="auto">${escHtml(h.title || h.label || h.id)}</span>
              </div>
              <span class="rec-latest-pill" style="color:#7dcfff;border-color:rgba(125,207,255,0.45);background:rgba(125,207,255,0.14)">HANDOFF</span>
            </div>
            <div class="rec-meta">
              <div class="rec-meta-left">
                <span style="color:var(--accent-text);">${escHtml(formatShortDateTime(h))}</span>
                <span class="sd-wing-pill">${escHtml(h.wing || '')}</span>
                <span>MemPalace</span>
              </div>
              <button class="btn btn-sm" data-rec-brief="${escHtml(h.id)}" title="Copy handoff brief" style="padding:1px 6px;font-size:10px;">📋 Brief</button>
            </div>
            ${snip ? `<div class="rec-snippet" dir="auto">${escHtml(snip)}</div>` : ''}
          </div>`);
        });
      }
    }
    groups.forEach((items, groupTitle) => {
      html.push(`<div class="rec-group-hdr"><span>${escHtml(groupTitle)}</span><span>${items.length}</span></div>`);
      items.forEach(s => {
        const isLatest = newestOverall && s.id === newestOverall.id;
        const isSel = selected && selected.id === s.id;
        const dotCol = s.hue || nodeColor(s);
        const openCnt = hasOpenItems(s) ? s.open_items.length : 0;
        const cleanSum = s.summary ? String(s.summary).replace(/\s+/g, ' ').trim() : '';
        const snip = cleanSum.length > 92 ? cleanSum.slice(0, 91) + '…' : cleanSum;
        const taskListHtml = (openItemsOnly && openCnt > 0)
          ? `<div class="rec-open-tasks">${s.open_items.map(item => `<div class="rec-open-task-item" dir="auto">• ${escHtml(String(item))}</div>`).join('')}</div>`
          : (snip ? `<div class="rec-snippet" dir="auto">${escHtml(snip)}</div>` : '');
        html.push(`<div class="rec-card ${isSel ? 'active' : ''}" data-rec-id="${escHtml(s.id)}">
          <div class="rec-card-top">
            <div class="rec-title-wrap">
              <span class="sd-dot" style="background:${dotCol};box-shadow:0 0 8px ${dotCol};"></span>
              <span class="rec-title" dir="auto">${escHtml(s.title || s.label || s.id)}</span>
            </div>
            ${isLatest ? '<span class="rec-latest-pill">LATEST</span>' : ''}
          </div>
          <div class="rec-meta">
            <div class="rec-meta-left">
              <span style="color:var(--accent-text);">${escHtml(formatShortDateTime(s))}</span>
              <span class="sd-wing-pill">${escHtml(s.wing || '')}</span>
              ${s.source ? `<span>${escHtml(s.source)}</span>` : ''}
              <span>${s.turn_count || 0}t</span>
              ${openCnt > 0 ? `<span class="open-cnt-badge">${openCnt} task${openCnt === 1 ? '' : 's'}</span>` : ''}
            </div>
            <button class="btn btn-sm" data-rec-brief="${escHtml(s.id)}" title="Copy continuation brief" style="padding:1px 6px;font-size:10px;">📋 Brief</button>
          </div>
          ${taskListHtml}
        </div>`);
      });
    });

    recentListEl.innerHTML = html.join('');

    recentListEl.querySelectorAll('.rec-card').forEach(card => {
      const target = BY_ID.get(card.dataset.recId);
      if (!target) return;
      card.addEventListener('pointerenter', () => {
        hovered = target;
        activated.set(target.id, 0.95);
      });
      card.addEventListener('pointerleave', () => {
        if (hovered === target) hovered = null;
      });
      card.addEventListener('click', ev => {
        if (ev.target && ev.target.closest('[data-rec-brief]')) return;
        openInspector(target);
        focusNode(target);
        firePulse(target, Math.max(W, H) * 0.48);
        if (layout === 'radial') { egoCenterId = target.id; computeLayoutTargets(false); }
        renderRecentPanel();
      });
    });

    recentListEl.querySelectorAll('[data-rec-brief]').forEach(btn => {
      btn.addEventListener('click', async ev => {
        ev.stopPropagation();
        const target = BY_ID.get(btn.dataset.recBrief);
        if (!target) return;
        await copyTextSafely(buildNodeBrief(target));
        btn.textContent = 'Copied ✓';
        setTimeout(() => { btn.textContent = '📋 Brief'; }, 1400);
      });
    });
  }

  function toggleRecent(forceState) {
    recentOpen = typeof forceState === 'boolean' ? forceState : !recentOpen;
    if (recentPanel) recentPanel.classList.toggle('collapsed', !recentOpen);
    if (btnRecent) btnRecent.classList.toggle('active', recentOpen);
    if (recentOpen) {
      filtersPanel.classList.add('collapsed');
      btnFilters.classList.remove('active');
      renderRecentPanel();
    }
  }

  function jumpToLatestSession() {
    const newest = getSortedVisibleSessions(true)[0];
    if (!newest) return null;
    openInspector(newest);
    focusNode(newest);
    firePulse(newest, Math.max(W, H) * 0.52);
    if (layout === 'radial') { egoCenterId = newest.id; computeLayoutTargets(false); }
    if (recentOpen) renderRecentPanel();
    return newest;
  }

  btnFilters.addEventListener('click', () => {
    closeAllTopMenus();
    const collapsed = filtersPanel.classList.toggle('collapsed');
    const isOpen = !collapsed;
    btnFilters.classList.toggle('active', isOpen);
    if (isOpen && recentOpen) toggleRecent(false);
    syncObsCornerBar();
  });

  if (btnRecent) btnRecent.addEventListener('click', () => { recentOpenedByBacklog = false; toggleRecent(); });
  if (btnRecentClose) btnRecentClose.addEventListener('click', () => { recentOpenedByBacklog = false; toggleRecent(false); });
  if (btnJumpLatest) btnJumpLatest.addEventListener('click', () => jumpToLatestSession());
  if (btnRecentSort) {
    btnRecentSort.addEventListener('click', () => {
      recentNewestFirst = !recentNewestFirst;
      btnRecentSort.textContent = recentNewestFirst ? 'Newest ↓' : 'Oldest ↑';
      renderRecentPanel();
    });
  }

  if (btnOpenItems) {
    btnOpenItems.addEventListener('click', () => setOpenItemsOnly(!openItemsOnly));
  }
  if (btnDockToggle) {
    btnDockToggle.addEventListener('click', () => toggleDock());
  }
  if (btnExportPng) {
    btnExportPng.addEventListener('click', () => {
      try {
        const dataUrl = canvas.toDataURL('image/png');
        const a = document.createElement('a');
        a.download = `memory-graph-${skin}-${layout}.png`;
        a.href = dataUrl;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        btnExportPng.textContent = '📷 Saved';
        clearTimeout(btnExportPng._tm);
        btnExportPng._tm = setTimeout(() => { btnExportPng.textContent = '📷 Save PNG'; }, 1200);
      } catch (_) {}
    });
  }
  if (inspCopyBriefBtn) {
    inspCopyBriefBtn.disabled = true;
    inspCopyBriefBtn.addEventListener('click', () => copyBrief(selected));
  }

  // ---------------------------------------------------------------------------
  // TUCKED-AWAY VISUAL & ARRANGEMENT STUDIO CONTROLS (TUNE + REARRANGE)
  // ---------------------------------------------------------------------------
  function isTuneNonDefault() {
    return (
      Math.abs(tuneState.speed - DEFAULT_TUNE.speed) > 0.01 ||
      Math.abs(tuneState.spread - DEFAULT_TUNE.spread) > 0.01 ||
      Math.abs(tuneState.size - DEFAULT_TUNE.size) > 0.01 ||
      Math.abs(tuneState.glow - DEFAULT_TUNE.glow) > 0.01 ||
      Math.abs(tuneState.edges - DEFAULT_TUNE.edges) > 0.01 ||
      tuneState.order !== DEFAULT_TUNE.order ||
      tuneState.geometry !== DEFAULT_TUNE.geometry ||
      tuneState.seed !== DEFAULT_TUNE.seed ||
      tuneState.obsStyle !== DEFAULT_TUNE.obsStyle ||
      tuneState.obsGroupBy !== DEFAULT_TUNE.obsGroupBy ||
      Math.abs(tuneState.obsCenter - DEFAULT_TUNE.obsCenter) > 0.01 ||
      Math.abs(tuneState.obsRepel - DEFAULT_TUNE.obsRepel) > 0.01 ||
      Math.abs(tuneState.obsDist - DEFAULT_TUNE.obsDist) > 0.01 ||
      tuneState.obsOrphans !== DEFAULT_TUNE.obsOrphans
    );
  }

  function syncTuneUI() {
    if (tuneSeedBadge) tuneSeedBadge.textContent = `Seed #${tuneState.seed}`;
    if (tuneOrderEl) tuneOrderEl.value = tuneState.order;
    if (tuneGeometryEl) tuneGeometryEl.value = tuneState.geometry;
    if (tuneSpeedEl) tuneSpeedEl.value = String(tuneState.speed);
    if (tuneSpreadEl) tuneSpreadEl.value = String(tuneState.spread);
    if (tuneSizeEl) tuneSizeEl.value = String(tuneState.size);
    if (tuneGlowEl) tuneGlowEl.value = String(tuneState.glow);
    if (tuneEdgesEl) tuneEdgesEl.value = String(tuneState.edges);
    if (tuneSpeedVal) tuneSpeedVal.textContent = tuneState.speed === 0 ? 'Still (0×)' : `${tuneState.speed.toFixed(2)}×`;
    if (tuneSpreadVal) tuneSpreadVal.textContent = `${tuneState.spread.toFixed(2)}×`;
    if (tuneSizeVal) tuneSizeVal.textContent = `${tuneState.size.toFixed(2)}×`;
    if (tuneGlowVal) tuneGlowVal.textContent = `${tuneState.glow.toFixed(2)}×`;
    if (tuneEdgesVal) tuneEdgesVal.textContent = `${tuneState.edges.toFixed(2)}×`;
    if (obsGroupByEl) obsGroupByEl.value = tuneState.obsGroupBy || 'role';
    if (tuneObsBadge) {
      tuneObsBadge.textContent = tuneState.obsStyle === 'midnight'
        ? 'Midnight'
        : (tuneState.obsStyle === 'project' ? 'Slate' : 'Classic');
    }
    if (tuneObsCenterEl) tuneObsCenterEl.value = String(tuneState.obsCenter);
    if (tuneObsRepelEl) tuneObsRepelEl.value = String(tuneState.obsRepel);
    if (tuneObsDistEl) tuneObsDistEl.value = String(tuneState.obsDist);
    if (tuneObsCenterVal) tuneObsCenterVal.textContent = `${tuneState.obsCenter.toFixed(2)}×`;
    if (tuneObsRepelVal) tuneObsRepelVal.textContent = `${tuneState.obsRepel.toFixed(2)}×`;
    if (tuneObsDistVal) tuneObsDistVal.textContent = `${tuneState.obsDist.toFixed(2)}×`;
    if (tuneObsOrphansEl) tuneObsOrphansEl.checked = Boolean(tuneState.obsOrphans);

    // Context-aware Studio visibility: Physics section appears strictly for Second Brain (dandelion)
    // (Obsidian Presets live in #obs-corner-bar and Group-By lives in #obs-legend — zero duplication)
    const isObsSkin = isObsidianSkin();
    const isForceSim = layout === 'dandelion';
    if (tuneGlowRow) tuneGlowRow.style.display = isObsSkin ? 'none' : 'flex';
    if (tuneObsSec) tuneObsSec.style.display = isForceSim ? 'flex' : 'none';
    if (tuneObsBadge) tuneObsBadge.style.display = isObsSkin ? 'inline-flex' : 'none';

    document.body.setAttribute('data-obs-style', tuneState.obsStyle || 'charcoal');
    syncObsCornerBar();
    if (btnTune) btnTune.classList.toggle('is-tuned', isTuneNonDefault());
  }

  function toggleTune(forceState) {
    tuneOpen = typeof forceState === 'boolean' ? forceState : !tuneOpen;
    if (tuneOpen) closeAllTopMenus();
    if (tunePanel) tunePanel.classList.toggle('collapsed', !tuneOpen);
    if (btnTune) btnTune.classList.toggle('active', tuneOpen);
    syncObsCornerBar();
    return tuneOpen;
  }

  function setTune(patch, opts) {
    if (!patch || typeof patch !== 'object') return { ...tuneState };
    let needsLayout = false;
    let needsFit = false;
    let reheatObsidian = false;
    if (patch.speed !== undefined && Number.isFinite(Number(patch.speed))) {
      tuneState.speed = Math.max(0, Math.min(2.5, Number(patch.speed)));
    }
    if (patch.spread !== undefined && Number.isFinite(Number(patch.spread))) {
      const next = Math.max(0.55, Math.min(1.85, Number(patch.spread)));
      if (Math.abs(next - tuneState.spread) > 0.001) { tuneState.spread = next; needsLayout = true; reheatObsidian = true; }
    }
    if (patch.size !== undefined && Number.isFinite(Number(patch.size))) {
      tuneState.size = Math.max(0.6, Math.min(1.75, Number(patch.size)));
    }
    if (patch.glow !== undefined && Number.isFinite(Number(patch.glow))) {
      tuneState.glow = Math.max(0.2, Math.min(1.85, Number(patch.glow)));
    }
    if (patch.edges !== undefined && Number.isFinite(Number(patch.edges))) {
      tuneState.edges = Math.max(0.2, Math.min(1.9, Number(patch.edges)));
    }
    if (patch.order !== undefined && VALID_TUNE_ORDERS.has(patch.order)) {
      if (patch.order !== tuneState.order) { tuneState.order = patch.order; needsLayout = true; }
    }
    if (patch.geometry !== undefined && VALID_TUNE_GEOMS.has(patch.geometry)) {
      if (patch.geometry !== tuneState.geometry) { tuneState.geometry = patch.geometry; needsLayout = true; needsFit = true; }
    }
    if (patch.seed !== undefined && Number.isFinite(Number(patch.seed))) {
      const nextSeed = Math.max(0, Math.floor(Number(patch.seed)) % 999);
      if (nextSeed !== tuneState.seed) { tuneState.seed = nextSeed; obsidianSimForceFresh = true; needsLayout = true; needsFit = true; }
    }
    if (patch.obsStyle !== undefined && VALID_OBS_STYLES.has(patch.obsStyle)) {
      if (patch.obsStyle !== tuneState.obsStyle) {
        tuneState.obsStyle = patch.obsStyle;
        if (patch.obsOrphans === undefined) {
          tuneState.obsOrphans = patch.obsStyle === 'charcoal';
        }
        obsLegendSig = '';
        obsidianSimForceFresh = true;
        needsLayout = true;
        needsFit = true;
      }
    }
    if (patch.obsGroupBy !== undefined && VALID_OBS_GROUPBY.has(patch.obsGroupBy)) {
      if (patch.obsGroupBy !== tuneState.obsGroupBy) {
        tuneState.obsGroupBy = patch.obsGroupBy;
        obsPinnedGroup = null;
        obsHoverGroup = null;
        obsLegendSig = '';
      }
    }
    if (patch.obsCenter !== undefined && Number.isFinite(Number(patch.obsCenter))) {
      const nextC = Math.max(0.25, Math.min(2.2, Number(patch.obsCenter)));
      if (Math.abs(nextC - tuneState.obsCenter) > 0.001) { tuneState.obsCenter = nextC; reheatObsidian = true; }
    }
    if (patch.obsRepel !== undefined && Number.isFinite(Number(patch.obsRepel))) {
      const nextR = Math.max(0.35, Math.min(2.2, Number(patch.obsRepel)));
      if (Math.abs(nextR - tuneState.obsRepel) > 0.001) { tuneState.obsRepel = nextR; reheatObsidian = true; }
    }
    if (patch.obsDist !== undefined && Number.isFinite(Number(patch.obsDist))) {
      const nextD = Math.max(0.5, Math.min(1.9, Number(patch.obsDist)));
      if (Math.abs(nextD - tuneState.obsDist) > 0.001) { tuneState.obsDist = nextD; reheatObsidian = true; }
    }
    if (patch.obsOrphans !== undefined) {
      const nextO = Boolean(patch.obsOrphans);
      if (nextO !== tuneState.obsOrphans) { tuneState.obsOrphans = nextO; needsLayout = true; needsFit = true; }
    }
    syncTuneUI();
    syncLabelsBtn();
    syncEntitiesBtn();
    syncTasksBtn();
    syncTagsBtn();
    if (needsLayout) {
      computeLayoutTargets(false);
      if (needsFit && !(opts && opts.skipFit)) fitVisibleCamera();
    } else if (reheatObsidian && layout === 'dandelion' && obsidianSim.active) {
      rebuildObsidianSim(true, 18);
      obsidianSim.alpha = Math.max(obsidianSim.alpha, 0.48);
    }
    if (!(opts && opts.skipSave)) scheduleSaveState();
    return { ...tuneState };
  }

  function rearrangeLayout() {
    // Clear manual drag pins on the active layout so the fresh arrangement flows unobstructed
    userOffsets.delete(layout);
    tuneState.seed = (tuneState.seed + 1) % 999 || 1;
    obsidianSimForceFresh = true;
    syncTuneUI();
    syncLabelsBtn();
    syncEntitiesBtn();
    syncTasksBtn();
    syncTagsBtn();
    computeLayoutTargets(false);
    fitVisibleCamera();
    firePulse(selected || hovered || BY_ID.get(egoCenterId));
    scheduleSaveState();
    return tuneState.seed;
  }

  function resetTune() {
    Object.assign(tuneState, DEFAULT_TUNE);
    obsidianSimForceFresh = true;
    syncTuneUI();
    syncLabelsBtn();
    syncEntitiesBtn();
    syncTasksBtn();
    syncTagsBtn();
    computeLayoutTargets(false);
    fitVisibleCamera();
    scheduleSaveState();
    return { ...tuneState };
  }

  if (btnTune) btnTune.addEventListener('click', () => toggleTune());
  if (btnTuneClose) btnTuneClose.addEventListener('click', () => toggleTune(false));
  if (btnRearrange) btnRearrange.addEventListener('click', () => rearrangeLayout());
  if (btnTuneReset) btnTuneReset.addEventListener('click', () => resetTune());
  if (tuneOrderEl) tuneOrderEl.addEventListener('change', () => setTune({ order: tuneOrderEl.value }));
  if (tuneGeometryEl) tuneGeometryEl.addEventListener('change', () => setTune({ geometry: tuneGeometryEl.value }));
  if (tuneSpeedEl) tuneSpeedEl.addEventListener('input', () => setTune({ speed: parseFloat(tuneSpeedEl.value) }));
  if (tuneSpreadEl) tuneSpreadEl.addEventListener('input', () => setTune({ spread: parseFloat(tuneSpreadEl.value) }));
  if (tuneSizeEl) tuneSizeEl.addEventListener('input', () => setTune({ size: parseFloat(tuneSizeEl.value) }));
  if (tuneGlowEl) tuneGlowEl.addEventListener('input', () => setTune({ glow: parseFloat(tuneGlowEl.value) }));
  if (tuneEdgesEl) tuneEdgesEl.addEventListener('input', () => setTune({ edges: parseFloat(tuneEdgesEl.value) }));
  function applyObsidianPreset(preset) {
    if (preset === 'charcoal') {
      setTune({ obsStyle: 'charcoal', obsGroupBy: 'role', obsOrphans: true });
    } else if (preset === 'project') {
      setTune({ obsStyle: 'project', obsGroupBy: 'project', obsOrphans: false });
    } else {
      setTune({ obsStyle: 'midnight', obsGroupBy: 'project', obsOrphans: false });
    }
  }

  if (obsGroupByEl) {
    obsGroupByEl.addEventListener('change', () => {
      setTune({ obsGroupBy: obsGroupByEl.value });
    });
  }
  if (tuneObsCenterEl) tuneObsCenterEl.addEventListener('input', () => setTune({ obsCenter: parseFloat(tuneObsCenterEl.value) }));
  if (tuneObsRepelEl) tuneObsRepelEl.addEventListener('input', () => setTune({ obsRepel: parseFloat(tuneObsRepelEl.value) }));
  if (tuneObsDistEl) tuneObsDistEl.addEventListener('input', () => setTune({ obsDist: parseFloat(tuneObsDistEl.value) }));
  if (tuneObsOrphansEl) tuneObsOrphansEl.addEventListener('change', () => setTune({ obsOrphans: tuneObsOrphansEl.checked }));
  if (btnObsTimelapse) {
    btnObsTimelapse.addEventListener('click', () => {
      if (obsidianSim.timelapseActive) stopObsidianTimelapse();
      else startObsidianTimelapse();
    });
  }
  obsPresetBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      applyObsidianPreset(btn.dataset.obsPreset);
    });
  });
  if (btnObsLegToggle) {
    btnObsLegToggle.addEventListener('click', () => {
      obsLegendCollapsed = !obsLegendCollapsed;
      btnObsLegToggle.textContent = obsLegendCollapsed ? '▸' : '▾';
      syncObsCornerBar();
    });
  }
  if (btnObsLegClear) {
    btnObsLegClear.addEventListener('click', () => {
      obsPinnedGroup = null;
      obsHoverGroup = null;
      obsLegendSig = '';
    });
  }
  if (btnObsTimelapseHud) {
    btnObsTimelapseHud.addEventListener('click', () => {
      if (obsidianSim.timelapseActive) stopObsidianTimelapse();
      else startObsidianTimelapse();
    });
  }
  if (btnObsGearHud) btnObsGearHud.addEventListener('click', () => toggleTune(true));

  if (btnPan) btnPan.addEventListener('click', () => setPanMode(!panMode));
  if (btnFit) btnFit.addEventListener('click', () => fitVisibleCamera());
  btnMove.addEventListener('click', () => setMoveMode(!moveMode));
  window.addEventListener('keydown', ev => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'k') {
      ev.preventDefault();
      searchInput.focus();
      searchInput.select();
      return;
    }
    const ae = document.activeElement;
    const isTyping = ae && (ae.tagName === 'INPUT' || ae.tagName === 'TEXTAREA' || ae.tagName === 'SELECT' || ae.isContentEditable);
    if (ev.key === 'Escape') {
      if ([popSkin, popLayout, popProj, popView].some(p => p && p.classList.contains('open'))) {
        ev.preventDefault();
        closeAllTopMenus();
        return;
      }
      if (isSearchDropdownOpen()) {
        ev.preventDefault();
        closeSearchDropdown();
        searchInput.blur();
        return;
      }
      if (tuneOpen) {
        ev.preventDefault();
        toggleTune(false);
        return;
      }
      if (!isTyping) {
        popDiveHistory();
      }
      return;
    }
    if (isTyping) return;
    if (ev.code === 'Space') {
      ev.preventDefault();
      if (!spacePressed) {
        spacePressed = true;
        syncStageCursorClass();
      }
    } else if (ev.key === '/') {
      ev.preventDefault();
      searchInput.focus();
      searchInput.select();
    } else if ((ev.key === 'p' || ev.key === 'P') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      setPanMode(!panMode);
    } else if ((ev.key === 'f' || ev.key === 'F') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      fitVisibleCamera();
    } else if ((ev.key === 'r' || ev.key === 'R') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      if (ev.shiftKey) rearrangeLayout();
      else toggleRecent();
    } else if ((ev.key === 't' || ev.key === 'T') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      toggleTune();
    } else if ((ev.key === 'l' || ev.key === 'L') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      cycleLabelMode();
    } else if ((ev.key === 'e' || ev.key === 'E') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      toggleEntities();
    } else if ((ev.key === 'o' || ev.key === 'O') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      ev.preventDefault();
      toggleOpenTasks();
    } else if ((ev.key === 'g' || ev.key === 'G') && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
      if (isAtomicAllowed()) {
        ev.preventDefault();
        toggleConceptTags();
      }
    } else if (ev.key === 'm' || ev.key === 'M') {
      setMoveMode(!moveMode);
    }
  });
  window.addEventListener('keyup', ev => {
    if (ev.code === 'Space' && spacePressed) {
      spacePressed = false;
      syncStageCursorClass();
    }
  });
  window.addEventListener('blur', () => {
    if (spacePressed) {
      spacePressed = false;
      syncStageCursorClass();
    }
  });

  document.getElementById('btn-reset-filters').addEventListener('click', () => {
    filterState.layers = new Set(VALID_LAYERS_LIST);
    filterState.kinds = new Set(DEFAULT_KINDS_LIST);
    filterState.wings = new Set((RAW.wings || []).map(w => w.wing));
    filterState.sources = new Set(RAW.sources || ['antigravity', 'antigravity-ide', 'antigravity-cli', 'codex', 'claude']);
    filterState.statuses = new Set(['indexed', 'partial', 'needs_export', 'awaiting_summary']);
    buildFilterUI();
    buildProjectPills();
    syncEntitiesBtn();
    syncTasksBtn();
    syncTagsBtn();
    obsLegendSig = '';
    computeLayoutTargets(false);
    fitVisibleCamera();
    if (recentOpen) renderRecentPanel();
    scheduleSaveState();
  });

  document.getElementById('btn-pulse').addEventListener('click', () => firePulse(selected || hovered || BY_ID.get(egoCenterId)));

  btnHop.addEventListener('click', () => {
    hopMode = (hopMode + 1) % 3;
    btnHop.textContent = hopMode === 0 ? 'Hop: Off' : `Hop: ${hopMode}-hop`;
    btnHop.classList.toggle('active', hopMode > 0);
    syncTopMenus();
    scheduleSaveState();
  });

  function syncLabelsBtn() {
    if (!btnLabels) return;
    btnLabels.textContent = 'Labels: ' + labelMode[0].toUpperCase() + labelMode.slice(1);
    btnLabels.classList.toggle('active', labelMode === 'off');
    syncTopMenus();
  }

  function cycleLabelMode() {
    const order = ['auto', 'minimal', 'off', 'all'];
    const idx = order.indexOf(labelMode);
    labelMode = order[(idx < 0 ? 0 : idx + 1) % order.length];
    syncLabelsBtn();
    scheduleSaveState();
    return labelMode;
  }

  function syncEntitiesBtn() {
    const on = filterState.kinds.has('entity');
    if (btnEntities) {
      btnEntities.textContent = on ? 'Entities: On' : 'Entities: Off';
      btnEntities.classList.toggle('is-muted-toggle', !on);
      btnEntities.setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    syncTopMenus();
  }

  function toggleEntities(forceOn) {
    const nextOn = typeof forceOn === 'boolean' ? forceOn : !filterState.kinds.has('entity');
    if (nextOn) filterState.kinds.add('entity');
    else {
      filterState.kinds.delete('entity');
      if (obsPinnedGroup === 'role:entity') obsPinnedGroup = null;
    }
    obsLegendSig = '';
    syncEntitiesBtn();
    buildFilterUI();
    computeLayoutTargets(false);
    if (recentOpen) renderRecentPanel();
    scheduleSaveState();
    return nextOn;
  }

  function syncTasksBtn() {
    const on = filterState.kinds.has('task');
    if (btnTasks) {
      btnTasks.textContent = on ? 'Open: On' : 'Open: Off';
      btnTasks.classList.toggle('is-muted-toggle', !on);
      btnTasks.setAttribute('aria-pressed', on ? 'true' : 'false');
    }
    syncTopMenus();
  }

  function toggleOpenTasks(forceOn) {
    const nextOn = typeof forceOn === 'boolean' ? forceOn : !filterState.kinds.has('task');
    let exitedBacklog = false;
    if (nextOn) {
      filterState.kinds.add('task');
    } else {
      filterState.kinds.delete('task');
      if (obsPinnedGroup === 'role:task') obsPinnedGroup = null;
      if (openItemsOnly) {
        exitedBacklog = true;
        setOpenItemsOnly(false, { skipFit: true, skipSave: true });
        if (recentOpen && recentOpenedByBacklog) {
          recentOpenedByBacklog = false;
          toggleRecent(false);
        }
      }
    }
    obsLegendSig = '';
    syncTasksBtn();
    buildFilterUI();
    computeLayoutTargets(false);
    if (exitedBacklog) fitVisibleCamera();
    if (recentOpen) renderRecentPanel();
    scheduleSaveState();
    return nextOn;
  }

  function syncTagsBtn() {
    const on = filterState.kinds.has('tag');
    if (btnTags) {
      btnTags.style.display = isAtomicAllowed() ? 'inline-flex' : 'none';
      btnTags.textContent = on ? 'Tags: On' : 'Tags: Off';
      btnTags.classList.toggle('is-muted-toggle', !on);
      btnTags.setAttribute('aria-pressed', on ? 'true' : 'false');
    }
  }

  function toggleConceptTags(forceOn) {
    const nextOn = typeof forceOn === 'boolean' ? forceOn : !filterState.kinds.has('tag');
    if (nextOn) {
      filterState.kinds.add('tag');
    } else {
      filterState.kinds.delete('tag');
      if (obsPinnedGroup === 'role:tag') obsPinnedGroup = null;
    }
    obsLegendSig = '';
    syncTagsBtn();
    buildFilterUI();
    if (layout === 'dandelion') {
      obsidianSimForceFresh = true;
      computeLayoutTargets(false);
      fitVisibleCamera();
    }
    scheduleSaveState();
    return nextOn;
  }

  btnLabels.addEventListener('click', () => cycleLabelMode());
  if (btnEntities) btnEntities.addEventListener('click', () => toggleEntities());
  if (btnTasks) btnTasks.addEventListener('click', () => toggleOpenTasks());
  if (btnTags) btnTags.addEventListener('click', () => toggleConceptTags());

  btnMotion.addEventListener('click', () => {
    motionPaused = !motionPaused;
    btnMotion.textContent = motionPaused ? '▶' : '⏸';
    btnMotion.classList.toggle('active', motionPaused);
  });

  document.getElementById('btn-reset').addEventListener('click', () => {
    targetRotY = 0.35; targetRotX = 0.22; targetPanX = 0; targetPanY = 0; targetZoom = 1.0;
    userOffsets.clear();
    diveHistory = [];
    obsPinnedGroup = null;
    obsHoverGroup = null;
    obsLegendSig = '';
    tuneState.speed = DEFAULT_TUNE.speed;
    tuneState.spread = DEFAULT_TUNE.spread;
    tuneState.size = DEFAULT_TUNE.size;
    tuneState.glow = DEFAULT_TUNE.glow;
    tuneState.edges = DEFAULT_TUNE.edges;
    tuneState.order = DEFAULT_TUNE.order;
    tuneState.geometry = DEFAULT_TUNE.geometry;
    tuneState.seed = DEFAULT_TUNE.seed;
    tuneState.obsCenter = DEFAULT_TUNE.obsCenter;
    tuneState.obsRepel = DEFAULT_TUNE.obsRepel;
    tuneState.obsDist = DEFAULT_TUNE.obsDist;
    syncTuneUI();
    labelMode = 'auto';
    hopMode = 0;
    btnHop.textContent = 'Hop: Off';
    btnHop.classList.remove('active');
    filterState.layers = new Set(VALID_LAYERS_LIST);
    filterState.kinds = new Set(DEFAULT_KINDS_LIST);
    filterState.wings = new Set((RAW.wings || []).map(w => w.wing));
    filterState.sources = new Set(RAW.sources || ['antigravity', 'antigravity-ide', 'antigravity-cli', 'codex', 'claude']);
    filterState.statuses = new Set(['indexed', 'partial', 'needs_export', 'awaiting_summary']);
    buildFilterUI();
    buildProjectPills();
    syncLabelsBtn();
    syncEntitiesBtn();
    syncTasksBtn();
    syncTagsBtn();
    if (obsidianSim.timelapseActive) stopObsidianTimelapse();
    obsidianSimForceFresh = true;
    timelinePlaying = false;
    if (btnPlayTime) btnPlayTime.textContent = '▶';
    timelineStart = null;
    timelineCutoff = null;
    activeDatePreset = null;
    syncDateControlsUI();
    setOpenItemsOnly(false, { skipFit: true, skipSave: true });
    if (recentOpen && recentOpenedByBacklog) {
      recentOpenedByBacklog = false;
      toggleRecent(false);
    }
    selected = null;
    inspectorEl.classList.add('closed');
    if (inspCopyBriefBtn) inspCopyBriefBtn.disabled = true;
    searchInput.value = ''; searchMatchMap.clear(); searchCountEl.textContent = '';
    closeSearchDropdown();
    closeAllTopMenus();
    computeLayoutTargets(false);
    fitVisibleCamera();
    if (recentOpen) renderRecentPanel();
    syncObsCornerBar();
    syncTopMenus();
    clearTimeout(saveTimer);
    savePersistedState();
  });

  let syncToastTimer = null;
  function showSyncToast(msg, kind, sticky) {
    if (!syncToastEl) return;
    syncToastEl.textContent = msg;
    syncToastEl.title = '';
    syncToastEl.classList.remove('is-warn', 'is-err');
    if (kind === 'warn') syncToastEl.classList.add('is-warn');
    else if (kind === 'err') syncToastEl.classList.add('is-err');
    syncToastEl.classList.add('visible');
    clearTimeout(syncToastTimer);
    if (!sticky) {
      syncToastTimer = setTimeout(() => syncToastEl.classList.remove('visible'), 5600);
    }
  }

  function syncSyncPrefsUI() {
    if (syncEngineEl) syncEngineEl.value = syncPrefs.summarizer;
    if (syncAgyModelEl) syncAgyModelEl.value = syncPrefs.agyModel;
    if (syncMaxSumEl) syncMaxSumEl.value = String(syncPrefs.maxSummarize);
    if (syncScanStoresEl) syncScanStoresEl.checked = Boolean(syncPrefs.scanStores);
    const usesAgy = syncPrefs.summarizer === 'auto' || syncPrefs.summarizer === 'agy';
    if (syncAgyModelRow) syncAgyModelRow.style.display = usesAgy ? 'flex' : 'none';
    if (syncEngineBadge) {
      syncEngineBadge.textContent = syncPrefs.summarizer === 'auto'
        ? 'agy → Gemini'
        : (syncPrefs.summarizer === 'agy' ? 'agy Hydrogen' : (syncPrefs.summarizer === 'gemini-api' ? 'Gemini API' : 'Fast Only'));
    }
    if (btnSync) {
      const modeDesc = syncPrefs.summarizer === 'auto'
        ? `Auto-summarize via agy (${syncPrefs.agyModel}) with Gemini API fallback`
        : (syncPrefs.summarizer === 'agy'
          ? `Summarize via agy (${syncPrefs.agyModel})`
          : (syncPrefs.summarizer === 'gemini-api' ? 'Summarize via Gemini API (gemini-flash-lite-latest)' : 'Fast publish + Temporal KG only'));
      btnSync.title = `Sync memory (${modeDesc}) — customize engine in ⚙ Studio`;
    }
  }

  if (syncEngineEl) {
    syncEngineEl.addEventListener('change', () => {
      if (VALID_SYNC_ENGINES.has(syncEngineEl.value)) {
        syncPrefs.summarizer = syncEngineEl.value;
        syncSyncPrefsUI();
        scheduleSaveState();
      }
    });
  }
  if (syncAgyModelEl) {
    syncAgyModelEl.addEventListener('change', () => {
      if (VALID_AGY_MODELS.has(syncAgyModelEl.value)) {
        syncPrefs.agyModel = syncAgyModelEl.value;
        syncSyncPrefsUI();
        scheduleSaveState();
      }
    });
  }
  if (syncMaxSumEl) {
    syncMaxSumEl.addEventListener('change', () => {
      const v = parseInt(syncMaxSumEl.value, 10);
      if (Number.isFinite(v)) {
        syncPrefs.maxSummarize = Math.max(1, Math.min(20, v));
        scheduleSaveState();
      }
    });
  }
  if (syncScanStoresEl) {
    syncScanStoresEl.addEventListener('change', () => {
      syncPrefs.scanStores = Boolean(syncScanStoresEl.checked);
      scheduleSaveState();
    });
  }
  syncSyncPrefsUI();

  async function reloadLiveGraph() {
    const resp = await fetch('/api/graph');
    if (!resp.ok) return null;
    const fresh = await resp.json();
    initGraphData(fresh, true);
    if (recentOpen) renderRecentPanel();
    syncObsCornerBar();
    modePill.textContent = fresh.mempalace_available ? 'LIVE · MCP' : 'LIVE · SQLITE';
    modePill.title = fresh.mempalace_available ? 'Live loopback server connected to MemPalace MCP' : 'Live loopback server (SQLite only — MemPalace offline)';
    return fresh;
  }

  async function finishLiveSyncUI(data) {
    const fresh = await reloadLiveGraph();
    const sm = data.summarize || {};
    const pub = data.publish || {};
    const kg = data.kg || {};
    const pubDelta = (pub.added || 0) + (pub.updated || 0) + (pub.reconciled || 0);
    const nodeCnt = fresh && fresh.counts ? fresh.counts.nodes : NODES.filter(n => !n._atomicLeaf).length;
    const parts = [`Synced ✓ (${data.duration_sec || 0}s)`];
    if (sm.succeeded > 0) {
      const via = [];
      if (sm.via_agy > 0) via.push(`agy:${sm.via_agy}`);
      if (sm.via_gemini_api > 0) via.push(`gemini:${sm.via_gemini_api}`);
      parts.push(`Sum +${sm.succeeded}${via.length ? ' (' + via.join(', ') + ')' : ''}`);
    }
    parts.push(`Pub +${pubDelta}`);
    parts.push(`KG +${kg.triples_added || 0}`);
    parts.push(`Tunnels +${kg.tunnels_added || 0}`);
    parts.push(`${nodeCnt} base nodes`);
    if (data.awaiting_summary > 0) parts.push(`${data.awaiting_summary} awaiting summary`);
    const warnList = Array.isArray(data.warnings) ? data.warnings.filter(Boolean).map(String) : [];
    if (warnList.length) {
      const first = warnList[0].length > 140 ? warnList[0].slice(0, 137) + '…' : warnList[0];
      parts.push(`⚠ ${warnList.length} warning${warnList.length > 1 ? 's' : ''}: ${first}`);
    }
    const warn = !kg.mempalace_available || (pub.failed || 0) > 0 || (sm.failed || 0) > 0 || (sm.fallback_count || 0) > 0 || warnList.length > 0;
    showSyncToast(parts.join(' · '), warn ? 'warn' : 'ok', false);
    if (syncToastEl) syncToastEl.title = warnList.join('\n');
    return data;
  }

  // Follow an async sync job until it finishes. Survives brief status hiccups and gives up after a deadline,
  // and every exit replaces the sticky progress toast so it can never stay on screen forever.
  async function followSyncJob(targetJobId) {
    const deadline = Date.now() + 45 * 60 * 1000;
    let errStreak = 0;
    while (Date.now() < deadline) {
      await new Promise(r => setTimeout(r, 950));
      let st;
      try {
        const stResp = await fetch('/api/sync/status');
        if (!stResp.ok) throw new Error('Sync status HTTP ' + stResp.status);
        st = await stResp.json();
        errStreak = 0;
      } catch (err) {
        errStreak += 1;
        if (errStreak >= 6) throw err;
        continue;
      }
      if (targetJobId && st.job_id && st.job_id !== targetJobId) {
        showSyncToast('Another sync started; showing the latest graph.', 'warn', false);
        await reloadLiveGraph();
        return null;
      }
      if (st.running) {
        const prog = st.total > 0 ? ` (${st.done}/${st.total})` : '';
        showSyncToast('⟳ ' + (st.message || ('Syncing: ' + st.stage)) + prog, 'ok', true);
        continue;
      }
      if (st.error) {
        showSyncToast('Sync failed: ' + st.error, 'err', false);
        return null;
      }
      if (st.result) return await finishLiveSyncUI(st.result);
      showSyncToast('Sync finished without a result; reloaded the graph.', 'warn', false);
      await reloadLiveGraph();
      return null;
    }
    showSyncToast('Sync is still running after 45 min; stopped watching. Use ↻ Refresh later.', 'warn', false);
    return null;
  }

  let syncInFlight = false;
  async function runLiveSync() {
    if (!isLive || !BOOT.syncEnabled || !BOOT.syncToken || syncInFlight) return null;
    syncInFlight = true;
    if (btnSync) {
      btnSync.disabled = true;
      btnSync.textContent = '⟳ Syncing…';
    }
    showSyncToast(
      syncPrefs.scanStores
        ? `⟳ Scanning stores & auto-summarizing (${syncPrefs.summarizer === 'auto' ? 'agy Hydrogen → Gemini API' : syncPrefs.summarizer})…`
        : '⟳ Syncing MemPalace & Temporal KG…',
      'ok',
      true
    );
    try {
      const reqPayload = {
        async_job: true,
        scan_stores: Boolean(syncPrefs.scanStores),
        per_project: syncPrefs.scanStores ? syncPrefs.perProject : null,
        summarizer: syncPrefs.summarizer,
        agy_model: syncPrefs.agyModel,
        gemini_model: syncPrefs.geminiModel,
        max_summarize: syncPrefs.maxSummarize,
      };
      const resp = await fetch('/api/sync', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Sync-Token': BOOT.syncToken,
        },
        body: JSON.stringify(reqPayload),
      });
      const data = await resp.json().catch(() => ({}));
      if (resp.status === 409 && data.status && data.status.running) {
        // A sync started elsewhere (another tab) is already running: follow it instead of failing.
        return await followSyncJob(data.status.job_id || null);
      }
      if (!resp.ok || !data.ok) {
        showSyncToast('Sync failed: ' + (data.error || ('HTTP ' + resp.status)), 'err', false);
        return null;
      }
      if (resp.status === 202 && data.started) {
        return await followSyncJob(data.job_id || null);
      }
      return await finishLiveSyncUI(data);
    } catch (err) {
      showSyncToast('Sync error: ' + String(err && err.message ? err.message : err), 'err', false);
      return null;
    } finally {
      syncInFlight = false;
      if (btnSync) {
        btnSync.disabled = false;
        btnSync.textContent = '⟳ Sync';
      }
    }
  }

  if (btnSync) {
    btnSync.addEventListener('click', () => runLiveSync());
  }

  btnRefresh.addEventListener('click', async () => {
    if (refreshInFlight) return;
    refreshInFlight = true;
    btnRefresh.disabled = true;
    btnRefresh.textContent = '↻ …';
    try {
      await reloadLiveGraph();
    } finally {
      refreshInFlight = false;
      btnRefresh.disabled = false;
      btnRefresh.textContent = '↻ Refresh';
    }
  });

  document.getElementById('insp-close').addEventListener('click', () => {
    selected = null;
    inspectorEl.classList.add('closed');
    if (inspCopyBriefBtn) inspCopyBriefBtn.disabled = true;
    syncObsCornerBar();
    scheduleSaveState();
  });
  document.getElementById('insp-pulse').addEventListener('click', () => { if (selected) firePulse(selected); });
  document.getElementById('insp-ego').addEventListener('click', () => {
    if (!selected) return;
    egoCenterId = selected.id;
    applyLayout('radial');
    targetPanX = 0; targetPanY = 0;
  });

  function findStartSliderIndex(isoStr) {
    if (!datesList.length) return 0;
    if (!isoStr) return 0;
    for (let i = 0; i < datesList.length; i++) {
      if (datesList[i] >= isoStr) return i;
    }
    return datesList.length - 1;
  }

  function findEndSliderIndex(isoStr) {
    if (!datesList.length) return 0;
    const maxIdx = datesList.length - 1;
    if (!isoStr) return maxIdx;
    for (let i = maxIdx; i >= 0; i--) {
      if (datesList[i] <= isoStr) return i;
    }
    return 0;
  }

  function syncDateControlsUI() {
    const maxIdx = Math.max(0, datesList.length - 1);
    const fromIdx = timelineStart ? findStartSliderIndex(timelineStart) : 0;
    const toIdx = timelineCutoff ? findEndSliderIndex(timelineCutoff) : maxIdx;
    const clampedFrom = Math.min(fromIdx, toIdx);
    const clampedTo = Math.max(clampedFrom, toIdx);

    if (timeFromSlider) {
      timeFromSlider.value = clampedFrom;
      timeFromSlider.style.zIndex = (maxIdx > 0 && clampedFrom >= maxIdx - 1) ? '5' : '3';
    }
    if (timeSlider) {
      timeSlider.value = clampedTo;
      timeSlider.style.zIndex = '4';
    }
    if (dualRangeFill) {
      const denom = Math.max(1, maxIdx);
      const leftPct = datesList.length <= 1 ? 0 : (clampedFrom / denom) * 100;
      const rightPct = datesList.length <= 1 ? 100 : (clampedTo / denom) * 100;
      dualRangeFill.style.left = leftPct + '%';
      dualRangeFill.style.width = Math.max(0, rightPct - leftPct) + '%';
    }
    if (dateFromInput && document.activeElement !== dateFromInput) {
      dateFromInput.value = timelineStart || '';
    }
    if (dateFromInput) dateFromInput.classList.toggle('has-val', Boolean(timelineStart));
    if (dateToInput && document.activeElement !== dateToInput) {
      dateToInput.value = timelineCutoff || '';
    }
    if (dateToInput) dateToInput.classList.toggle('has-val', Boolean(timelineCutoff));

    const label = formatDateRangeLabel();
    if (timeReadout) timeReadout.textContent = label;
    if (timePillLbl) timePillLbl.textContent = label;

    const isAll = !timelineStart && !timelineCutoff;
    if (btnTimeAll) btnTimeAll.classList.toggle('active', isAll);
    datePresetBtns.forEach(btn => {
      const days = Number(btn.dataset.datePreset);
      btn.classList.toggle('active', activeDatePreset === days && !timelineCutoff);
    });
  }

  function setDateRange(fromStr, toStr, opts) {
    const options = opts || {};
    let nextFrom = (fromStr && isValidIsoDate(fromStr)) ? fromStr : null;
    let nextTo = (toStr && isValidIsoDate(toStr)) ? toStr : null;
    if (nextFrom && nextTo && nextFrom > nextTo) {
      if (options.anchor === 'to') nextFrom = nextTo;
      else nextTo = nextFrom;
    }
    timelineStart = nextFrom;
    timelineCutoff = nextTo;
    if (!options.keepPreset) activeDatePreset = null;
    if (!options.fromPlayback && timelinePlaying) {
      timelinePlaying = false;
      if (btnPlayTime) btnPlayTime.textContent = '▶';
    }
    syncDateControlsUI();
    if (options.fit) dateLayoutFitPending = true;
    if (options.defer) {
      // Slider drags and typing fire many events: rebuild the layout at most once per frame.
      if (!dateLayoutRaf) dateLayoutRaf = requestAnimationFrame(flushDateLayout);
    } else {
      if (dateLayoutRaf) { cancelAnimationFrame(dateLayoutRaf); dateLayoutRaf = 0; }
      flushDateLayout();
    }
    if (!options.skipSave) scheduleSaveState();
  }

  function flushDateLayout() {
    dateLayoutRaf = 0;
    obsLegendSig = '';
    if (layout === 'dandelion') obsidianSimForceFresh = true;
    computeLayoutTargets(false);
    if (dateLayoutFitPending) { dateLayoutFitPending = false; fitVisibleCamera(); }
    syncTopMenus();
    if (recentOpen) renderRecentPanel();
  }

  function localIsoToday() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  }

  function syncTimelineFromSliders(changedHandle) {
    if (!datesList.length) return;
    const maxIdx = datesList.length - 1;
    let fromIdx = timeFromSlider ? parseInt(timeFromSlider.value, 10) : 0;
    let toIdx = parseInt(timeSlider.value, 10);
    if (!Number.isFinite(fromIdx)) fromIdx = 0;
    if (!Number.isFinite(toIdx)) toIdx = maxIdx;
    if (fromIdx > toIdx) {
      if (changedHandle === 'from') toIdx = fromIdx;
      else fromIdx = toIdx;
    }
    const nextFrom = fromIdx <= 0 ? null : datesList[Math.min(maxIdx, fromIdx)];
    const nextTo = toIdx >= maxIdx ? null : datesList[Math.max(0, toIdx)];
    // Force both inputs to reflect slider values even if previously focused
    if (dateFromInput) dateFromInput.value = nextFrom || '';
    if (dateToInput) dateToInput.value = nextTo || '';
    setDateRange(nextFrom, nextTo, { anchor: changedHandle, defer: true });
  }

  function applyDatePreset(days) {
    const nDays = Number(days);
    if (!Number.isFinite(nDays) || nDays <= 0) {
      setDateRange(null, null, { fit: true });
      return;
    }
    // Count back from the newest activity, but never from a future-dated item (e.g. a KG fact valid from next month).
    const today = localIsoToday();
    const lastDataDay = datesList.length ? datesList[datesList.length - 1] : today;
    const anchorDay = lastDataDay > today ? today : lastDataDay;
    const startDay = shiftIsoDate(anchorDay, -(nDays - 1));
    activeDatePreset = nDays;
    if (dateFromInput) dateFromInput.value = startDay || '';
    if (dateToInput) dateToInput.value = '';
    setDateRange(startDay, null, { keepPreset: true, fit: true });
  }

  if (timeFromSlider) {
    timeFromSlider.addEventListener('input', () => syncTimelineFromSliders('from'));
  }
  timeSlider.addEventListener('input', () => syncTimelineFromSliders('to'));

  if (dateFromInput) {
    // While typing (committing=false), a half-typed year such as 0002 must not drag the other bound with it:
    // a value that conflicts with the To bound waits for change/Enter instead of overwriting it.
    const handleFromInput = (shouldFit, committing) => {
      const val = (dateFromInput.value || '').trim();
      if (!val) {
        setDateRange(null, timelineCutoff, { anchor: 'from', fit: shouldFit, defer: !committing });
      } else if (isValidIsoDate(val)) {
        if (!committing && (val < '1000-01-01' || (timelineCutoff && val > timelineCutoff))) return;
        setDateRange(val, timelineCutoff, { anchor: 'from', fit: shouldFit, defer: !committing });
      }
    };
    dateFromInput.addEventListener('input', () => handleFromInput(false, false));
    dateFromInput.addEventListener('change', () => {
      handleFromInput(true, true);
      syncDateControlsUI();
    });
    dateFromInput.addEventListener('keydown', ev => {
      if (ev.key === 'Enter') { handleFromInput(true, true); dateFromInput.blur(); }
    });
  }

  if (dateToInput) {
    const handleToInput = (shouldFit, committing) => {
      const val = (dateToInput.value || '').trim();
      if (!val) {
        setDateRange(timelineStart, null, { anchor: 'to', fit: shouldFit, defer: !committing });
      } else if (isValidIsoDate(val)) {
        if (!committing && (val < '1000-01-01' || (timelineStart && val < timelineStart))) return;
        setDateRange(timelineStart, val, { anchor: 'to', fit: shouldFit, defer: !committing });
      }
    };
    dateToInput.addEventListener('input', () => handleToInput(false, false));
    dateToInput.addEventListener('change', () => {
      handleToInput(true, true);
      syncDateControlsUI();
    });
    dateToInput.addEventListener('keydown', ev => {
      if (ev.key === 'Enter') { handleToInput(true, true); dateToInput.blur(); }
    });
  }

  datePresetBtns.forEach(btn => {
    btn.addEventListener('click', () => applyDatePreset(Number(btn.dataset.datePreset)));
  });

  if (btnTimeAll) {
    btnTimeAll.addEventListener('click', () => {
      if (dateFromInput) dateFromInput.value = '';
      if (dateToInput) dateToInput.value = '';
      setDateRange(null, null, { fit: true });
    });
  }

  btnPlayTime.addEventListener('click', () => {
    if (!datesList.length) return;
    timelinePlaying = !timelinePlaying;
    btnPlayTime.textContent = timelinePlaying ? '⏸' : '▶';
    if (timelinePlaying) {
      const maxIdx = Math.max(0, datesList.length - 1);
      const startIdx = timelineStart ? findStartSliderIndex(timelineStart) : 0;
      if (!timelineCutoff || findEndSliderIndex(timelineCutoff) >= maxIdx) {
        setDateRange(timelineStart, datesList[startIdx], { skipSave: true, fromPlayback: true });
      }
    }
    syncTopMenus();
  });

  // Expose tiny debug hook for automated checks
  window.__MEMORY_GRAPH__ = {
    getState: () => ({
      skin,
      layout,
      panMode,
      moveMode,
      openItemsOnly,
      dockCollapsed,
      similarityEdges: EDGES.filter(e => e.layer === 'similarity').length,
      nodes: NODES.length,
      edges: EDGES.length,
      mode: BOOT.mode,
      selectedId: selected ? selected.id : null,
      timelineStart,
      timelineCutoff,
      pinnedCount: (userOffsets.get(layout) || new Map()).size,
      tuneOpen,
      tune: { ...tuneState },
    }),
    get panMode() { return panMode; },
    getTune: () => ({ ...tuneState }),
    setSkin: selectUserSkin,
    setLayout: selectUserLayout,
    applyObsidianPreset,
    setPanMode,
    setMoveMode,
    fitVisibleCamera,
    setOpenItemsOnly,
    setDateRange,
    applyDatePreset,
    toggleEntities,
    toggleOpenTasks,
    toggleConceptTags,
    toggleDock,
    toggleRecent,
    jumpToLatestSession,
    toggleTune,
    setTune,
    rearrangeLayout,
    resetTune,
    startObsidianTimelapse,
    stopObsidianTimelapse,
    copyBrief,
  };

  function syncHudBounds() {
    const topEl = document.querySelector('.top-hud');
    const botEl = document.querySelector('.bottom-hud');
    if (topEl) {
      hudTopPx = Math.ceil(topEl.getBoundingClientRect().bottom + 10);
      document.documentElement.style.setProperty('--hud-top', hudTopPx + 'px');
    }
    if (botEl) {
      hudBottomPx = Math.ceil(window.innerHeight - botEl.getBoundingClientRect().top + 10);
      document.documentElement.style.setProperty('--hud-bottom', hudBottomPx + 'px');
    }
    if (isSearchDropdownOpen()) positionSearchDropdown();
  }
  if (typeof ResizeObserver !== 'undefined') {
    const ro = new ResizeObserver(syncHudBounds);
    const topEl = document.querySelector('.top-hud');
    const botEl = document.querySelector('.bottom-hud');
    if (topEl) ro.observe(topEl);
    if (botEl) ro.observe(botEl);
  }

  window.addEventListener('hashchange', () => applyRestoredState(true));
  window.addEventListener('resize', () => {
    resize();
    syncHudBounds();
    if (isSearchDropdownOpen()) positionSearchDropdown();
  });
  resize();
  syncHudBounds();
  initGraphData(RAW, false);
  applyRestoredState(false);
  isBooting = false;
  firePulse(selected || BY_ID.get(egoCenterId));
  requestAnimationFrame(render);
})();
</script>
</body>
</html>
"""
