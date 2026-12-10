"""100% self-contained, zero-CDN Bilingual (English + Arabic) Visual Guide & Reference
for the Multi-Agent Memory Palace & Interactive Session Graph Explorer.
"""
from __future__ import annotations

import html as html_lib
import json


def _safe_json(obj: object) -> str:
    """JSON for an inline <script>: escapes <, >, & so no string can end or re-open a script block."""
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def render_docs_html(
    *,
    mode: str = "live",
    explorer_href: str = "/",
    default_lang: str = "en",
    title: str = "Memory Graph Explorer — Visual Guide & Reference | الدليل المرئي لمستكشف الذاكرة",
) -> str:
    """Render the zero-CDN bilingual (English + Arabic) visual documentation page."""
    lang = "ar" if str(default_lang).lower().startswith("ar") else "en"
    boot = {
        "mode": mode,
        "explorerHref": explorer_href or "/",
        "defaultLang": lang,
    }
    safe_href = html_lib.escape(explorer_href or "/", quote=True)
    safe_title = html_lib.escape(title, quote=False)
    return (
        _DOCS_TEMPLATE.replace("__TITLE__", safe_title)
        .replace("__EXPLORER_HREF__", safe_href)
        .replace("__BOOT_JSON__", _safe_json(boot))
    )


_DOCS_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__</title>
<style>
  :root {
    --bg-0: #060913;
    --bg-1: #0b1020;
    --bg-card: rgba(13, 19, 36, 0.82);
    --bg-card-hi: rgba(18, 26, 48, 0.92);
    --bg-code: rgba(4, 7, 15, 0.88);
    --border: rgba(148, 163, 184, 0.17);
    --border-hi: rgba(56, 189, 248, 0.42);
    --text-main: #f1f5f9;
    --text-body: #cbd5e1;
    --text-muted: #94a3b8;
    --text-dim: #64748b;
    --accent: #38bdf8;
    --accent-soft: rgba(56, 189, 248, 0.14);
    --purple: #cba6f7;
    --purple-soft: rgba(203, 166, 247, 0.14);
    --amber: #f6c177;
    --amber-soft: rgba(246, 193, 119, 0.15);
    --teal: #8bd5ca;
    --teal-soft: rgba(139, 213, 202, 0.14);
    --coral: #f28b82;
    --blue: #7aa2f7;
    --apricot: #fab387;
    --slate: #8c97b3;
    --radius-lg: 16px;
    --radius-md: 12px;
    --radius-sm: 8px;
    --font-sans: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, Tahoma, Arial, sans-serif;
    --font-ar: "Segoe UI", Tahoma, "Noto Sans Arabic", system-ui, Arial, sans-serif;
    --font-mono: ui-monospace, "Cascadia Code", "SFMono-Regular", Consolas, monospace;
  }

  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body {
    margin: 0;
    background:
      radial-gradient(960px 480px at 14% -4%, rgba(56, 189, 248, 0.13), transparent 62%),
      radial-gradient(880px 460px at 88% 2%, rgba(203, 166, 247, 0.11), transparent 60%),
      linear-gradient(180deg, var(--bg-0) 0%, var(--bg-1) 100%);
    color: var(--text-main);
    font-family: var(--font-sans);
    line-height: 1.62;
    min-height: 100vh;
    overflow-x: hidden;
  }
  html[lang="ar"] body {
    font-family: var(--font-ar);
    line-height: 1.76;
  }

  /* Instant zero-flicker bilingual visibility rules */
  html[lang="en"] .i18n-ar { display: none !important; }
  html[lang="ar"] .i18n-en { display: none !important; }

  a { color: var(--accent); text-decoration: none; }
  a:hover { text-decoration: underline; }

  svg { direction: ltr; }
  code, .mono {
    font-family: var(--font-mono);
    direction: ltr;
    unicode-bidi: isolate;
  }
  p code, li code, td code, h2 code, h3 code, h4 code, span code {
    font-size: 0.86em;
    padding: 1.5px 6px;
    border-radius: 5px;
    background: rgba(56, 189, 248, 0.10);
    border: 1px solid rgba(56, 189, 248, 0.22);
    color: #e0f2fe;
  }

  /* Sticky Top Navigation */
  .topbar {
    position: sticky;
    top: 0;
    z-index: 100;
    background: rgba(7, 11, 22, 0.86);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border-bottom: 1px solid var(--border);
  }
  .topbar-inner {
    max-width: 1280px;
    margin: 0 auto;
    padding: 10px 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }
  .brand-group {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand-dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: linear-gradient(135deg, #38bdf8, #cba6f7);
    box-shadow: 0 0 14px rgba(56, 189, 248, 0.75);
    flex-shrink: 0;
  }
  .brand-title {
    font-weight: 700;
    font-size: 14.5px;
    letter-spacing: 0.01em;
    color: var(--text-main);
  }
  .mode-badge {
    font-family: var(--font-mono);
    font-size: 10.5px;
    padding: 2px 8px;
    border-radius: 999px;
    border: 1px solid var(--border-hi);
    background: var(--accent-soft);
    color: #e0f2fe;
    direction: ltr;
  }

  .nav-links {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
  }
  .nav-pill {
    padding: 5px 10px;
    border-radius: 999px;
    font-size: 12px;
    color: var(--text-muted);
    border: 1px solid transparent;
    transition: all 0.15s ease;
    white-space: nowrap;
  }
  .nav-pill:hover {
    color: var(--text-main);
    background: rgba(255, 255, 255, 0.06);
    border-color: var(--border);
    text-decoration: none;
  }

  .top-actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .lang-switch {
    display: inline-flex;
    align-items: center;
    padding: 3px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid var(--border);
    direction: ltr;
  }
  .lang-btn {
    appearance: none;
    border: none;
    background: transparent;
    color: var(--text-muted);
    font-size: 12px;
    font-weight: 600;
    padding: 4px 11px;
    border-radius: 999px;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .lang-btn:hover { color: var(--text-main); }
  .lang-btn.active {
    background: linear-gradient(135deg, rgba(56, 189, 248, 0.25), rgba(203, 166, 247, 0.25));
    color: #ffffff;
    box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.45);
  }

  .btn-explorer {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 13px;
    border-radius: 999px;
    font-size: 12.5px;
    font-weight: 600;
    color: #04111f;
    background: linear-gradient(135deg, #38bdf8, #7dd3fc);
    box-shadow: 0 4px 16px rgba(56, 189, 248, 0.28);
    transition: transform 0.14s ease, box-shadow 0.14s ease;
    white-space: nowrap;
  }
  .btn-explorer:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 22px rgba(56, 189, 248, 0.42);
    text-decoration: none;
  }

  /* Main Container */
  .container {
    max-width: 1240px;
    margin: 0 auto;
    padding: 32px 20px 72px;
    display: flex;
    flex-direction: column;
    gap: 40px;
  }

  /* Hero Section */
  .hero {
    position: relative;
    padding: 28px 30px;
    border-radius: var(--radius-lg);
    background:
      radial-gradient(520px 220px at 85% 15%, rgba(203, 166, 247, 0.14), transparent 70%),
      linear-gradient(145deg, rgba(15, 23, 42, 0.92), rgba(9, 14, 28, 0.88));
    border: 1px solid var(--border-hi);
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.45);
  }
  .eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    font-family: var(--font-mono);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    padding: 3px 10px;
    border-radius: 999px;
    background: var(--purple-soft);
    border: 1px solid rgba(203, 166, 247, 0.34);
    color: #e9d5ff;
    margin-bottom: 12px;
  }
  .hero h1 {
    margin: 0 0 10px;
    font-size: clamp(24px, 3.2vw, 34px);
    line-height: 1.25;
    letter-spacing: -0.015em;
  }
  .hero-lead {
    margin: 0 0 22px;
    max-width: 880px;
    font-size: 15px;
    color: var(--text-body);
  }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 12px;
  }
  .kpi-card {
    padding: 13px 15px;
    border-radius: var(--radius-md);
    background: rgba(6, 10, 22, 0.62);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .kpi-val {
    font-family: var(--font-mono);
    font-size: 18px;
    font-weight: 700;
    color: var(--accent);
  }
  .kpi-lbl {
    font-size: 13px;
    font-weight: 600;
    color: var(--text-main);
  }
  .kpi-sub {
    font-size: 12px;
    color: var(--text-muted);
  }

  /* Section Headers & Cards */
  .section {
    scroll-margin-top: 76px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .sec-head {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--border);
    padding-bottom: 10px;
  }
  .sec-title-wrap {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .sec-num {
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 7px;
    background: var(--accent-soft);
    border: 1px solid var(--border-hi);
    color: var(--accent);
  }
  .sec-head h2 {
    margin: 0;
    font-size: 21px;
    letter-spacing: -0.01em;
  }
  .sec-desc {
    margin: 0;
    font-size: 14px;
    color: var(--text-muted);
    max-width: 920px;
  }

  .card {
    padding: 20px;
    border-radius: var(--radius-lg);
    background: var(--bg-card);
    border: 1px solid var(--border);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.28);
  }

  /* Visual SVG Diagram Stage */
  .diagram-stage {
    width: 100%;
    overflow-x: auto;
    padding: 8px 4px;
    direction: ltr;
  }
  .diagram-stage svg {
    width: 100%;
    min-width: 760px;
    height: auto;
    display: block;
  }

  /* Visual HUD Replica */
  .hud-replica-wrap {
    padding: 18px;
    border-radius: var(--radius-md);
    background: rgba(4, 8, 18, 0.85);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .hud-replica-bar {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    padding: 9px 11px;
    border-radius: 12px;
    background: rgba(11, 17, 34, 0.92);
    border: 1px solid rgba(148, 163, 184, 0.24);
    direction: ltr;
  }
  .mock-search {
    padding: 5px 10px;
    border-radius: 8px;
    background: rgba(2, 6, 16, 0.7);
    border: 1px solid var(--border);
    font-size: 11.5px;
    color: var(--text-muted);
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }
  .mock-cluster {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-wrap: wrap;
    padding: 4px 6px;
    border-radius: 9px;
    border: 1px solid var(--border);
  }
  .mock-cluster.c-view {
    background: rgba(56, 189, 248, 0.08);
    border-color: rgba(56, 189, 248, 0.36);
  }
  .mock-cluster.c-nav {
    background: rgba(139, 213, 202, 0.08);
    border-color: rgba(139, 213, 202, 0.34);
  }
  .mock-cluster.c-tools {
    background: rgba(203, 166, 247, 0.08);
    border-color: rgba(203, 166, 247, 0.34);
    margin-left: auto;
  }
  .mock-lbl {
    font-family: var(--font-mono);
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0 4px;
    color: var(--text-muted);
  }
  .mock-btn {
    font-size: 11px;
    padding: 3.5px 8px;
    border-radius: 6px;
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(148, 163, 184, 0.2);
    color: var(--text-main);
    white-space: nowrap;
  }
  .mock-btn.hi-amber {
    background: rgba(246, 193, 119, 0.16);
    border-color: rgba(246, 193, 119, 0.45);
    color: #fde68a;
  }
  .mock-btn.hi-purple {
    background: rgba(203, 166, 247, 0.16);
    border-color: rgba(203, 166, 247, 0.45);
    color: #f3e8ff;
  }

  .cluster-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 14px;
  }
  .cluster-card {
    padding: 16px 18px;
    border-radius: var(--radius-md);
    background: rgba(9, 14, 28, 0.78);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .cluster-card.view-border { border-top: 3px solid var(--accent); }
  .cluster-card.nav-border { border-top: 3px solid var(--teal); }
  .cluster-card.tools-border { border-top: 3px solid var(--purple); }
  .cluster-card h3 {
    margin: 0;
    font-size: 15.5px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .ctrl-list {
    margin: 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 9px;
    font-size: 13px;
    color: var(--text-body);
  }
  .ctrl-list li {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding-bottom: 8px;
    border-bottom: 1px dashed rgba(148, 163, 184, 0.12);
  }
  .ctrl-list li:last-child { border-bottom: none; padding-bottom: 0; }
  .ctrl-head {
    display: flex;
    align-items: center;
    gap: 7px;
    font-weight: 600;
    color: var(--text-main);
  }
  .kbd {
    font-family: var(--font-mono);
    font-size: 10.5px;
    padding: 1px 6px;
    border-radius: 5px;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(148, 163, 184, 0.28);
    color: #e2e8f0;
    direction: ltr;
  }

  /* Visual Color & Shape Dictionary */
  .role-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(265px, 1fr));
    gap: 12px;
  }
  .role-card {
    padding: 14px 15px;
    border-radius: var(--radius-md);
    background: rgba(8, 13, 26, 0.8);
    border: 1px solid var(--border);
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }
  .role-icon {
    width: 44px;
    height: 44px;
    border-radius: 11px;
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .role-body {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
  }
  .role-title {
    font-size: 14px;
    font-weight: 700;
    color: var(--text-main);
    display: flex;
    align-items: center;
    gap: 7px;
    flex-wrap: wrap;
  }
  .hex-tag {
    font-family: var(--font-mono);
    font-size: 10.5px;
    padding: 1px 6px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.06);
    color: var(--text-muted);
    direction: ltr;
  }
  .role-desc {
    font-size: 12.5px;
    color: var(--text-body);
    margin: 0;
  }

  /* Edge Layers Strip */
  .edge-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(215px, 1fr));
    gap: 10px;
    margin-top: 14px;
  }
  .edge-card {
    padding: 11px 13px;
    border-radius: var(--radius-sm);
    background: rgba(5, 9, 20, 0.72);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .edge-card h4 {
    margin: 0;
    font-size: 13px;
    color: var(--text-main);
  }
  .edge-card p {
    margin: 0;
    font-size: 12px;
    color: var(--text-muted);
  }

  /* Open Tasks vs Normal Mode Comparison */
  .compare-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 16px;
  }
  .compare-box {
    padding: 18px;
    border-radius: var(--radius-md);
    background: rgba(8, 13, 26, 0.84);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .compare-box.amber-focus {
    border-color: rgba(246, 193, 119, 0.45);
    background: linear-gradient(160deg, rgba(28, 21, 12, 0.55), rgba(8, 13, 26, 0.88));
  }
  .compare-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .compare-hdr h3 {
    margin: 0;
    font-size: 16px;
  }
  .state-pill {
    font-family: var(--font-mono);
    font-size: 10.5px;
    padding: 2px 8px;
    border-radius: 999px;
    border: 1px solid var(--border);
    direction: ltr;
  }
  .compare-svg {
    width: 100%;
    height: auto;
    border-radius: 10px;
    background: #050813;
    border: 1px solid rgba(148, 163, 184, 0.15);
    display: block;
  }
  .bullet-check {
    margin: 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 7px;
    font-size: 13px;
    color: var(--text-body);
  }

  /* 8 Layouts & Presets Gallery */
  .layout-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(265px, 1fr));
    gap: 14px;
  }
  .layout-card {
    padding: 15px;
    border-radius: var(--radius-md);
    background: var(--bg-card);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 10px;
    transition: border-color 0.16s ease, transform 0.16s ease;
  }
  .layout-card:hover {
    border-color: var(--border-hi);
    transform: translateY(-2px);
  }
  .layout-preview {
    width: 100%;
    height: 118px;
    border-radius: 9px;
    background: radial-gradient(circle at 50% 50%, #101932 0%, #060914 100%);
    border: 1px solid rgba(148, 163, 184, 0.14);
    display: block;
  }
  .layout-card h3 {
    margin: 0;
    font-size: 15px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }
  .layout-card p {
    margin: 0;
    font-size: 12.5px;
    color: var(--text-body);
    flex: 1;
  }
  .try-link {
    align-self: flex-start;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 12px;
    font-weight: 600;
    padding: 5px 11px;
    border-radius: 7px;
    background: var(--accent-soft);
    border: 1px solid var(--border-hi);
    color: #e0f2fe;
    transition: background 0.15s ease;
  }
  .try-link:hover {
    background: rgba(56, 189, 248, 0.25);
    text-decoration: none;
  }

  /* CLI & Shortcuts */
  .cli-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 14px;
  }
  .cmd-card {
    padding: 15px;
    border-radius: var(--radius-md);
    background: rgba(8, 12, 24, 0.85);
    border: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .cmd-card-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .cmd-card-top h4 {
    margin: 0;
    font-size: 13.5px;
    color: var(--text-main);
  }
  .copy-btn {
    appearance: none;
    border: 1px solid var(--border);
    background: rgba(255, 255, 255, 0.05);
    color: var(--text-body);
    font-family: var(--font-mono);
    font-size: 11px;
    padding: 3px 9px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.14s ease;
  }
  .copy-btn:hover {
    border-color: var(--border-hi);
    color: #ffffff;
  }
  .cmd-pre {
    margin: 0;
    padding: 10px 12px;
    border-radius: 8px;
    background: var(--bg-code);
    border: 1px solid rgba(148, 163, 184, 0.14);
    font-family: var(--font-mono);
    font-size: 12px;
    line-height: 1.55;
    color: #bae6fd;
    overflow-x: auto;
    direction: ltr;
    text-align: left;
  }

  .shortcut-table-wrap {
    overflow-x: auto;
  }
  table.sc-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  table.sc-table th, table.sc-table td {
    padding: 9px 12px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.13);
    text-align: start;
  }
  table.sc-table th {
    font-size: 11.5px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-muted);
    background: rgba(255, 255, 255, 0.02);
  }

  .footer {
    text-align: center;
    padding: 20px 12px 8px;
    border-top: 1px solid var(--border);
    font-size: 12.5px;
    color: var(--text-muted);
  }

  @media (max-width: 780px) {
    .hero { padding: 20px 18px; }
    .nav-links { display: none; }
  }
</style>
</head>
<body>

<!-- Sticky Header -->
<header class="topbar">
  <div class="topbar-inner">
    <div class="brand-group">
      <span class="brand-dot"></span>
      <span class="brand-title i18n-en">Memory Graph · Visual Guide</span>
      <span class="brand-title i18n-ar">مستكشف الذاكرة · الدليل المرئي</span>
      <span id="docs-mode-badge" class="mode-badge">LIVE</span>
    </div>

    <nav class="nav-links" aria-label="Documentation Sections">
      <a class="nav-pill" href="#sec-arch">
        <span class="i18n-en">1. Architecture</span>
        <span class="i18n-ar">١. البنية</span>
      </a>
      <a class="nav-pill" href="#sec-hud">
        <span class="i18n-en">2. Top Bar Controls</span>
        <span class="i18n-ar">٢. شريط التحكم</span>
      </a>
      <a class="nav-pill" href="#sec-colors">
        <span class="i18n-en">3. Colors &amp; Shapes</span>
        <span class="i18n-ar">٣. الألوان والأشكال</span>
      </a>
      <a class="nav-pill" href="#sec-tasks">
        <span class="i18n-en">4. Open Tasks &amp; Entities</span>
        <span class="i18n-ar">٤. المهام والكيانات</span>
      </a>
      <a class="nav-pill" href="#sec-layouts">
        <span class="i18n-en">5. 8 Layouts &amp; Skins</span>
        <span class="i18n-ar">٥. التخطيطات والثيمات</span>
      </a>
      <a class="nav-pill" href="#sec-cli">
        <span class="i18n-en">6. CLI &amp; Shortcuts</span>
        <span class="i18n-ar">٦. الأوامر والاختصارات</span>
      </a>
    </nav>

    <div class="top-actions">
      <div class="lang-switch" role="group" aria-label="Language Switcher">
        <button id="btn-lang-en" type="button" class="lang-btn active">EN · English</button>
        <button id="btn-lang-ar" type="button" class="lang-btn">ع · العربية</button>
      </div>
      <a id="btn-back-explorer" class="btn-explorer" href="__EXPLORER_HREF__">
        <span class="i18n-en">← Back to Graph Explorer</span>
        <span class="i18n-ar">العودة إلى الشبكة التفاعلية ←</span>
      </a>
    </div>
  </div>
</header>

<main class="container">

  <!-- HERO -->
  <section class="hero">
    <div class="eyebrow">
      <span class="i18n-en">Local-First Multi-Agent Memory · Zero Cloud · Zero CDN</span>
      <span class="i18n-ar">ذاكرة محلية مشتركة لوكلاء البرمجة · بدون سحابة خارجية · خصوصية تامة</span>
    </div>
    <h1 class="i18n-en">Visual Guide to Your Shared Memory &amp; Knowledge Graph</h1>
    <h1 class="i18n-ar">الدليل المرئي الشامل لقصرك المعرفي وشبكة الجلسات المشتركة</h1>
    <p class="hero-lead i18n-en">
      <strong>multi-agent-mem</strong> connects <strong>Antigravity</strong> (App, IDE, CLI), <strong>OpenAI Codex</strong>, and <strong>Claude Code</strong> to one local semantic palace (<code>MemPalace</code> + <code>EmbeddingGemma-300M</code>) and renders every project, session, architectural decision, open task, and Temporal Knowledge Graph entity across <strong>64 interactive views</strong>.
    </p>
    <p class="hero-lead i18n-ar">
      يربط نظام <strong>multi-agent-mem</strong> بين <strong>Antigravity</strong> (التطبيق، المحرر، الطرفية) و<strong>OpenAI Codex</strong> و<strong>Claude Code</strong> داخل قصر ذاكرة دلالي محلي واحد (<code>MemPalace</code> + <code>EmbeddingGemma-300M</code>)، ويعرض جميع المشاريع والجلسات والقرارات المعمارية والمهام المفتوحة وكيانات الرسم المعرفي الزمني عبر <strong>٦٤ عرضاً بصرياً تفاعلياً</strong>.
    </p>

    <div class="kpi-grid">
      <div class="kpi-card">
        <span class="kpi-val">5 Stores → 1 Vault</span>
        <span class="kpi-lbl i18n-en">Read-Only &amp; Secret-Scrubbed</span>
        <span class="kpi-lbl i18n-ar">قراءة آمنة وتنقية تلقائية للأسرار</span>
        <span class="kpi-sub i18n-en">Ingests sessions without ever mutating native agent files; scrubs API keys &amp; tokens first.</span>
        <span class="kpi-sub i18n-ar">يقرأ سجلات الوكلاء دون المساس بملفاتها الأصلية، ويمسح المفاتيح والتوكنات قبل الفهرسة.</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-val">8 × 8 = 64 Views</span>
        <span class="kpi-lbl i18n-en">Skins × Spatial Layouts</span>
        <span class="kpi-lbl i18n-ar">٨ ثيمات بصرية × ٨ تخطيطات مكانية</span>
        <span class="kpi-sub i18n-en">Switch freely from 3D Nebula &amp; Solar Rings to true Velocity-Verlet Obsidian Second Brain.</span>
        <span class="kpi-sub i18n-ar">تنقّل فوراً بين الفضاء ثلاثي الأبعاد والمدارات الدائرية وشبكة Obsidian الفيزيائية الحقيقية.</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-val">1 Clean Header</span>
        <span class="kpi-lbl i18n-en">Single-Row Bar + Corner Dock</span>
        <span class="kpi-lbl i18n-ar">شريط علوي موحد وهادئ</span>
        <span class="kpi-sub i18n-en">Compact Skin, Layout &amp; Project menus, unified <code>👁 View ▾</code> popover, and bottom-right camera dock.</span>
        <span class="kpi-sub i18n-ar">قوائم مدمجة للثيم والتخطيط والمشاريع مع قائمة <code>👁 View ▾</code> الموحدة وأدوات الكاميرا في الزاوية.</span>
      </div>
      <div class="kpi-card">
        <span class="kpi-val">127.0.0.1 Only</span>
        <span class="kpi-lbl i18n-en">100% Local &amp; Offline-Ready</span>
        <span class="kpi-lbl i18n-ar">محلي ١٠٠٪ ويعمل بدون إنترنت</span>
        <span class="kpi-sub i18n-en">Loopback HTTP server + single-file HTML snapshots with zero external scripts or fonts.</span>
        <span class="kpi-sub i18n-ar">خادم محلي للقراءة فقط مع إمكانية تصدير ملف HTML مستقل تماماً يعمل بدون أي روابط خارجية.</span>
      </div>
    </div>
  </section>

  <!-- SECTION 1: VISUAL ARCHITECTURE PIPELINE -->
  <section id="sec-arch" class="section">
    <div class="sec-head">
      <div class="sec-title-wrap">
        <span class="sec-num">01</span>
        <h2 class="i18n-en">How Your Multi-Agent Memory Flows</h2>
        <h2 class="i18n-ar">كيف تتدفق الذاكرة بين وكلاء البرمجة والشبكة البصرية</h2>
      </div>
    </div>
    <p class="sec-desc i18n-en">
      Every session you run in Antigravity, Codex, or Claude Code follows a strict four-stage read-only pipeline into the interactive graph explorer.
    </p>
    <p class="sec-desc i18n-ar">
      كل جلسة برمجية تجريها في Antigravity أو Codex أو Claude Code تمر عبر مسار آمن من ٤ مراحل للقراءة فقط حتى تظهر داخل الشبكة التفاعلية.
    </p>

    <div class="card">
      <div class="diagram-stage">
        <svg viewBox="0 0 1120 250" role="img" aria-label="Multi-Agent Memory Architecture Flow">
          <defs>
            <linearGradient id="gStage1" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#111c38" />
              <stop offset="100%" stop-color="#0a1022" />
            </linearGradient>
            <linearGradient id="gArrow" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35" />
              <stop offset="100%" stop-color="#cba6f7" stop-opacity="0.9" />
            </linearGradient>
          </defs>

          <!-- Stage 1: 5 Agent Stores -->
          <rect x="14" y="22" width="236" height="206" rx="14" fill="url(#gStage1)" stroke="#38bdf8" stroke-opacity="0.45" />
          <text x="30" y="48" fill="#38bdf8" font-size="11" font-family="monospace" font-weight="700">STAGE 1 · READ-ONLY STORES</text>
          <rect x="28" y="62" width="208" height="40" rx="8" fill="#070d1c" stroke="#7aa2f7" stroke-opacity="0.4" />
          <circle cx="44" cy="82" r="5" fill="#38bdf8" />
          <text x="57" y="79" fill="#f1f5f9" font-size="12" font-weight="600">Antigravity (App / IDE / CLI)</text>
          <text x="57" y="94" fill="#94a3b8" font-size="10" font-family="monospace">brain/*.jsonl + summaries.db</text>

          <rect x="28" y="112" width="208" height="40" rx="8" fill="#070d1c" stroke="#8bd5ca" stroke-opacity="0.4" />
          <circle cx="44" cy="132" r="5" fill="#8bd5ca" />
          <text x="57" y="129" fill="#f1f5f9" font-size="12" font-weight="600">OpenAI Codex CLI</text>
          <text x="57" y="144" fill="#94a3b8" font-size="10" font-family="monospace">sessions/*.jsonl + .zst</text>

          <rect x="28" y="162" width="208" height="40" rx="8" fill="#070d1c" stroke="#f6c177" stroke-opacity="0.4" />
          <circle cx="44" cy="182" r="5" fill="#f6c177" />
          <text x="57" y="179" fill="#f1f5f9" font-size="12" font-weight="600">Claude Code</text>
          <text x="57" y="194" fill="#94a3b8" font-size="10" font-family="monospace">.claude/projects/*/*.jsonl</text>

          <!-- Connector 1 -> 2 -->
          <path d="M 254 125 L 292 125" stroke="url(#gArrow)" stroke-width="2.5" />
          <polygon points="292,120 302,125 292,130" fill="#cba6f7" />

          <!-- Stage 2: Archiver & Redactor -->
          <rect x="306" y="22" width="236" height="206" rx="14" fill="url(#gStage1)" stroke="#8bd5ca" stroke-opacity="0.48" />
          <text x="322" y="48" fill="#8bd5ca" font-size="11" font-family="monospace" font-weight="700">STAGE 2 · ARCHIVER &amp; VAULT</text>
          <rect x="320" y="64" width="208" height="44" rx="8" fill="#070d1c" stroke="#f28b82" stroke-opacity="0.42" />
          <text x="334" y="83" fill="#fecaca" font-size="12" font-weight="600">Secret &amp; Token Redactor</text>
          <text x="334" y="99" fill="#94a3b8" font-size="10">Scrubs keys, Bearer JWTs &amp; URLs</text>

          <rect x="320" y="118" width="208" height="44" rx="8" fill="#070d1c" stroke="#8bd5ca" stroke-opacity="0.42" />
          <text x="334" y="137" fill="#f1f5f9" font-size="12" font-weight="600">archive.sqlite + SHA-256</text>
          <text x="334" y="153" fill="#94a3b8" font-size="10">Crash-safe incremental tracking</text>

          <rect x="320" y="172" width="208" height="40" rx="8" fill="#070d1c" stroke="#94a3b8" stroke-opacity="0.32" />
          <text x="334" y="190" fill="#e2e8f0" font-size="11.5" font-weight="600">transcript.json + summary.json</text>
          <text x="334" y="204" fill="#94a3b8" font-size="10">Decisions · Outcomes · Open Tasks</text>

          <!-- Connector 2 -> 3 -->
          <path d="M 546 125 L 584 125" stroke="url(#gArrow)" stroke-width="2.5" />
          <polygon points="584,120 594,125 584,130" fill="#cba6f7" />

          <!-- Stage 3: MemPalace & Temporal KG -->
          <rect x="598" y="22" width="236" height="206" rx="14" fill="url(#gStage1)" stroke="#cba6f7" stroke-opacity="0.5" />
          <text x="614" y="48" fill="#cba6f7" font-size="11" font-family="monospace" font-weight="700">STAGE 3 · SEMANTIC PALACE</text>
          <rect x="612" y="64" width="208" height="68" rx="8" fill="#070d1c" stroke="#cba6f7" stroke-opacity="0.42" />
          <text x="626" y="85" fill="#f3e8ff" font-size="12.5" font-weight="700">MemPalace MCP (:8765)</text>
          <text x="626" y="103" fill="#cbd5e1" font-size="10.5">EmbeddingGemma-300M (ONNX)</text>
          <text x="626" y="120" fill="#94a3b8" font-size="10" font-family="monospace">rooms: sessions | decisions | handoff</text>

          <rect x="612" y="144" width="208" height="68" rx="8" fill="#070d1c" stroke="#fab387" stroke-opacity="0.45" />
          <text x="626" y="165" fill="#ffedd5" font-size="12.5" font-weight="700">Temporal Knowledge Graph</text>
          <text x="626" y="183" fill="#cbd5e1" font-size="10.5">ACTIVE vs EXPIRED facts + Tunnels</text>
          <text x="626" y="200" fill="#94a3b8" font-size="10" font-family="monospace">subject → predicate → entity</text>

          <!-- Connector 3 -> 4 -->
          <path d="M 838 125 L 876 125" stroke="url(#gArrow)" stroke-width="2.5" />
          <polygon points="876,120 886,125 876,130" fill="#cba6f7" />

          <!-- Stage 4: Graph Explorer -->
          <rect x="890" y="22" width="216" height="206" rx="14" fill="url(#gStage1)" stroke="#f6c177" stroke-opacity="0.55" />
          <text x="906" y="48" fill="#f6c177" font-size="11" font-family="monospace" font-weight="700">STAGE 4 · GRAPH (:8766)</text>
          <circle cx="955" cy="106" r="18" fill="#f28b82" fill-opacity="0.22" stroke="#f28b82" stroke-width="2" />
          <circle cx="955" cy="106" r="6" fill="#f28b82" />
          <line x1="955" y1="106" x2="1008" y2="82" stroke="#7aa2f7" stroke-opacity="0.7" stroke-width="1.6" />
          <line x1="955" y1="106" x2="1020" y2="118" stroke="#cba6f7" stroke-opacity="0.7" stroke-width="1.6" />
          <line x1="955" y1="106" x2="996" y2="144" stroke="#f6c177" stroke-opacity="0.8" stroke-width="1.6" />
          <circle cx="1008" cy="82" r="7" fill="#7aa2f7" />
          <circle cx="1020" cy="118" r="6" fill="#cba6f7" />
          <circle cx="996" cy="144" r="6" fill="#f6c177" />
          <circle cx="1052" cy="96" r="5" fill="#fab387" />
          <line x1="1008" y1="82" x2="1052" y2="96" stroke="#fab387" stroke-dasharray="3 3" />
          <text x="906" y="176" fill="#f1f5f9" font-size="12" font-weight="700">64 Live Interactive Views</text>
          <text x="906" y="194" fill="#cbd5e1" font-size="10.5">Hybrid Search · Backlog Triage</text>
          <text x="906" y="210" fill="#94a3b8" font-size="10">On-Demand Cited Turns + Copy Brief</text>
        </svg>
      </div>
    </div>
  </section>

  <!-- SECTION 2: STREAMLINED SINGLE-ROW HEADER & CORNER DOCK -->
  <section id="sec-hud" class="section">
    <div class="sec-head">
      <div class="sec-title-wrap">
        <span class="sec-num">02</span>
        <h2 class="i18n-en">Streamlined Workspace Layout (Single-Row Header + Corner Docks)</h2>
        <h2 class="i18n-ar">تخطيط مساحة العمل المبسّط (شريط علوي واحد + أدوات الزوايا)</h2>
      </div>
    </div>
    <p class="sec-desc i18n-en">
      The interface stays calm and spacious: a single top bar for choosing your independent <strong>Skin</strong>, <strong>Layout</strong>, <strong>Projects</strong>, <strong>Search</strong>, and <strong><code>👁 View ▾</code></strong> visibility popover—paired with a compact bottom-right camera dock.
    </p>
    <p class="sec-desc i18n-ar">
      صُممت الواجهة لتكون هادئة وواسعة دون ازدحام: شريط علوي واحد لاختيار <strong>الثيم</strong> و<strong>التخطيط</strong> و<strong>المشاريع</strong> و<strong>البحث</strong> وقائمة الإظهار الموحدة <strong><code>👁 View ▾</code></strong>، مع شريط كاميرا صغير في الزاوية السفلية.
    </p>

    <div class="hud-replica-wrap">
      <div class="hud-replica-bar" aria-label="Visual Replica of Single-Row Top Bar">
        <div class="mock-cluster c-nav">
          <span class="mock-btn">🎨 Nebula 3D ▾</span>
          <span class="mock-btn">📐 3D Force ▾</span>
          <span class="mock-btn">📁 All (6) ▾</span>
          <span class="mock-btn">⊞</span>
        </div>

        <span class="mock-search">🔎 Search EN / ع (/ or Ctrl+K) <strong>Hybrid ▾</strong></span>

        <div class="mock-cluster c-view" style="margin-left:auto">
          <span class="mock-btn">Entities: On</span>
          <span class="mock-btn">Open: On</span>
          <span class="mock-btn">👁 View ▾</span>
          <span class="mock-btn hi-amber">📋 Backlog <strong>74</strong></span>
          <span class="mock-btn">🕒 Recent</span>
          <span class="mock-btn">⚙ Studio</span>
          <span class="mock-btn hi-purple">📖 Docs</span>
        </div>
      </div>

      <div class="cluster-grid">
        <!-- Zone 1: Independent Skin, Layout & Project Menus -->
        <div class="cluster-card nav-border">
          <h3>
            <span class="i18n-en">1. Independent Selectors — Skin × Layout × Projects</span>
            <span class="i18n-ar">١. قوائم مستقلة — الثيم × التخطيط × المشاريع</span>
            <span class="kbd">8 × 8</span>
          </h3>
          <ul class="ctrl-list">
            <li>
              <div class="ctrl-head"><span>🎨 Skin ▾ &amp; 📐 Layout ▾ (100% Decoupled)</span></div>
              <span class="i18n-en"><strong>Skin</strong> controls visual aesthetics (backgrounds, glow, Obsidian matte canvas) while <strong>Layout</strong> controls spatial geometry &amp; physics—zero cross-style conflicts.</span>
              <span class="i18n-ar">يتحكم <strong>Skin</strong> بالمظهر البصري والألوان بينما يتحكم <strong>Layout</strong> بهندسة التوزيع والفيزياء باستقلالية تامة وبدون أي تعارض بين الثيمات.</span>
            </li>
            <li>
              <div class="ctrl-head"><span>📁 Projects ▾ &amp; ⊞ Optional Pill Bar</span></div>
              <span class="i18n-en">Click any project name in <code>📁 Projects ▾</code> to solo-focus it (or check boxes to multi-select). Click <code>⊞</code> anytime if you want to pin the full pill strip open.</span>
              <span class="i18n-ar">انقر اسم أي مشروع داخل <code>📁 Projects ▾</code> لعزله فوراً (أو حدد عدة مشاريع)، ويمكنك الضغط على <code>⊞</code> لإظهار شريط الأزرار الكامل متى شئت.</span>
            </li>
            <li>
              <div class="ctrl-head"><span>3 Obsidian Presets: 🌗 Classic · 🌌 Midnight · 🎨 Slate</span></div>
              <span class="i18n-en">When <code>8. Obsidian Graph</code> is active, switch in 1 click via the top-right bar between <strong>Classic Charcoal</strong> (default <code>#1b1c20</code> + micro-dot grid + Roles + 360° Halo), <strong>Midnight Cosmos</strong> (<code>#080a11</code> + MOC Dandelion Bouquets), and <strong>Slate Wings</strong> (<code>#14151b</code>).</span>
              <span class="i18n-ar">عند اختيار <code>8. Obsidian Graph</code> تتوفر ٣ أنماط أصلية بضغطة واحدة من الزاوية العلوية اليمنى: <strong>Classic</strong> الفحمي الافتراضي (<code>#1b1c20</code> مع شبكة النقاط والهالة المحيطية)، و<strong>Midnight</strong> الكوني (<code>#080a11</code>)، و<strong>Slate</strong> (<code>#14151b</code>).</span>
            </li>
          </ul>
        </div>

        <!-- Zone 2: Visibility Toggles, View Popover & Backlog -->
        <div class="cluster-card view-border">
          <h3>
            <span class="i18n-en">2. Visibility Toggles, <code>👁 View ▾</code> &amp; <code>📋 Backlog</code></span>
            <span class="i18n-ar">٢. أزرار الإظهار، قائمة <code>👁 View ▾</code> و<code>📋 Backlog</code></span>
            <span class="kbd">Visibility</span>
          </h3>
          <ul class="ctrl-list">
            <li>
              <div class="ctrl-head"><span>Entities · Open · Tags (2nd Brain)</span> <span class="kbd">E</span> <span class="kbd">O</span> <span class="kbd">G</span></div>
              <span class="i18n-en">1-click top-bar toggles: <code>Entities</code> hides/shows KG Entities; <code>Open</code> shows/hides yellow task-count badges on sessions (and task dots in <code>Second Brain</code>); <code>Tags: Off/On</code> (in <code>Second Brain</code>) defaults to <strong>Off</strong> (100% real vault data only) and toggles optional auto-extracted Concept Tags &amp; outer halo stubs.</span>
              <span class="i18n-ar">أزرار مباشرة بضغطة واحدة: <code>Entities</code> للكيانات المشتركة، و<code>Open</code> لشارات أرقام المهام الصفراء ونقاط المهام في <code>Second Brain</code>، و<code>Tags: Off/On</code> (يظهر في <code>Second Brain</code> ويكون <strong>Off</strong> افتراضياً لعرض البيانات الحقيقية ١٠٠٪ فقط، ويمكن تفعيله اختيارياً لإظهار الوسوم التلقائية والهالة المحيطية).</span>
            </li>
            <li>
              <div class="ctrl-head"><span>👁 View ▾ — Labels, Hop Focus &amp; Edge Layers</span> <span class="kbd">L</span></div>
              <span class="i18n-en">Cycle canvas text labels (<code>Auto → Minimal → Off → All</code>), isolate 1-hop/2-hop neighborhoods, fire a retrieval pulse, or toggle the 5 Edge Layers.</span>
              <span class="i18n-ar">تبديل كثافة العناوين النصية (بما فيها الإخفاء الكامل <code>Labels: Off</code>)، وعزل الجيران بمسافة خطوة أو خطوتين، والتحكم بطبقات الروابط الخمس.</span>
            </li>
            <li>
              <div class="ctrl-head"><span>📋 Backlog (Solo Open-Task Sessions)</span></div>
              <span class="i18n-en">Isolates only sessions with unfinished tasks, ensures <code>Open: On</code>, and opens the clickable left Backlog list with 1-click <code>📋 Brief</code> copy.</span>
              <span class="i18n-ar">يعزل الجلسات التي تحتوي على مهام متبقية فقط، ويضمن تفعيل <code>Open: On</code>، ويفتح قائمة المهام المقروءة جانبياً مع نسخ فوري لملخص الاستكمال.</span>
            </li>
          </ul>
        </div>

        <!-- Zone 3: Context-Aware Studio & Bottom-Right Camera Dock -->
        <div class="cluster-card tools-border">
          <h3>
            <span class="i18n-en">3. Context-Aware <code>⚙ Studio</code> &amp; Camera Dock</span>
            <span class="i18n-ar">٣. لوحة <code>⚙ Studio</code> الذكية وأدوات الكاميرا</span>
            <span class="kbd">Studio</span>
          </h3>
          <ul class="ctrl-list">
            <li>
              <div class="ctrl-head"><span>⚙ Studio &amp; 🎲 Rearrange (Zero Style Hijacking)</span> <span class="kbd">T</span> <span class="kbd">Shift+R</span></div>
              <span class="i18n-en">Shows only controls relevant to your active view (speed, spread, size, order, <code>📷 Save PNG</code>, plus force sliders when in Second Brain)—never switching you out of your chosen style.</span>
              <span class="i18n-ar">تعرض فقط الإعدادات الخاصة بالعرض الحالي (السرعة، التباعد، الترتيب، حفظ PNG، وفيزياء القوى) دون أن تنقلك قسراً إلى ثيم آخر.</span>
            </li>
            <li>
              <div class="ctrl-head"><span>Bottom-Right Camera Dock: 🖐 Pan · ✋ Move · 🎯 Fit · ⏸ · ↺</span></div>
              <span class="i18n-en">Compact corner controls to pan (<code>P</code>), drag whole project clusters (<code>M</code> / <code>Alt+Drag</code>), center the graph (<code>F</code>), pause motion, or reset view.</span>
              <span class="i18n-ar">شريط مصغّر في الزاوية السفلية لتحريك اللوحة (<code>P</code>)، سحب عناقيد المشاريع (<code>M</code>)، توسيط الشبكة (<code>F</code>)، إيقاف الحركة، أو إعادة الضبط.</span>
            </li>
            <li>
              <div class="ctrl-head"><span>Bottom-Left <code>📅 All dates</code> Date Range &amp; Dual Slider</span></div>
              <span class="i18n-en">Stays tucked into a compact status pill until clicked. Type or pick a <code>From</code> date (<code>YYYY-MM-DD</code>) to view everything beginning from that date onward, optionally set a <code>To</code> date, drag the dual-handle range slider, hit <code>7d</code>/<code>30d</code>/<code>90d</code>/<code>All</code> presets, or play progression with <code>▶</code>.</span>
              <span class="i18n-ar">يبقى مطوياً كشريط حالة أنيق حتى تنقر عليه. اكتب أو اختر تاريخ بداية <code>From</code> (<code>YYYY-MM-DD</code>) لعرض كل الذاكرة بدءاً من هذا التاريخ فصاعداً، أو حدّد تاريخ نهاية <code>To</code>، أو اسحب شريط النطاق المزدوج، أو استخدم اختصارات <code>7d</code>/<code>30d</code>/<code>90d</code>/<code>All</code> وزر التشغيل <code>▶</code>.</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </section>

  <!-- SECTION 3: VISUAL COLOR, SHAPE & EDGE DICTIONARY -->
  <section id="sec-colors" class="section">
    <div class="sec-head">
      <div class="sec-title-wrap">
        <span class="sec-num">03</span>
        <h2 class="i18n-en">Visual Color, Shape &amp; Link Dictionary</h2>
        <h2 class="i18n-ar">قاموس الألوان والأشكال وأنواع الروابط</h2>
      </div>
    </div>
    <p class="sec-desc i18n-en">
      Colors follow a contrast-calibrated, low-glare semantic palette (<code>&gt;= 5.4:1</code> contrast on dark backdrops) where every hue carries a consistent meaning—never random noise.
    </p>
    <p class="sec-desc i18n-ar">
      تعتمد الألوان على لوحة دلالية مريحة للعين وعالية التباين، حيث يحمل كل لون ورمز معنى وظيفياً ثابتاً يساعدك على قراءة الشبكة بنظرة واحدة.
    </p>

    <div class="card">
      <div class="role-grid">
        <!-- 1. Wing Hub -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <circle cx="17" cy="17" r="13" fill="#f28b82" fill-opacity="0.2" stroke="#f28b82" stroke-width="2" />
              <circle cx="17" cy="17" r="6.5" fill="#f28b82" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">Project / Wing Hub</span>
              <span class="i18n-ar">مركز المشروع (Wing Hub)</span>
              <span class="hex-tag">#f28b82</span>
            </div>
            <p class="role-desc i18n-en">Anchor hub for each mapped repository (e.g., <code>core_api</code>, <code>web_portal</code>, <code>memory</code>). <strong>Double-click</strong> to solo-dive into that project.</p>
            <p class="role-desc i18n-ar">العقدة المركزية لكل مشروع (مثل <code>core_api</code> أو <code>web_portal</code>). <strong>انقر مرتين</strong> عليها للدخول في عرض مركز للمشروع وحده.</p>
          </div>
        </div>

        <!-- 2. Session -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <circle cx="17" cy="17" r="10" fill="#7aa2f7" fill-opacity="0.24" />
              <circle cx="17" cy="17" r="6.5" fill="#7aa2f7" stroke="#e0f2fe" stroke-width="1.2" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">Coding Session</span>
              <span class="i18n-ar">جلسة برمجية (Session)</span>
              <span class="hex-tag">#7aa2f7</span>
            </div>
            <p class="role-desc i18n-en">A conversation imported from Antigravity, Codex, or Claude Code. Click to inspect summary, cited turns, and <code>📋 Copy Brief</code>.</p>
            <p class="role-desc i18n-ar">محادثة مؤرشفة من Antigravity أو Codex أو Claude Code؛ انقر عليها لقراءة الملخص والأدوار المقتبسة ونسخ ملخص الاستكمال.</p>
          </div>
        </div>

        <!-- 3. Decision / Handoff -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <polygon points="17,5 29,17 17,29 5,17" fill="#cba6f7" fill-opacity="0.28" stroke="#cba6f7" stroke-width="2" />
              <circle cx="17" cy="17" r="3.5" fill="#7dcfff" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">Decision &amp; Handoff</span>
              <span class="i18n-ar">قرار معماري وتسليم (Handoff)</span>
              <span class="hex-tag">#cba6f7 · #7dcfff</span>
            </div>
            <p class="role-desc i18n-en">Decisions (<code>#cba6f7</code>) and ringed MemPalace <code>Handoff</code> checkpoints (<code>#7dcfff</code>—pinned at the top of <code>🕒 Recent</code> &amp; given a dedicated <code>Handoff</code> row in Obsidian <code>GROUPS</code>).</p>
            <p class="role-desc i18n-ar">القرارات الموثّقة (<code>#cba6f7</code>) ونقاط التسليم <code>Handoff</code> ذات الحلقة السماوية (<code>#7dcfff</code>—مثبتة أعلى قائمة <code>🕒 Recent</code> ولها صف مستقل في مجموعات Obsidian).</p>
          </div>
        </div>

        <!-- 4. Completed Outcome -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <circle cx="17" cy="17" r="8.5" fill="#8bd5ca" fill-opacity="0.2" stroke="#8bd5ca" stroke-width="1.6" />
              <circle cx="17" cy="17" r="4.2" fill="#8bd5ca" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">Completed Outcome</span>
              <span class="i18n-ar">مُنجز مكتمل (Outcome)</span>
              <span class="hex-tag">#8bd5ca</span>
            </div>
            <p class="role-desc i18n-en">Verified deliverables extracted from a session summary—expanded as atomic leaf nodes in <code>Second Brain</code> mode.</p>
            <p class="role-desc i18n-ar">نتائج ومنجزات مؤكدة مستخرجة من ملخص الجلسة، وتظهر كأوراق ذرية متفرعة في تخطيط الدماغ الثاني <code>Second Brain</code>.</p>
          </div>
        </div>

        <!-- 5. Open Task -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <circle cx="17" cy="17" r="10" fill="#f6c177" fill-opacity="0.22" stroke="#f6c177" stroke-dasharray="3 2" stroke-width="1.8" />
              <circle cx="17" cy="17" r="4.8" fill="#f6c177" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">Open Task (Backlog Item)</span>
              <span class="i18n-ar">مهمة مفتوحة (Open Task)</span>
              <span class="hex-tag">#f6c177</span>
            </div>
            <p class="role-desc i18n-en">Unfinished follow-up item waiting to be completed. Spotlighted globally when you click <code>📋 Open Tasks</code>.</p>
            <p class="role-desc i18n-ar">خطوة متبقية أو مهمة قيد المتابعة لم تُحسم بعد؛ يتم إبرازها وتجميعها فور الضغط على زر <code>📋 Open Tasks</code>.</p>
          </div>
        </div>

        <!-- 6. KG Entity -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <polygon points="17,6 26.5,11.5 26.5,22.5 17,28 7.5,22.5 7.5,11.5" fill="#fab387" fill-opacity="0.22" stroke="#fab387" stroke-width="1.8" />
              <circle cx="17" cy="17" r="3.5" fill="#fab387" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">KG Entity (Tool / Concept)</span>
              <span class="i18n-ar">كيان معرفي مشترك (KG Entity)</span>
              <span class="hex-tag">#fab387</span>
            </div>
            <p class="role-desc i18n-en">Shared technologies &amp; services (<code>GitHub</code>, <code>GitNexus</code>, <code>SQLite</code>, <code>Docker</code>) linking sessions across projects. Toggle via <code>Entities: On/Off</code> (<code>E</code>).</p>
            <p class="role-desc i18n-ar">أدوات وتقنيات مشتركة (مثل <code>GitHub</code> و<code>GitNexus</code> و<code>SQLite</code>) تربط المشاريع ببعضها؛ يمكنك إخفاؤها أو إظهارها بزر <code>Entities</code> (<code>E</code>).</p>
          </div>
        </div>

        <!-- 7. Tag / Halo Stub -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <circle cx="17" cy="17" r="11" fill="none" stroke="#8c97b3" stroke-opacity="0.35" stroke-dasharray="2 3" />
              <circle cx="17" cy="17" r="3.6" fill="#8c97b3" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">Tag / Perimeter Halo Stub</span>
              <span class="i18n-ar">وسم / عقدة الهالة المحيطية</span>
              <span class="hex-tag">#8c97b3</span>
            </div>
            <p class="role-desc i18n-en">Optional auto-extracted keyword tags &amp; degree-0/1 stubs for extra <code>Second Brain</code> halo density. <strong>Off by default</strong> (100% real vault data); toggle anytime with <code>Tags: On/Off</code> (<code>G</code>).</p>
            <p class="role-desc i18n-ar">وسوم تلقائية اختيارية لإثراء الهالة المحيطية ٣٦٠° في <code>Second Brain</code>. <strong>مطفأة افتراضياً</strong> لعرض البيانات الحقيقية ١٠٠٪ فقط، ويمكن تفعيلها بزر <code>Tags: On/Off</code> (<code>G</code>).</p>
          </div>
        </div>

        <!-- 8. Obsidian Group By Lenses -->
        <div class="role-card">
          <div class="role-icon">
            <svg width="34" height="34" viewBox="0 0 34 34">
              <circle cx="12" cy="13" r="5" fill="#f28b82" />
              <circle cx="22" cy="13" r="5" fill="#7aa2f7" />
              <circle cx="12" cy="22" r="5" fill="#8bd5ca" />
              <circle cx="22" cy="22" r="5" fill="#cba6f7" />
            </svg>
          </div>
          <div class="role-body">
            <div class="role-title">
              <span class="i18n-en">4 Obsidian <code>Group By</code> Lenses</span>
              <span class="i18n-ar">٤ عدسات تلوين في Obsidian</span>
              <span class="hex-tag">Charcoal / Midnight</span>
            </div>
            <p class="role-desc i18n-en">In <code>8. Obsidian Graph</code>, recolor the entire brain live <strong>By Role</strong>, <strong>By Project</strong>, <strong>By AI Client</strong>, or <strong>By Status</strong>, and click any legend row to spotlight or <code>👁</code> hide it.</p>
            <p class="role-desc i18n-ar">داخل ثيم <code>8. Obsidian Graph</code> يمكنك إعادة تلوين الشبكة فوراً حسب <strong>الدور</strong> أو <strong>المشروع</strong> أو <strong>الوكيل</strong> أو <strong>الحالة</strong>، والنقر على أي مجموعة لعزلها أو إخفائها.</p>
          </div>
        </div>
      </div>

      <!-- 5 Edge Layers Visual Legend -->
      <div class="edge-grid">
        <div class="edge-card">
          <svg width="140" height="14" viewBox="0 0 140 14"><line x1="4" y1="7" x2="136" y2="7" stroke="#38bdf8" stroke-width="2" /></svg>
          <h4 class="i18n-en">1. Structure Links</h4>
          <h4 class="i18n-ar">١. روابط الهيكل (Structure)</h4>
          <p class="i18n-en">Connects each Project Wing Hub to its archived coding sessions.</p>
          <p class="i18n-ar">تربط مركز كل مشروع بجميع جلساته البرمجية المؤرشفة.</p>
        </div>
        <div class="edge-card">
          <svg width="140" height="14" viewBox="0 0 140 14"><line x1="4" y1="7" x2="136" y2="7" stroke="#cba6f7" stroke-width="2" /></svg>
          <h4 class="i18n-en">2. Decision &amp; Task Links</h4>
          <h4 class="i18n-ar">٢. روابط القرارات والمهام</h4>
          <p class="i18n-en">Connects a session to its extracted decisions, outcomes, and open tasks.</p>
          <p class="i18n-ar">تربط الجلسة بالقرارات المعمارية والمنجزات والمهام المستخرجة منها.</p>
        </div>
        <div class="edge-card">
          <svg width="140" height="14" viewBox="0 0 140 14">
            <line x1="4" y1="5" x2="66" y2="5" stroke="#fab387" stroke-width="2.2" />
            <line x1="74" y1="9" x2="136" y2="9" stroke="#94a3b8" stroke-width="1.6" stroke-dasharray="4 3" />
          </svg>
          <h4 class="i18n-en">3. Temporal KG (Active / Expired)</h4>
          <h4 class="i18n-ar">٣. الرسم المعرفي الزمني (KG)</h4>
          <p class="i18n-en">Solid lines = currently <code>ACTIVE</code> facts; dashed lines = historical <code>EXPIRED</code> facts.</p>
          <p class="i18n-ar">الخط المتصل = حقيقة نشطة حالياً؛ الخط المتقطع = حقيقة سابقة انتهت صلاحيتها زمنياً.</p>
        </div>
        <div class="edge-card">
          <svg width="140" height="14" viewBox="0 0 140 14"><line x1="4" y1="7" x2="136" y2="7" stroke="#f6c177" stroke-width="2.2" /></svg>
          <h4 class="i18n-en">4. Cross-Wing Tunnels</h4>
          <h4 class="i18n-ar">٤. الجسور العابرة للمشاريع</h4>
          <p class="i18n-en">Explicit MemPalace tunnels &amp; shared entities bridging two different projects.</p>
          <p class="i18n-ar">أنفاق وجسور معرفية تربط مشروعين مختلفين يشتركان في نفس التقنية أو التكامل.</p>
        </div>
        <div class="edge-card">
          <svg width="140" height="14" viewBox="0 0 140 14"><line x1="4" y1="7" x2="136" y2="7" stroke="#8bd5ca" stroke-width="1.8" stroke-dasharray="3 4" /></svg>
          <h4 class="i18n-en">5. Bilingual Semantic Links</h4>
          <h4 class="i18n-ar">٥. الروابط الدلالية الذكية</h4>
          <p class="i18n-en">Auto-computed Arabic + English TF-IDF similarity bridges between related sessions.</p>
          <p class="i18n-ar">روابط تشابه دلالي تلقائية (عربي + إنجليزي) تكشف الجلسات المتقاربة في الموضوع.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- SECTION 4: OPEN TASKS, YELLOW NUMBER BADGES & ENTITIES -->
  <section id="sec-tasks" class="section">
    <div class="sec-head">
      <div class="sec-title-wrap">
        <span class="sec-num">04</span>
        <h2 class="i18n-en">Understanding <code>📋 Open Tasks</code>, Yellow Number Badges &amp; <code>Entities</code></h2>
        <h2 class="i18n-ar">كيف يعمل زر <code>📋 Open Tasks</code> وشارات الأرقام الصفراء وعقد <code>Entities</code></h2>
      </div>
    </div>
    <p class="sec-desc i18n-en">
      Here is the exact difference between normal exploration mode and Open Tasks triage mode—including why entities like <code>GitHub</code> hide during task triage and when yellow count badges appear.
    </p>
    <p class="sec-desc i18n-ar">
      يوضّح هذا القسم الفرق البصري الدقيق بين وضع الاستكشاف العادي ووضع مراجعة المهام المفتوحة، ولماذا تختفي الكيانات مثل <code>GitHub</code> وتظهر الأرقام الصفراء عند تفعيل المهام.
    </p>

    <div class="compare-grid">
      <!-- Normal Mode -->
      <div class="compare-box">
        <div class="compare-hdr">
          <h3 class="i18n-en">A. Clean Overview (<code>Open: Off</code> vs <code>Open: On</code>)</h3>
          <h3 class="i18n-ar">أ. العرض الشامل (<code>Open: Off</code> مقابل <code>Open: On</code>)</h3>
          <span class="state-pill" style="color:#38bdf8;border-color:rgba(56,189,248,0.4)">Overview Mode</span>
        </div>
        <svg class="compare-svg" viewBox="0 0 420 155" aria-label="Normal Overview Diagram">
          <!-- Hub -->
          <line x1="120" y1="82" x2="210" y2="45" stroke="#38bdf8" stroke-opacity="0.55" stroke-width="1.8" />
          <line x1="120" y1="82" x2="215" y2="115" stroke="#38bdf8" stroke-opacity="0.55" stroke-width="1.8" />
          <line x1="210" y1="45" x2="318" y2="78" stroke="#fab387" stroke-opacity="0.5" stroke-dasharray="4 3" stroke-width="1.5" />
          <line x1="215" y1="115" x2="318" y2="78" stroke="#fab387" stroke-opacity="0.5" stroke-dasharray="4 3" stroke-width="1.5" />
          <circle cx="120" cy="82" r="18" fill="#f28b82" fill-opacity="0.2" stroke="#f28b82" stroke-width="2" />
          <circle cx="120" cy="82" r="7" fill="#f28b82" />
          <text x="120" y="114" text-anchor="middle" fill="#f1f5f9" font-size="11" font-family="monospace">core_api</text>
          <!-- Clean Sessions WITHOUT yellow numbers -->
          <circle cx="210" cy="45" r="9" fill="#7aa2f7" />
          <circle cx="215" cy="115" r="9" fill="#7aa2f7" />
          <!-- Shared Entity visible -->
          <polygon points="318,65 330,71.5 330,84.5 318,91 306,84.5 306,71.5" fill="#fab387" fill-opacity="0.25" stroke="#fab387" stroke-width="1.8" />
          <text x="318" y="106" text-anchor="middle" fill="#fed7aa" font-size="10.5" font-family="monospace">GitHub (Entity)</text>
        </svg>
        <ul class="bullet-check">
          <li class="i18n-en">✅ <strong>1-Click Deterministic <code>Open: On / Off</code> (<code>O</code>):</strong> When <code>Open: On</code>, every session with unfinished tasks consistently displays its yellow task-count badge across all 7 structured layouts and all 8 skins (including Obsidian), and <code>Second Brain</code> shows individual amber task leaves. Click <code>Open: Off</code> to hide 100% of badges &amp; task dots immediately.</li>
          <li class="i18n-ar">✅ <strong>تحكم ثابت بضغطة واحدة <code>Open: On / Off</code> (<code>O</code>):</strong> عند تفعيل <code>Open: On</code> تظهر شارة عدد المهام الصفراء بثبات بجانب كل جلسة لديها مهام مفتوحة في التخطيطات السبعة وجميع الثيمات (بما فيها Obsidian)، وتظهر نقاط المهام في <code>Second Brain</code>. وعند <code>Open: Off</code> تختفي جميع الأرقام والنقاط فوراً بدون بقايا.</li>
          <li class="i18n-en">✅ <strong>Independent <code>Entities: On / Off</code> (<code>E</code>):</strong> Shared entities like <code>GitHub</code> or <code>SQLite</code> bridge your projects—and can be hidden or restored anytime in 1 click directly from the top bar.</li>
          <li class="i18n-ar">✅ <strong>تحكم مستقل بـ <code>Entities: On / Off</code> (<code>E</code>):</strong> تظهر الكيانات المشتركة مثل <code>GitHub</code> لربط المشاريع ببعضها، ويمكن إخفاؤها أو إظهارها بضغطة واحدة من الشريط العلوي.</li>
        </ul>
      </div>

      <!-- Open Tasks Mode -->
      <div class="compare-box amber-focus">
        <div class="compare-hdr">
          <h3 class="i18n-en">B. Backlog Triage (<code>📋 Backlog</code> Solo Mode)</h3>
          <h3 class="i18n-ar">ب. وضع فرز المهام (<code>📋 Backlog</code>)</h3>
          <span class="state-pill" style="color:#fde68a;border-color:rgba(246,193,119,0.55);background:rgba(246,193,119,0.14)">#open=1</span>
        </div>
        <svg class="compare-svg" viewBox="0 0 420 155" aria-label="Open Tasks Mode Diagram">
          <!-- Mini backlog drawer on left -->
          <rect x="12" y="14" width="112" height="127" rx="8" fill="#0c1326" stroke="#f6c177" stroke-opacity="0.5" />
          <text x="20" y="31" fill="#fde68a" font-size="9.5" font-weight="700">📋 TASK BACKLOG</text>
          <rect x="18" y="40" width="100" height="26" rx="5" fill="#131c34" />
          <circle cx="26" cy="53" r="3" fill="#f6c177" />
          <text x="34" y="56" fill="#e2e8f0" font-size="8.5">Add rate limiter</text>
          <rect x="18" y="72" width="100" height="26" rx="5" fill="#131c34" />
          <circle cx="26" cy="85" r="3" fill="#f6c177" />
          <text x="34" y="88" fill="#e2e8f0" font-size="8.5">Verify webhook</text>

          <!-- Hub + Sessions WITH Yellow Count Badges + Task Leaves -->
          <line x1="186" y1="82" x2="268" y2="52" stroke="#38bdf8" stroke-opacity="0.65" stroke-width="1.8" />
          <line x1="268" y1="52" x2="348" y2="36" stroke="#f6c177" stroke-opacity="0.75" stroke-width="1.5" />
          <line x1="268" y1="52" x2="352" y2="68" stroke="#f6c177" stroke-opacity="0.75" stroke-width="1.5" />
          <circle cx="186" cy="82" r="16" fill="#f28b82" fill-opacity="0.22" stroke="#f28b82" stroke-width="2" />
          <circle cx="186" cy="82" r="6" fill="#f28b82" />
          <!-- Session with amber halo + yellow badge "2" -->
          <circle cx="268" cy="52" r="13" fill="none" stroke="#f59e0b" stroke-dasharray="3 2" stroke-width="1.6" />
          <circle cx="268" cy="52" r="8.5" fill="#7aa2f7" />
          <circle cx="278" cy="41" r="7.5" fill="#090d16" stroke="#f59e0b" stroke-width="1.4" />
          <text x="278" y="44.5" text-anchor="middle" fill="#fde68a" font-size="9.5" font-family="monospace" font-weight="700">2</text>
          <!-- Atomic open task leaves -->
          <circle cx="348" cy="36" r="5.5" fill="#f6c177" />
          <circle cx="352" cy="68" r="5.5" fill="#f6c177" />
          <text x="292" y="124" text-anchor="middle" fill="#94a3b8" font-size="10" font-family="monospace">Entities &amp; 0-task sessions hidden</text>
        </svg>
        <ul class="bullet-check">
          <li class="i18n-en">🎯 <strong>Strict Task Isolation:</strong> Hides <code>KG Entities</code> (<code>GitHub</code>, etc.), completed outcomes, and finished sessions so only sessions with pending tasks remain.</li>
          <li class="i18n-ar">🎯 <strong>عزل صارم للمهام المتبقية:</strong> يخفي عقد <code>Entities</code> والجلسات المنتهية تماماً، فلا يبقى أمامك سوى المشاريع والجلسات التي تحتوي على مهام مفتوحة.</li>
          <li class="i18n-en">🔢 <strong>Yellow Badges Show Task Count:</strong> The yellow number (<code>1</code>, <code>2</code>, <code>3</code>) on each session shows how many open tasks belong to that session—and clicking any task in the left drawer opens it with 1-click <code>📋 Copy Brief</code>!</li>
          <li class="i18n-ar">🔢 <strong>الأرقام الصفراء تعني عدد المهام:</strong> يوضح الرقم الأصفر (<code>1</code>، <code>2</code>، <code>3</code>) عدد المهام المفتوحة داخل كل جلسة، مع قائمة مهام جانبية تتيح القفز لأي مهمة ونسخ ملخصها عبر <code>📋 Copy Brief</code>.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- SECTION 5: 8 SPATIAL LAYOUTS & SKINS GALLERY -->
  <section id="sec-layouts" class="section">
    <div class="sec-head">
      <div class="sec-title-wrap">
        <span class="sec-num">05</span>
        <h2 class="i18n-en">Visual Gallery of All 8 Layouts &amp; Recommended Skins</h2>
        <h2 class="i18n-ar">المعرض البصري للتخطيطات الثمانية والثيمات المقترحة</h2>
      </div>
    </div>
    <p class="sec-desc i18n-en">
      Click <strong>Launch View</strong> on any card below to jump directly into the Graph Explorer with that exact layout and skin preset activated.
    </p>
    <p class="sec-desc i18n-ar">
      اضغط على زر <strong>افتح هذا العرض</strong> في أي بطاقة للانتقال مباشرة إلى الشبكة التفاعلية مع تفعيل ذلك التخطيط والثيم فوراً.
    </p>

    <div class="layout-grid">
      <!-- 1. Second Brain (Obsidian d3-force) -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <circle cx="120" cy="59" r="50" fill="none" stroke="#8c97b3" stroke-opacity="0.24" stroke-dasharray="2 4" />
          <!-- Dandelion 1 -->
          <circle cx="96" cy="56" r="7" fill="#f28b82" />
          <line x1="96" y1="56" x2="74" y2="38" stroke="#94a3b8" stroke-opacity="0.4" />
          <line x1="96" y1="56" x2="72" y2="66" stroke="#94a3b8" stroke-opacity="0.4" />
          <line x1="96" y1="56" x2="92" y2="84" stroke="#94a3b8" stroke-opacity="0.4" />
          <line x1="96" y1="56" x2="114" y2="36" stroke="#94a3b8" stroke-opacity="0.4" />
          <circle cx="74" cy="38" r="3.5" fill="#7aa2f7" />
          <circle cx="72" cy="66" r="3.5" fill="#8bd5ca" />
          <circle cx="92" cy="84" r="3.5" fill="#f6c177" />
          <circle cx="114" cy="36" r="3.5" fill="#cba6f7" />
          <!-- Dandelion 2 -->
          <circle cx="150" cy="62" r="6" fill="#f28b82" />
          <line x1="150" y1="62" x2="168" y2="44" stroke="#94a3b8" stroke-opacity="0.4" />
          <line x1="150" y1="62" x2="172" y2="74" stroke="#94a3b8" stroke-opacity="0.4" />
          <line x1="96" y1="56" x2="150" y2="62" stroke="#fab387" stroke-opacity="0.45" />
          <circle cx="168" cy="44" r="3.5" fill="#7aa2f7" />
          <circle cx="172" cy="74" r="3.5" fill="#8bd5ca" />
          <!-- Perimeter halo dots -->
          <circle cx="120" cy="9" r="2" fill="#8c97b3" /><circle cx="168" cy="42" r="2" fill="#8c97b3" />
          <circle cx="71" cy="72" r="2" fill="#8c97b3" /><circle cx="124" cy="108" r="2" fill="#8c97b3" />
        </svg>
        <h3>
          <span class="i18n-en">1. Second Brain (Obsidian)</span>
          <span class="i18n-ar">١. الدماغ الثاني (Obsidian)</span>
          <span class="kbd">dandelion</span>
        </h3>
        <p class="i18n-en">True Velocity-Verlet <code>d3-force</code> physics expanding every outcome, decision, task, and tag into organic MOC dandelions + 360° perimeter halo.</p>
        <p class="i18n-ar">محاكاة فيزيائية حقيقية توسّع جميع الجلسات والقرارات والمنجزات والمهام في عناقيد عضوية متوازنة مع هالة محيطية ٣٦٠° على طراز Obsidian.</p>
        <a class="try-link js-exp-link" data-hash="#skin=obsidian&amp;layout=dandelion" href="__EXPLORER_HREF__#skin=obsidian&amp;layout=dandelion">
          <span class="i18n-en">↗ Launch Obsidian View</span>
          <span class="i18n-ar">↗ افتح عرض Obsidian</span>
        </a>
      </div>

      <!-- 2. 3D Force -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <ellipse cx="120" cy="64" rx="78" ry="34" fill="none" stroke="#38bdf8" stroke-opacity="0.2" />
          <circle cx="86" cy="54" r="9" fill="#38bdf8" fill-opacity="0.3" stroke="#38bdf8" />
          <circle cx="156" cy="50" r="8" fill="#cba6f7" fill-opacity="0.3" stroke="#cba6f7" />
          <circle cx="124" cy="80" r="7" fill="#8bd5ca" fill-opacity="0.3" stroke="#8bd5ca" />
          <line x1="86" y1="54" x2="156" y2="50" stroke="#38bdf8" stroke-opacity="0.4" />
          <line x1="86" y1="54" x2="124" y2="80" stroke="#8bd5ca" stroke-opacity="0.4" />
          <circle cx="64" cy="36" r="4" fill="#7aa2f7" /><circle cx="104" cy="32" r="4" fill="#7aa2f7" />
          <circle cx="178" cy="34" r="4" fill="#cba6f7" /><circle cx="174" cy="70" r="4" fill="#f6c177" />
        </svg>
        <h3>
          <span class="i18n-en">2. 3D Force Constellation</span>
          <span class="i18n-ar">٢. الفضاء ثلاثي الأبعاد</span>
          <span class="kbd">force3d</span>
        </h3>
        <p class="i18n-en">Project-clustered 3D spatial cloud with perspective depth, synaptic light packets, and full mouse drag 3D camera orbit.</p>
        <p class="i18n-ar">سحابة مكانية ثلاثية الأبعاد مجمّعة حسب المشاريع مع عمق بصري ونبضات ضوئية ودوران حر للكاميرا في جميع الاتجاهات.</p>
        <a class="try-link js-exp-link" data-hash="#skin=nebula&amp;layout=force3d" href="__EXPLORER_HREF__#skin=nebula&amp;layout=force3d">
          <span class="i18n-en">↗ Launch 3D Nebula</span>
          <span class="i18n-ar">↗ افتح الفضاء ثلاثي الأبعاد</span>
        </a>
      </div>

      <!-- 3. Solar Rings -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <circle cx="120" cy="59" r="38" fill="none" stroke="#f6c177" stroke-opacity="0.28" stroke-dasharray="3 3" />
          <circle cx="82" cy="59" r="18" fill="none" stroke="#38bdf8" stroke-opacity="0.35" />
          <circle cx="82" cy="59" r="6" fill="#f28b82" />
          <circle cx="82" cy="41" r="3.2" fill="#7aa2f7" /><circle cx="100" cy="59" r="3.2" fill="#7aa2f7" />
          <circle cx="82" cy="77" r="3.2" fill="#7aa2f7" /><circle cx="64" cy="59" r="3.2" fill="#7aa2f7" />
          <circle cx="158" cy="59" r="16" fill="none" stroke="#8bd5ca" stroke-opacity="0.35" />
          <circle cx="158" cy="59" r="5.5" fill="#f28b82" />
          <circle cx="158" cy="43" r="3" fill="#8bd5ca" /><circle cx="174" cy="59" r="3" fill="#8bd5ca" /><circle cx="158" cy="75" r="3" fill="#8bd5ca" />
        </svg>
        <h3>
          <span class="i18n-en">3. Solar Rings (360° Orbital)</span>
          <span class="i18n-ar">٣. المدارات الشمسية ٣٦٠°</span>
          <span class="kbd">orbital</span>
        </h3>
        <p class="i18n-en">Distributes sessions evenly around full 360° planetary rings around every Project Wing Hub so counts &amp; density are crystal clear.</p>
        <p class="i18n-ar">يوزع الجلسات بالتساوي ٣٦٠° حول مركز كل مشروع في مدارات دائرية متناسقة تمنع التكدس في جانب واحد.</p>
        <a class="try-link js-exp-link" data-hash="#skin=astrolabe&amp;layout=orbital" href="__EXPLORER_HREF__#skin=astrolabe&amp;layout=orbital">
          <span class="i18n-en">↗ Launch Solar Rings</span>
          <span class="i18n-ar">↗ افتح المدارات الدائرية</span>
        </a>
      </div>

      <!-- 4. Dendrite Web -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <path d="M 120 59 Q 92 42 64 26 M 92 42 Q 78 55 58 58 M 120 59 Q 152 44 182 28 M 152 44 Q 168 58 188 64 M 120 59 Q 118 84 96 100 M 120 59 Q 136 84 158 98" fill="none" stroke="#38bdf8" stroke-width="2" stroke-opacity="0.65" />
          <circle cx="120" cy="59" r="9" fill="#f28b82" />
          <circle cx="64" cy="26" r="3.5" fill="#8bd5ca" /><circle cx="58" cy="58" r="3.5" fill="#7aa2f7" />
          <circle cx="182" cy="28" r="3.5" fill="#cba6f7" /><circle cx="188" cy="64" r="3.5" fill="#f6c177" />
          <circle cx="96" cy="100" r="3.5" fill="#7aa2f7" /><circle cx="158" cy="98" r="3.5" fill="#8bd5ca" />
        </svg>
        <h3>
          <span class="i18n-en">4. Neural Dendrite Web</span>
          <span class="i18n-ar">٤. التفرعات العصبية الحية</span>
          <span class="kbd">dendrites</span>
        </h3>
        <p class="i18n-en">Organic multipolar neuron somas growing tapering outward dendrite branches and glowing synaptic spines.</p>
        <p class="i18n-ar">خلايا عصبية حيوية تتفرع منها شجيرات وتشابكات عصبية مضيئة تمثل الجلسات والقرارات المنبثقة من كل مشروع.</p>
        <a class="try-link js-exp-link" data-hash="#skin=dendrites&amp;layout=dendrites" href="__EXPLORER_HREF__#skin=dendrites&amp;layout=dendrites">
          <span class="i18n-en">↗ Launch Neural Dendrites</span>
          <span class="i18n-ar">↗ افتح التفرعات العصبية</span>
        </a>
      </div>

      <!-- 5. Palace Tree -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <rect x="98" y="14" width="44" height="14" rx="4" fill="#f28b82" fill-opacity="0.3" stroke="#f28b82" />
          <path d="M 120 28 L 120 44 M 60 44 L 180 44 M 60 44 L 60 56 M 120 44 L 120 56 M 180 44 L 180 56" stroke="#38bdf8" stroke-opacity="0.5" fill="none" />
          <circle cx="60" cy="62" r="6" fill="#7aa2f7" /><circle cx="120" cy="62" r="6" fill="#7aa2f7" /><circle cx="180" cy="62" r="6" fill="#7aa2f7" />
          <line x1="60" y1="68" x2="48" y2="92" stroke="#cba6f7" stroke-opacity="0.5" /><line x1="60" y1="68" x2="72" y2="92" stroke="#8bd5ca" stroke-opacity="0.5" />
          <circle cx="48" cy="95" r="4" fill="#cba6f7" /><circle cx="72" cy="95" r="4" fill="#8bd5ca" />
          <line x1="120" y1="68" x2="120" y2="92" stroke="#f6c177" stroke-opacity="0.6" /><circle cx="120" cy="95" r="4" fill="#f6c177" />
        </svg>
        <h3>
          <span class="i18n-en">5. Palace Hierarchy Tree</span>
          <span class="i18n-ar">٥. الشجرة الهرمية للقصر</span>
          <span class="kbd">tree</span>
        </h3>
        <p class="i18n-en">Clean top-down architectural hierarchy: <code>Project Wings → Coding Sessions → Decisions &amp; Entities</code>.</p>
        <p class="i18n-ar">تخطيط هرمي منظم من الأعلى للأسفل: <code>المشاريع ← الجلسات البرمجية ← القرارات والكيانات</code>.</p>
        <a class="try-link js-exp-link" data-hash="#skin=blueprint&amp;layout=tree" href="__EXPLORER_HREF__#skin=blueprint&amp;layout=tree">
          <span class="i18n-en">↗ Launch Blueprint Tree</span>
          <span class="i18n-ar">↗ افتح الشجرة الهندسية</span>
        </a>
      </div>

      <!-- 6. Chronological Timeline -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <line x1="24" y1="34" x2="216" y2="34" stroke="#94a3b8" stroke-opacity="0.25" />
          <line x1="24" y1="62" x2="216" y2="62" stroke="#94a3b8" stroke-opacity="0.25" />
          <line x1="24" y1="90" x2="216" y2="90" stroke="#94a3b8" stroke-opacity="0.25" />
          <circle cx="36" cy="34" r="5.5" fill="#f28b82" /><circle cx="84" cy="34" r="5" fill="#7aa2f7" /><circle cx="146" cy="34" r="5" fill="#7aa2f7" /><circle cx="196" cy="34" r="5" fill="#8bd5ca" />
          <circle cx="36" cy="62" r="5.5" fill="#f28b82" /><circle cx="112" cy="62" r="5" fill="#7aa2f7" /><circle cx="174" cy="62" r="5" fill="#cba6f7" />
          <circle cx="36" cy="90" r="5.5" fill="#f28b82" /><circle cx="68" cy="90" r="5" fill="#7aa2f7" /><circle cx="158" cy="90" r="5" fill="#f6c177" />
        </svg>
        <h3>
          <span class="i18n-en">6. Project Swimlane Timeline</span>
          <span class="i18n-ar">٦. الخط الزمني للمشاريع</span>
          <span class="kbd">timeline</span>
        </h3>
        <p class="i18n-en">Horizontal project swimlanes ordered strictly by date—pair with the bottom <code>From</code> / <code>To</code> date filter, dual-handle slider, or <code>▶</code> playback to slice and replay project history.</p>
        <p class="i18n-ar">مسارات أفقية مرتبة زمنياً لكل مشروع؛ استخدم فلتر التاريخ <code>From</code> / <code>To</code> أو شريط النطاق المزدوج وزر التشغيل <code>▶</code> بالأسفل لتصفية واستعراض تطور العمل يوماً بيوم.</p>
        <a class="try-link js-exp-link" data-hash="#skin=supermemory&amp;layout=timeline" href="__EXPLORER_HREF__#skin=supermemory&amp;layout=timeline">
          <span class="i18n-en">↗ Launch Timeline</span>
          <span class="i18n-ar">↗ افتح الخط الزمني</span>
        </a>
      </div>

      <!-- 7. Radial Ego -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <circle cx="120" cy="59" r="24" fill="none" stroke="#38bdf8" stroke-opacity="0.4" />
          <circle cx="120" cy="59" r="46" fill="none" stroke="#cba6f7" stroke-opacity="0.25" stroke-dasharray="3 3" />
          <circle cx="120" cy="59" r="8" fill="#38bdf8" />
          <circle cx="144" cy="59" r="4.5" fill="#7aa2f7" /><circle cx="104" cy="41" r="4.5" fill="#cba6f7" /><circle cx="106" cy="78" r="4.5" fill="#8bd5ca" />
          <circle cx="164" cy="43" r="3.5" fill="#fab387" /><circle cx="75" cy="52" r="3.5" fill="#f6c177" /><circle cx="136" cy="102" r="3.5" fill="#7aa2f7" />
        </svg>
        <h3>
          <span class="i18n-en">7. Radial Ego Focus</span>
          <span class="i18n-ar">٧. التركيز الشعاعي (Ego)</span>
          <span class="kbd">radial</span>
        </h3>
        <p class="i18n-en">Places your selected node at dead-center with concentric <code>1-hop</code>, <code>2-hop</code>, and outer rings around it (or click <code>Center Radial</code> in the inspector).</p>
        <p class="i18n-ar">يضع العقدة المختارة في المركز تماماً ويرتب علاقاتها المباشرة وغير المباشرة في حلقات متحدة المركز حولها.</p>
        <a class="try-link js-exp-link" data-hash="#skin=cyber&amp;layout=radial" href="__EXPLORER_HREF__#skin=cyber&amp;layout=radial">
          <span class="i18n-en">↗ Launch Radial Ego</span>
          <span class="i18n-ar">↗ افتح التركيز الشعاعي</span>
        </a>
      </div>

      <!-- 8. Temporal KG Triples -->
      <div class="layout-card">
        <svg class="layout-preview" viewBox="0 0 240 118">
          <line x1="72" y1="59" x2="168" y2="38" stroke="#fab387" stroke-width="2" />
          <line x1="72" y1="59" x2="168" y2="82" stroke="#94a3b8" stroke-width="1.6" stroke-dasharray="4 3" />
          <circle cx="72" cy="59" r="10" fill="#f28b82" />
          <polygon points="168,28 177,33 177,43 168,48 159,43 159,33" fill="#fab387" />
          <polygon points="168,72 177,77 177,87 168,92 159,87 159,77" fill="#64748b" />
          <text x="120" y="39" text-anchor="middle" fill="#fde68a" font-size="8.5" font-family="monospace">uses (ACTIVE)</text>
          <text x="120" y="84" text-anchor="middle" fill="#94a3b8" font-size="8.5" font-family="monospace">replaced (EXPIRED)</text>
        </svg>
        <h3>
          <span class="i18n-en">8. Temporal KG Triples</span>
          <span class="i18n-ar">٨. شبكة الحقائق الزمنية (KG)</span>
          <span class="kbd">kg</span>
        </h3>
        <p class="i18n-en">Dedicated entity-predicate view contrasting currently <code>ACTIVE</code> architectural facts against superseded <code>EXPIRED</code> facts.</p>
        <p class="i18n-ar">عرض مخصص لكيانات الرسم المعرفي الزمني يميز بوضوح بين الحقائق التقنية المعتمدة حالياً والحقائق التاريخية المستبدلة.</p>
        <a class="try-link js-exp-link" data-hash="#skin=brain&amp;layout=kg" href="__EXPLORER_HREF__#skin=brain&amp;layout=kg">
          <span class="i18n-en">↗ Launch KG Triples</span>
          <span class="i18n-ar">↗ افتح شبكة الحقائق الزمنية</span>
        </a>
      </div>
    </div>
  </section>

  <!-- SECTION 6: DAILY CLI RECIPES & KEYBOARD SHORTCUTS -->
  <section id="sec-cli" class="section">
    <div class="sec-head">
      <div class="sec-title-wrap">
        <span class="sec-num">06</span>
        <h2 class="i18n-en">Daily CLI Commands &amp; Keyboard Shortcuts</h2>
        <h2 class="i18n-ar">الأوامر اليومية السريعة واختصارات لوحة المفاتيح</h2>
      </div>
    </div>

    <div class="cli-grid">
      <div class="cmd-card">
        <div class="cmd-card-top">
          <h4 class="i18n-en">1. Launch Live Graph Explorer (<code>:8766</code>)</h4>
          <h4 class="i18n-ar">١. تشغيل مستكشف الشبكة الحي (<code>:8766</code>)</h4>
          <button type="button" class="copy-btn" data-copy=".\.venv\Scripts\python.exe .\archive\session_archive.py serve-graph --port 8766">Copy</button>
        </div>
        <pre class="cmd-pre">.\.venv\Scripts\python.exe .\archive\session_archive.py serve-graph --port 8766</pre>
      </div>

      <div class="cmd-card">
        <div class="cmd-card-top">
          <h4 class="i18n-en">2. Auto-Sync + Summarize (Priority: <code>agy</code> Hydrogen → Gemini API)</h4>
          <h4 class="i18n-ar">٢. المزامنة والتلخيص التلقائي (أولوية <code>agy</code> Hydrogen ثم Gemini API)</h4>
          <button type="button" class="copy-btn" data-copy=".\Sync-Memory.cmd&#10;# Or via CLI:&#10;.\.venv\Scripts\python.exe .\archive\session_archive.py sync --scan-stores --per-project 3 --summarizer auto --agy-model gemini-4-hydrogen-medium --gemini-model gemini-flash-lite-latest --export-graph">Copy</button>
        </div>
        <pre class="cmd-pre">.\Sync-Memory.cmd
# Or via CLI:
.\.venv\Scripts\python.exe .\archive\session_archive.py sync --scan-stores --per-project 3 --summarizer auto --agy-model gemini-4-hydrogen-medium --gemini-model gemini-flash-lite-latest --export-graph</pre>
      </div>

      <div class="cmd-card">
        <div class="cmd-card-top">
          <h4 class="i18n-en">3. Export Offline Self-Contained HTML (+ Docs)</h4>
          <h4 class="i18n-ar">٣. تصدير نسخة HTML مستقلة تعمل بدون خادم</h4>
          <button type="button" class="copy-btn" data-copy=".\.venv\Scripts\python.exe .\archive\session_archive.py export-graph --output .\archive\graph.html --skin obsidian --layout dandelion">Copy</button>
        </div>
        <pre class="cmd-pre">.\.venv\Scripts\python.exe .\archive\session_archive.py export-graph --output .\archive\graph.html --skin obsidian --layout dandelion</pre>
      </div>
    </div>

    <div class="card shortcut-table-wrap">
      <table class="sc-table">
        <thead>
          <tr>
            <th>
              <span class="i18n-en">Shortcut / Gesture</span>
              <span class="i18n-ar">الاختصار / الحركة</span>
            </th>
            <th>
              <span class="i18n-en">Control</span>
              <span class="i18n-ar">الأداة</span>
            </th>
            <th>
              <span class="i18n-en">What It Does</span>
              <span class="i18n-ar">الوظيفة</span>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><span class="kbd">/</span> &nbsp; <span class="kbd">Ctrl + K</span></td>
            <td><code>Search</code></td>
            <td>
              <span class="i18n-en">Focus instant bilingual search dropdown (<code>Hybrid</code>, <code>Local</code>, <code>Semantic</code>).</span>
              <span class="i18n-ar">فتح البحث الفوري ثنائي اللغة (الهجين، المحلي، أو الدلالي).</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">E</span></td>
            <td><code>Entities: On/Off</code></td>
            <td>
              <span class="i18n-en">Hide or show shared Knowledge Graph Entity nodes (<code>GitHub</code>, <code>GitNexus</code>, <code>SQLite</code>, etc.).</span>
              <span class="i18n-ar">إخفاء أو إظهار عقد الكيانات التقنية المشتركة فوراً.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">O</span></td>
            <td><code>Open: On/Off</code></td>
            <td>
              <span class="i18n-en">Show or hide all yellow Open Task count badges on sessions (and individual task dots in Second Brain).</span>
              <span class="i18n-ar">إظهار أو إخفاء جميع شارات أرقام المهام المفتوحة على الجلسات ونقاط المهام في Second Brain.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">G</span></td>
            <td><code>Tags: Off/On</code></td>
            <td>
              <span class="i18n-en">In <code>Second Brain</code>: switch between <strong>100% real vault data</strong> (default <code>Tags: Off</code>) and dense auto-extracted Concept Tags + outer halo (<code>Tags: On</code>).</span>
              <span class="i18n-ar">في تخطيط <code>Second Brain</code>: التبديل بين <strong>البيانات الحقيقية ١٠٠٪ فقط</strong> (الوضع الافتراضي <code>Tags: Off</code>) وبين عرض الوسوم التلقائية والهالة المحيطية الكثيفة (<code>Tags: On</code>).</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">L</span></td>
            <td><code>Labels</code></td>
            <td>
              <span class="i18n-en">Cycle canvas text labels: <code>Auto → Minimal → Off (0 labels) → All</code>.</span>
              <span class="i18n-ar">تبديل كثافة العناوين النصية بين التلقائي والمختصر والإخفاء الكامل والكل.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">R</span></td>
            <td><code>🕒 Recent</code></td>
            <td>
              <span class="i18n-en">Open or close the chronological sessions drawer (with <code>⚡ Latest</code> jump).</span>
              <span class="i18n-ar">فتح أو إغلاق قائمة الجلسات المرتبة زمنياً مع القفز لأحدث جلسة.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">T</span> &nbsp; <span class="kbd">Shift + R</span></td>
            <td><code>⚙ Studio / 🎲</code></td>
            <td>
              <span class="i18n-en"><code>T</code> opens Studio Tuning &amp; Obsidian Force physics; <code>Shift+R</code> shuffles arrangement seed live.</span>
              <span class="i18n-ar"><code>T</code> لفتح إعدادات السرعة والفيزياء، و<code>Shift+R</code> لإعادة رصّ الشكل فوراً.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">P</span> &nbsp; <span class="kbd">Space + Drag</span></td>
            <td><code>🖐 Pan</code></td>
            <td>
              <span class="i18n-en">Toggle Pan mode (or hold <code>Space</code> while dragging anywhere on the background).</span>
              <span class="i18n-ar">تفعيل وضع تحريك اللوحة (أو استمر بالضغط على <code>Space</code> مع السحب بالماوس).</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">M</span> &nbsp; <span class="kbd">Alt + Drag</span></td>
            <td><code>✋ Move</code></td>
            <td>
              <span class="i18n-en">Drag an entire Project Wing cluster together, or drag &amp; pin individual nodes.</span>
              <span class="i18n-ar">نقل عنقود مشروع كامل معاً، أو سحب وتثبيت أي عقدة منفردة.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">F</span></td>
            <td><code>🎯 Fit</code></td>
            <td>
              <span class="i18n-en">Auto-center and fit all currently visible nodes inside the viewport.</span>
              <span class="i18n-ar">توسيط وملاءمة جميع العقد المرئية داخل الشاشة تلقائياً.</span>
            </td>
          </tr>
          <tr>
            <td><span class="kbd">Double-Click Hub</span> &nbsp; <span class="kbd">Esc</span></td>
            <td><code>Solo Dive</code></td>
            <td>
              <span class="i18n-en">Double-click a Project Wing Hub to solo-isolate it; press <code>Esc</code> to exit back out.</span>
              <span class="i18n-ar">نقر مزدوج على مركز المشروع لعزله وحده، و<code>Esc</code> للعودة للعرض الكامل.</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <footer class="footer">
    <span class="i18n-en">multi-agent-mem · 100% Local-First Semantic Memory &amp; Zero-CDN Visual Graph Explorer</span>
    <span class="i18n-ar">multi-agent-mem · ذاكرة دلالية محلية ١٠٠٪ ومستكشف بصري تفاعلي بدون أي مكتبات سحابية خارجية</span>
  </footer>

</main>

<script id="docs-boot" type="application/json">__BOOT_JSON__</script>
<script>
(() => {
  'use strict';
  const BOOT = JSON.parse(document.getElementById('docs-boot').textContent || '{}');
  const STORAGE_KEY = 'memory_graph_docs_lang';
  const btnEn = document.getElementById('btn-lang-en');
  const btnAr = document.getElementById('btn-lang-ar');
  const modeBadge = document.getElementById('docs-mode-badge');
  const backBtn = document.getElementById('btn-back-explorer');

  if (modeBadge) {
    modeBadge.textContent = BOOT.mode === 'offline' ? 'OFFLINE SNAPSHOT' : 'LIVE · 127.0.0.1';
  }
  const baseHref = BOOT.explorerHref || '/';
  if (backBtn) backBtn.setAttribute('href', baseHref);

  document.querySelectorAll('.js-exp-link').forEach((el) => {
    const h = el.getAttribute('data-hash') || '';
    el.setAttribute('href', baseHref + h);
  });

  function applyLang(lang, persist = true) {
    const next = lang === 'ar' ? 'ar' : 'en';
    document.documentElement.setAttribute('lang', next);
    document.documentElement.setAttribute('dir', next === 'ar' ? 'rtl' : 'ltr');
    if (btnEn) btnEn.classList.toggle('active', next === 'en');
    if (btnAr) btnAr.classList.toggle('active', next === 'ar');
    if (persist) {
      try { localStorage.setItem(STORAGE_KEY, next); } catch (_) {}
    }
  }

  function detectInitialLang() {
    const params = new URLSearchParams(window.location.search);
    const qLang = (params.get('lang') || '').toLowerCase();
    if (qLang === 'ar' || qLang === 'en') return qLang;
    if (window.location.hash.includes('lang=ar')) return 'ar';
    if (window.location.hash.includes('lang=en')) return 'en';
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved === 'ar' || saved === 'en') return saved;
    } catch (_) {}
    return BOOT.defaultLang === 'ar' ? 'ar' : 'en';
  }

  if (btnEn) btnEn.addEventListener('click', () => applyLang('en', true));
  if (btnAr) btnAr.addEventListener('click', () => applyLang('ar', true));

  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const raw = btn.getAttribute('data-copy') || '';
      const isAr = document.documentElement.getAttribute('lang') === 'ar';
      try {
        await navigator.clipboard.writeText(raw);
        btn.textContent = isAr ? '✓ تم النسخ' : '✓ Copied';
      } catch (_) {
        btn.textContent = isAr ? '✓ جاهز' : '✓ Ready';
      }
      setTimeout(() => { btn.textContent = 'Copy'; }, 1600);
    });
  });

  applyLang(detectInitialLang(), false);
})();
</script>
</body>
</html>
"""
