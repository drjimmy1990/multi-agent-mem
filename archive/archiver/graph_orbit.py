"""Memory Orbit: a self-contained, read-only orbital view of the memory graph.

Kept deliberately separate from ``graph_ui.py`` (the Explorer): its own template, state and
localStorage key, so changes here cannot collide with the Explorer's skins and layouts.

Projects orbit a small brain on tilted elliptical rings, each trailing its real sessions,
decisions and handoffs; concepts sit on the outer rings. Every dot drawn is a real node.
"""
from __future__ import annotations

from typing import Any

from .graph_ui import _safe_embed_json

_ORBIT_KINDS = ("wing", "session", "decision", "handoff", "entity")
_DATA_MARKER = "__ORBIT_DATA__"
_BOOT_MARKER = "__ORBIT_BOOT__"


def build_orbit_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Trim a ``build_graph_payload`` result to the fields the Orbit view draws (no transcripts, no summaries)."""
    nodes: list[dict[str, Any]] = []
    kept: set[str] = set()
    for n in payload.get("nodes") or []:
        kind = n.get("kind")
        if kind not in _ORBIT_KINDS or not n.get("id"):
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
    edges = [
        {"s": e["source"], "t": e["target"], "r": e.get("relation") or ""}
        for e in payload.get("edges") or []
        if e.get("source") in kept and e.get("target") in kept
    ]
    return {"generated_at": payload.get("generated_at"), "nodes": nodes, "edges": edges}


def render_orbit_html(payload: dict[str, Any], *, mode: str = "live", explorer_href: str = "/") -> str:
    """Render the Orbit page for a ``build_graph_payload`` result."""
    boot = {"mode": mode, "explorerHref": explorer_href or "/"}
    for marker in (_DATA_MARKER, _BOOT_MARKER):
        if _ORBIT_TEMPLATE.count(marker) != 1:
            raise RuntimeError(f"Orbit template must contain {marker} exactly once")
    return _ORBIT_TEMPLATE.replace(_BOOT_MARKER, _safe_embed_json(boot)).replace(
        _DATA_MARKER, _safe_embed_json(build_orbit_payload(payload))
    )


_ORBIT_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Memory Orbit</title>
<style>
:root{
  --bg:#060708; --ink:#f3f4f6; --muted:#9a9ea6; --faint:#62666d;
  --lime:#c4ec4a; --glass:rgba(16,17,20,.62); --stroke:rgba(255,255,255,.08);
  --font:"Plus Jakarta Sans","Geist","Inter","Segoe UI Variable Display","Segoe UI",system-ui,-apple-system,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:var(--bg);color:var(--ink);font-family:var(--font);overflow:hidden;-webkit-font-smoothing:antialiased}
canvas{position:fixed;inset:0;width:100vw;height:100vh;display:block}
#fg{cursor:grab;touch-action:none}
#fg.is-drag{cursor:grabbing}
#fg.is-hit{cursor:pointer}
.hero{position:fixed;left:clamp(28px,4.2vw,72px);top:50%;transform:translateY(-55%);z-index:3;pointer-events:none;transition:opacity .5s ease,transform .5s ease}
.hero.is-off{opacity:0;transform:translateY(-55%) translateX(-24px)}
.hero h1{font-weight:800;font-size:clamp(46px,6.1vw,110px);line-height:.9;letter-spacing:-.045em}
.hero p{margin-top:26px;max-width:31ch;color:var(--muted);font-size:clamp(14px,1.18vw,19px);line-height:1.5;font-weight:450}
.eyebrow{display:inline-flex;align-items:center;gap:8px;margin-bottom:22px;padding:6px 12px 6px 9px;border:1px solid var(--stroke);border-radius:999px;background:rgba(255,255,255,.03);color:#c9ccd1;font-size:12.5px;font-weight:600}
.eyebrow i{width:7px;height:7px;border-radius:50%;background:var(--lime);box-shadow:0 0 0 3px rgba(196,236,74,.16)}
.hud{position:fixed;top:18px;right:18px;z-index:4;display:flex;flex-wrap:wrap;gap:4px;padding:5px;border:1px solid var(--stroke);border-radius:999px;background:var(--glass);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px)}
.hud button,.hud a{font:600 12px/1 var(--font);color:#b9bdc4;background:transparent;border:0;border-radius:999px;padding:8px 12px;cursor:pointer;text-decoration:none;transition:background .2s,color .2s}
.hud button:hover,.hud a:hover{color:var(--ink);background:rgba(255,255,255,.06)}
.hud button[aria-pressed="true"]{color:#0b0c0d;background:var(--ink)}
.hud button:focus-visible,.hud a:focus-visible{outline:2px solid var(--lime);outline-offset:2px}
.legend{position:fixed;left:clamp(28px,4.2vw,72px);bottom:22px;z-index:3;display:flex;gap:18px;color:var(--faint);font-size:12px;font-weight:500}
.legend span{display:inline-flex;align-items:center;gap:7px}
.sw{display:inline-block;border-radius:50%}
.sw-p{width:12px;height:12px;background:#121316;border:1px solid rgba(255,255,255,.22)}
.sw-s{width:6px;height:6px;background:#e6e7ea}
.sw-d{width:4px;height:4px;background:#9fa3aa}
.sw-r{width:11px;height:11px;border:1.4px solid var(--lime)}
.hint{position:fixed;right:22px;bottom:22px;z-index:3;color:var(--faint);font-size:12px}
.empty{position:fixed;left:50%;top:50%;transform:translate(-50%,-50%);z-index:3;max-width:44ch;text-align:center;color:var(--muted);font-size:15px;line-height:1.55}
.tip{position:fixed;left:0;top:0;z-index:5;pointer-events:none;min-width:200px;max-width:310px;padding:12px 14px;border:1px solid var(--stroke);border-top-color:rgba(196,236,74,.45);border-radius:12px;background:rgba(13,14,16,.9);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);box-shadow:0 18px 50px rgba(0,0,0,.5);opacity:0;transition:opacity .14s}
.tip.is-on{opacity:1}
.tip .k{font-size:10.5px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--lime)}
.tip .t{margin-top:5px;font-size:14px;font-weight:650;line-height:1.3;color:var(--ink);overflow-wrap:anywhere}
.tip .m{margin-top:6px;font-size:12px;line-height:1.45;color:var(--muted)}
@media (max-width:900px){.hero,.legend{display:none}}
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
<div class="hint">drag to spin · scroll to zoom · click to focus · B brain</div>
<div class="empty" id="empty" hidden>No projects in the archive yet. Run Sync from the Explorer, then reload this page.</div>
<div class="tip" id="tip" role="tooltip"><div class="k"></div><div class="t" dir="auto"></div><div class="m" dir="auto"></div></div>

<script id="orbit-boot" type="application/json">__ORBIT_BOOT__</script>
<script id="orbit-data" type="application/json">__ORBIT_DATA__</script>
<script>
(() => {
'use strict';

// ---------------------------------------------------------------- constants
const TAU = Math.PI * 2;
const TILT = 0.31;                                   // ellipse y-scale (camera pitch)
const RING_RX = [0.235, 0.405, 0.565, 0.735];        // fraction of U
const DECOR_RX = [0.93, 1.16];                       // decorative rings that run off-screen (not nodes)
const RING_SPEED = [0.020, 0.013, 0.0085, 0.0055];   // rad/s, outer rings drift slower
const BADGE_R = [17, 13.5, 11.5, 0];                 // px at K=1; ring 3 concepts are plain dots
const BRAIN_FRAC = 0.036;                            // brain radius as a fraction of U
const LIME = '196,236,74';
const PREFS_KEY = 'memoryOrbit.prefs.v1';            // Orbit's own namespace: never shared with the Explorer

// ---------------------------------------------------------------- tiny utils
function hashStr(s) { let h = 2166136261 >>> 0; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
function monogram(label) {
  const s = String(label || '?').trim();
  const parts = s.replace(/([a-z])([A-Z])/g, '$1 $2').split(/[\s_\-./:·]+/).filter(Boolean);
  if (!parts.length) return '?';
  if (parts.length === 1) { const w = parts[0]; return /^[A-Z0-9]{2,3}$/.test(w) ? w : Array.from(w)[0].toUpperCase(); }
  return (Array.from(parts[0])[0] + Array.from(parts[1])[0]).toUpperCase();
}
function lighten(hex, f) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || ''); if (!m) return '#eceef1';
  const v = parseInt(m[1], 16); const ch = [(v >> 16) & 255, (v >> 8) & 255, v & 255].map(c => Math.round(c + (255 - c) * f));
  return `rgb(${ch[0]},${ch[1]},${ch[2]})`;
}
function fmtDate(s) { const t = Date.parse(s || ''); return Number.isFinite(t) ? new Date(t).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }) : '—'; }
function trunc(s, n) { s = String(s || ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; }
const SRC_NAME = { claude: 'Claude Code', codex: 'Codex', antigravity: 'Antigravity', 'antigravity-ide': 'Antigravity', 'antigravity-cli': 'Antigravity' };
function readJson(id, fallback) { try { return JSON.parse(document.getElementById(id).textContent) || fallback; } catch (_) { return fallback; } }
function loadPrefs() { try { return JSON.parse(localStorage.getItem(PREFS_KEY) || '{}') || {}; } catch (_) { return {}; } }
function savePrefs(p) { try { localStorage.setItem(PREFS_KEY, JSON.stringify(p)); } catch (_) {} }

// ---------------------------------------------------------------- data (real vault only)
const BOOT = readJson('orbit-boot', {});
const DATA = readJson('orbit-data', { nodes: [], edges: [] });
DATA.nodes = Array.isArray(DATA.nodes) ? DATA.nodes : [];
DATA.edges = Array.isArray(DATA.edges) ? DATA.edges : [];

const byId = new Map(DATA.nodes.map(n => [n.id, n]));
const nbr = new Map();
const addN = (a, b) => { if (!nbr.has(a)) nbr.set(a, new Set()); nbr.get(a).add(b); };
const decisionOwner = new Map();
for (const e of DATA.edges) {
  const a = byId.get(e.s), b = byId.get(e.t); if (!a || !b || a === b) continue;
  addN(a.id, b.id); addN(b.id, a.id);
  if (e.r === 'decided') {
    if (a.kind === 'session' && b.kind === 'decision') decisionOwner.set(b.id, a.id);
    else if (b.kind === 'session' && a.kind === 'decision') decisionOwner.set(a.id, b.id);
  }
}
const wings = DATA.nodes.filter(n => n.kind === 'wing');
const sessions = DATA.nodes.filter(n => n.kind === 'session');
const decisions = DATA.nodes.filter(n => n.kind === 'decision');
const handoffs = DATA.nodes.filter(n => n.kind === 'handoff');
const entities = DATA.nodes.filter(n => n.kind === 'entity');
const tOf = n => Date.parse(n.last || n.date || '') || 0;
const recentRank = new Map([...sessions].sort((a, b) => tOf(b) - tOf(a)).map((s, i) => [s.id, i]));
const degree = n => { let d = 0; for (const m of (nbr.get(n.id) || [])) if (byId.get(m).kind !== 'wing') d++; return d; };
const wingName = w => w.wing || w.label;
const wingSize = w => sessions.filter(s => s.wing === wingName(w)).length;
wings.sort((a, b) => wingSize(b) - wingSize(a));
entities.sort((a, b) => degree(b) - degree(a) || String(a.label).localeCompare(String(b.label)));
const BRAIN_NODE = { id: '__brain__', kind: 'brain', label: 'Shared memory' };

// ---------------------------------------------------------------- scene model
// Every satellite carries a real node: there are no decorative "dust" or "seed" dots.
const bodies = [];
function addBody(node, ring, idx, count, offset) {
  const R = mulberry(hashStr(node.id));
  const theta0 = ((idx + 0.5 + (R() - 0.5) * 0.55) / count) * TAU + offset;
  const b = { node, ring, theta0, R, sats: [], glyph: monogram(node.label), color: node.kind === 'wing' ? (node.color || '#9aa4b2') : null, sprite: null, spriteSize: 0, x: 0, y: 0, z: 0, s: 1, a: 1 };
  bodies.push(b); return b;
}
function looseSat(b, node, kind, dMin, dSpan) {
  const R = b.R, ang = R() * TAU, dist = dMin + dSpan * Math.sqrt(R());
  b.sats.push({ node, kind, ox: Math.cos(ang) * dist, oy: Math.sin(ang) * dist * 0.62, r: 1.1 + R() * 0.8, ph: R() * TAU, kids: [], x: 0, y: 0 });
}
wings.forEach((w, i) => {
  const b = addBody(w, 0, i, wings.length, 0.35), R = b.R;
  const wname = wingName(w);
  const ss = sessions.filter(s => s.wing === wname);
  const satById = new Map();
  ss.forEach(s => {
    const ang = R() * TAU;
    const dist = 26 + 48 * Math.sqrt(R()) + Math.min(18, ss.length * 0.8);
    const sat = { node: s, kind: 'session', ox: Math.cos(ang) * dist, oy: Math.sin(ang) * dist * 0.62, r: 1.7 + Math.min(4.2, Math.sqrt(s.turns || 1) * 0.42), ph: R() * TAU, kids: [], x: 0, y: 0 };
    b.sats.push(sat); satById.set(s.id, sat);
  });
  decisions.filter(d => d.wing === wname).forEach(d => {
    const owner = satById.get(decisionOwner.get(d.id));
    if (owner) {
      const base = Math.atan2(owner.oy, owner.ox) + (R() - 0.5) * 1.7, dd = 6 + R() * 11;
      owner.kids.push({ node: d, ox: Math.cos(base) * dd, oy: Math.sin(base) * dd * 0.75, r: 1.0 + R() * 0.9, x: 0, y: 0 });
    } else {
      looseSat(b, d, 'decision', 16, 30);
    }
  });
  handoffs.filter(h => h.wing === wname).forEach(h => looseSat(b, h, 'handoff', 14, 22));
});
const E1 = entities.slice(0, 9), E2 = entities.slice(9, 21), E3 = entities.slice(21);
E1.forEach((e, i) => addBody(e, 1, i, E1.length, 1.1));
E2.forEach((e, i) => addBody(e, 2, i, E2.length, 0.2));
E3.forEach((e, i) => addBody(e, 3, i, E3.length, 2.0));

// ---------------------------------------------------------------- canvas + sprites
const bg = document.getElementById('bg'), fg = document.getElementById('fg');
const bctx = bg.getContext('2d'), ctx = fg.getContext('2d');
const FONT = getComputedStyle(document.body).fontFamily;
let W = 0, H = 0, DPR = 1, U = 1200, K = 1, cx = 0, cy = 0, brain = null, brainR = 0;

function makeBadge(r, glyph, color) {
  const pad = Math.ceil(r * 0.5) + 2, S = (r + pad) * 2, sc = DPR * 2;
  const cv = document.createElement('canvas'); cv.width = cv.height = Math.ceil(S * sc);
  const g = cv.getContext('2d'); g.scale(sc, sc); const c = S / 2;
  const sh = g.createRadialGradient(c, c + r * 0.18, r * 0.7, c, c + r * 0.18, r + pad);
  sh.addColorStop(0, 'rgba(0,0,0,0.5)'); sh.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = sh; g.fillRect(0, 0, S, S);
  const body = g.createRadialGradient(c - r * 0.4, c - r * 0.5, r * 0.05, c, c, r * 1.05);
  body.addColorStop(0, '#2a2c31'); body.addColorStop(0.55, '#141518'); body.addColorStop(1, '#0a0b0c');
  g.beginPath(); g.arc(c, c, r, 0, TAU); g.fillStyle = body; g.fill();
  g.lineWidth = 1; g.strokeStyle = 'rgba(255,255,255,0.10)'; g.stroke();
  g.beginPath(); g.arc(c, c, r - 1.2, -2.7, -0.5); g.strokeStyle = 'rgba(255,255,255,0.13)'; g.stroke();
  const L = Array.from(glyph).length, fs = r * (L === 1 ? 0.92 : L === 2 ? 0.7 : 0.54);
  g.font = `800 ${fs}px ${FONT}`; g.textAlign = 'center'; g.textBaseline = 'middle';
  if (color) { const gg = g.createLinearGradient(c - fs / 2, c - fs / 2, c + fs / 2, c + fs / 2); gg.addColorStop(0, lighten(color, 0.45)); gg.addColorStop(1, color); g.fillStyle = gg; }
  else g.fillStyle = '#eceef1';
  g.fillText(glyph, c, c + fs * 0.05);
  return { cv, size: S };
}

// A small top-view brain: two dark-glass hemispheres with silver gyri and a soft lime halo.
function makeBrain(r) {
  const pad = r * 1.35, S = (r + pad) * 2, sc = DPR * 2;
  const cv = document.createElement('canvas'); cv.width = cv.height = Math.ceil(S * sc);
  const g = cv.getContext('2d'); g.scale(sc, sc); const c = S / 2;
  const halo = g.createRadialGradient(c, c, r * 0.5, c, c, r + pad);
  halo.addColorStop(0, `rgba(${LIME},0.20)`); halo.addColorStop(0.45, `rgba(${LIME},0.06)`); halo.addColorStop(1, `rgba(${LIME},0)`);
  g.fillStyle = halo; g.fillRect(0, 0, S, S);
  const gap = r * 0.07;
  const hemi = side => {
    g.beginPath();
    const steps = 72;
    for (let i = 0; i <= steps; i++) {
      const a = -Math.PI / 2 + (i / steps) * Math.PI;
      const bump = 1 + 0.06 * Math.sin(a * 10 + side * 0.7);
      const front = a < 0 ? 1.0 : 0.94;                       // slightly narrower towards the back
      const x = c + side * (gap + Math.cos(a) * r * 0.92 * bump * front);
      const y = c + Math.sin(a) * r * 1.05 * bump;
      if (i) g.lineTo(x, y); else g.moveTo(x, y);
    }
    g.closePath();
  };
  // gyri, in right-hemisphere coordinates (x 0..1 outward, y -1..1 front to back)
  const GYRI = [
    [[0.16, -0.70], [0.40, -0.92], [0.58, -0.52], [0.80, -0.62]],
    [[0.12, -0.34], [0.34, -0.56], [0.52, -0.12], [0.86, -0.26]],
    [[0.18, 0.04], [0.38, -0.16], [0.60, 0.30], [0.88, 0.12]],
    [[0.14, 0.42], [0.36, 0.22], [0.56, 0.66], [0.80, 0.48]],
    [[0.24, 0.80], [0.40, 0.62], [0.56, 0.92], [0.68, 0.80]],
  ];
  [-1, 1].forEach(side => {
    hemi(side);
    const body = g.createLinearGradient(c - r, c - r, c + r, c + r);
    body.addColorStop(0, '#3b3f47'); body.addColorStop(0.5, '#1b1d22'); body.addColorStop(1, '#0d0e11');
    g.fillStyle = body; g.fill();
    g.save(); hemi(side); g.clip();
    const sp = g.createRadialGradient(c + side * r * 0.35, c - r * 0.55, 0, c + side * r * 0.35, c - r * 0.55, r * 0.75);
    sp.addColorStop(0, 'rgba(255,255,255,0.20)'); sp.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = sp; g.fillRect(0, 0, S, S);
    g.lineCap = 'round'; g.lineWidth = Math.max(0.8, r * 0.055); g.strokeStyle = 'rgba(232,236,242,0.34)';
    const px = v => c + side * (gap + v * r * 0.92), py = v => c + v * r * 1.05;
    for (const [p0, p1, p2, p3] of GYRI) {
      g.beginPath(); g.moveTo(px(p0[0]), py(p0[1]));
      g.bezierCurveTo(px(p1[0]), py(p1[1]), px(p2[0]), py(p2[1]), px(p3[0]), py(p3[1])); g.stroke();
    }
    g.restore();
    hemi(side); g.lineWidth = Math.max(1, r * 0.06); g.strokeStyle = 'rgba(240,243,247,0.62)'; g.stroke();
  });
  g.lineWidth = Math.max(1, r * 0.05); g.strokeStyle = `rgba(${LIME},0.55)`;     // lime longitudinal fissure
  g.beginPath(); g.moveTo(c, c - r * 0.9); g.bezierCurveTo(c - r * 0.04, c - r * 0.3, c + r * 0.04, c + r * 0.3, c, c + r * 0.86); g.stroke();
  return { cv, size: S };
}

function grainPattern(g) {
  const n = 180, c = document.createElement('canvas'); c.width = c.height = n;
  const x = c.getContext('2d'), id = x.createImageData(n, n), R = mulberry(99);
  for (let i = 0; i < id.data.length; i += 4) { const v = (R() * 255) | 0; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = R() < 0.55 ? 10 : 0; }
  x.putImageData(id, 0, 0); return g.createPattern(c, 'repeat');
}
function paintBg() {
  bg.width = Math.round(W * DPR); bg.height = Math.round(H * DPR);
  const g = bctx; g.setTransform(DPR, 0, 0, DPR, 0, 0);
  g.fillStyle = '#060708'; g.fillRect(0, 0, W, H);
  const ccx = W * 0.55, ccy = H * 0.46, M = Math.max(W, H);
  const r = g.createRadialGradient(ccx, ccy, 0, ccx, ccy, M * 0.75); r.addColorStop(0, '#1d1e21'); r.addColorStop(0.45, '#111214'); r.addColorStop(1, '#060708');
  g.fillStyle = r; g.fillRect(0, 0, W, H);
  const s = g.createRadialGradient(W * 0.86, -H * 0.05, 0, W * 0.86, -H * 0.05, M * 0.55); s.addColorStop(0, 'rgba(255,255,255,0.075)'); s.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = s; g.fillRect(0, 0, W, H);
  g.save(); g.translate(W * 0.5, H * 0.5); g.rotate(-0.42);
  const band = g.createLinearGradient(0, -H * 0.6, 0, H * 0.6);
  band.addColorStop(0, 'rgba(255,255,255,0)'); band.addColorStop(0.36, 'rgba(255,255,255,0.03)'); band.addColorStop(0.5, 'rgba(255,255,255,0)'); band.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = band; g.fillRect(-W, -H, W * 2, H * 2); g.restore();
  const v = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, M * 0.78); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.6)');
  g.fillStyle = v; g.fillRect(0, 0, W, H);
  g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = grainPattern(g); g.fillRect(0, 0, bg.width, bg.height);
}
function buildSprites() {
  for (const b of bodies) {
    if (BADGE_R[b.ring] > 0) { const sp = makeBadge(BADGE_R[b.ring] * K, b.glyph, b.color); b.sprite = sp.cv; b.spriteSize = sp.size; }
  }
  brainR = clamp(BRAIN_FRAC * U, 16, 44);
  brain = makeBrain(brainR);
}

// ---------------------------------------------------------------- state + UI
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
const ACCENTS = ['recent', 'open', 'off'], ACCENT_NAME = { recent: 'Recent', open: 'Open tasks', off: 'Off' };
const saved = loadPrefs();
const state = {
  brain: saved.brain !== false,
  hero: saved.hero !== false,
  labels: saved.labels === true,
  accent: ACCENTS.includes(saved.accent) ? saved.accent : 'recent',
  links: saved.links === true,
  paused: reduceMotion,
};
const persist = () => savePrefs({ brain: state.brain, hero: state.hero, labels: state.labels, accent: state.accent, links: state.links });
const cam = { x: 0, y: 0, z: 1, tx: 0, ty: 0, tz: 1 };
let focus = null, hover = null, hits = [], posById = new Map();
const mouse = { x: -1, y: -1, inside: false };
const drag = { active: false, lastX: 0, total: 0 };
let simT = 0, spin = 0, spinV = 0, last = performance.now(); const t0 = last;

const heroEl = document.getElementById('hero'), tip = document.getElementById('tip');
const $ = id => document.getElementById(id);
if (BOOT.explorerHref) $('b-explorer').setAttribute('href', BOOT.explorerHref);
if (!wings.length) $('empty').hidden = false;
const sources = [...new Set(sessions.map(s => SRC_NAME[s.source] || s.source).filter(Boolean))];
$('hero-sub').textContent = `${wings.length} projects, ${sessions.length} sessions and ${decisions.length} decisions${sources.length ? ' shared by ' + (sources.length > 1 ? sources.slice(0, -1).join(', ') + ' and ' + sources[sources.length - 1] : sources[0]) : ''} — orbiting one living memory.`;

function setToggle(id, on) { $(id).setAttribute('aria-pressed', String(on)); }
function syncHud() {
  setToggle('b-brain', state.brain); setToggle('b-hero', state.hero); setToggle('b-labels', state.labels); setToggle('b-links', state.links);
  setToggle('b-pause', state.paused); $('b-pause').textContent = state.paused ? 'Play' : 'Pause';
  $('b-accent').textContent = 'Accent: ' + ACCENT_NAME[state.accent];
  $('legend-accent').textContent = state.accent === 'open' ? 'Many open tasks' : state.accent === 'recent' ? 'Recent activity' : 'Accent off';
  heroEl.classList.toggle('is-off', !state.hero);
}
function cxTarget() { return state.hero && W > 900 ? W * 0.565 : W * 0.5; }
const actions = {
  brain() { state.brain = !state.brain; syncHud(); persist(); },
  hero() { state.hero = !state.hero; syncHud(); persist(); },
  labels() { state.labels = !state.labels; syncHud(); persist(); },
  accent() { state.accent = ACCENTS[(ACCENTS.indexOf(state.accent) + 1) % ACCENTS.length]; syncHud(); persist(); },
  links() { state.links = !state.links; syncHud(); persist(); },
  pause() { state.paused = !state.paused; syncHud(); },
  reset() { focus = null; cam.tx = W / 2; cam.ty = H / 2; cam.tz = 1; },
};
for (const k of Object.keys(actions)) $('b-' + k).addEventListener('click', actions[k]);
syncHud();
addEventListener('keydown', e => {
  if (e.target && /input|textarea|select/i.test(e.target.tagName)) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === ' ') { e.preventDefault(); actions.pause(); }
  else if (e.key === 'b' || e.key === 'B') actions.brain();
  else if (e.key === 'h' || e.key === 'H') actions.hero();
  else if (e.key === 'l' || e.key === 'L') actions.labels();
  else if (e.key === 'a' || e.key === 'A') actions.accent();
  else if (e.key === 'Escape') actions.reset();
});

function resize() {
  W = innerWidth; H = innerHeight; DPR = Math.min(2, devicePixelRatio || 1);
  fg.width = Math.round(W * DPR); fg.height = Math.round(H * DPR);
  U = Math.min(W, H * 2.05); K = clamp(U / 1300, 0.62, 1.45);
  cx = cxTarget(); cy = H * 0.5;
  cam.x = cam.tx = W / 2; cam.y = cam.ty = H / 2; cam.z = cam.tz = 1; focus = null;
  paintBg(); buildSprites();
}
let rzT = 0; addEventListener('resize', () => { clearTimeout(rzT); rzT = setTimeout(resize, 120); });

// ---------------------------------------------------------------- interaction
const toWorld = (mx, my) => ({ x: (mx - W / 2) / cam.z + cam.x, y: (my - H / 2) / cam.z + cam.y });
function pick(mx, my) {
  const w = toWorld(mx, my); let best = null, bd = Infinity;
  for (let i = hits.length - 1; i >= 0; i--) { const h = hits[i], dx = w.x - h.x, dy = w.y - h.y, d2 = dx * dx + dy * dy; if (d2 <= h.r * h.r && d2 < bd) { bd = d2; best = h; } }
  return best;
}
function relatedIds(node) {
  if (node === BRAIN_NODE) return new Set([BRAIN_NODE.id, ...wings.map(w => w.id)]);
  const ids = new Set(nbr.get(node.id) || []); ids.add(node.id); return ids;
}
fg.addEventListener('pointerdown', e => { drag.active = true; drag.lastX = e.clientX; drag.total = 0; fg.setPointerCapture(e.pointerId); });
fg.addEventListener('pointermove', e => {
  mouse.x = e.clientX; mouse.y = e.clientY; mouse.inside = true;
  if (!drag.active) return;
  const dx = e.clientX - drag.lastX; drag.lastX = e.clientX; drag.total += Math.abs(dx);
  if (drag.total > 4) { fg.classList.add('is-drag'); spinV = dx * 0.0035 / cam.z; spin += spinV; }
});
fg.addEventListener('pointerup', e => {
  const wasClick = drag.total <= 4; drag.active = false; fg.classList.remove('is-drag');
  if (!wasClick) return;
  const h = pick(e.clientX, e.clientY);
  if (h && h.node !== BRAIN_NODE) { focus = h.sat || h.kid || h.body; cam.tz = Math.max(cam.tz, 1.9); }
  else if (focus || cam.tz !== 1) actions.reset();
});
fg.addEventListener('pointerleave', () => { mouse.inside = false; });
fg.addEventListener('wheel', e => {
  e.preventDefault();
  const wx = (e.clientX - W / 2) / cam.tz + cam.tx, wy = (e.clientY - H / 2) / cam.tz + cam.ty;
  cam.tz = clamp(cam.tz * Math.exp(-e.deltaY * 0.0012), 0.6, 3.2);
  if (!focus) { cam.tx = wx - (e.clientX - W / 2) / cam.tz; cam.ty = wy - (e.clientY - H / 2) / cam.tz; }
}, { passive: false });

function showTip(h) {
  if (!h) { tip.classList.remove('is-on'); return; }
  const n = h.node; let k = '', t = '', m = '';
  if (n.kind === 'brain') { k = 'Shared memory'; t = 'One memory for every agent'; m = `${wings.length} projects · ${sessions.length} sessions · ${decisions.length} decisions · ${entities.length} concepts`; }
  else if (n.kind === 'wing') { const st = n.stats || {}; k = 'Project'; t = n.label; m = `${st.sessions ?? wingSize(n)} sessions · ${st.decisions ?? 0} decisions`; }
  else if (n.kind === 'session') { k = 'Session · ' + (SRC_NAME[n.source] || n.source || 'agent'); t = n.title || n.label; m = `${n.wing} · ${fmtDate(n.last)} · ${n.turns || 0} turns${n.open ? ' · ' + n.open + ' open tasks' : ''}`; }
  else if (n.kind === 'decision') { k = 'Decision'; t = n.label; m = `${n.wing || ''} · ${fmtDate(n.date)}`; }
  else if (n.kind === 'handoff') { k = 'Handoff'; t = n.title || n.label; m = `${n.wing || ''} · ${fmtDate(n.date)}`; }
  else { k = 'Concept'; t = n.label; m = `${degree(n)} links across sessions & decisions`; }
  tip.children[0].textContent = k; tip.children[1].textContent = trunc(t, 160); tip.children[2].textContent = m;
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  const x = clamp(mouse.x + 16, 8, W - tw - 8), y = clamp(mouse.y + 18, 8, H - th - 8);
  tip.style.transform = `translate(${x}px,${y}px)`; tip.classList.add('is-on');
}

// ---------------------------------------------------------------- render
function dot(x, y, r, fill) { ctx.fillStyle = fill; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); }
function ring(x, y, r, alpha, lw) { ctx.strokeStyle = `rgba(${LIME},${alpha})`; ctx.lineWidth = lw; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.stroke(); }

function drawAccent(d, s, t, a) {
  const n = d.node, lw = 1.3 / cam.z;
  if (state.accent === 'recent') {
    const rk = recentRank.get(n.id); if (rk == null || rk >= 8) return;
    const R = d.r * s + (rk === 0 ? 9 : 6 + (8 - rk) * 0.9) * K;
    ring(d.x, d.y, R, 0.75 * a, lw);
    if (rk === 0) {
      dot(d.x, d.y, Math.max(2.2, d.r * s * 0.9), `rgba(${LIME},${0.95 * a})`);
      const ph = (t * 0.55) % 1; ring(d.x, d.y, R + ph * 16 * K, (1 - ph) * 0.55 * a, lw);
    }
  } else if (state.accent === 'open') {
    const o = n.open || 0; if (o < 2) return;
    ring(d.x, d.y, d.r * s + (4 + Math.min(10, o * 1.6)) * K, 0.7 * a, lw);
  }
}

function drawBody(b, t) {
  let dim = 1;
  if (hover) dim = (hover.ids.has(b.node.id) || hover.body === b) ? 1 : 0.2;
  const a = b.a * dim; if (a <= 0.01) return;
  const s = b.s * K, hot = hover && hover.body === b;
  ctx.globalAlpha = a;
  if (b.sats.length) {
    ctx.lineWidth = 0.7 / cam.z;
    ctx.strokeStyle = hot ? `rgba(${LIME},0.55)` : 'rgba(255,255,255,0.14)';
    ctx.beginPath();
    for (const d of b.sats) {
      d.x = b.x + (d.ox + Math.cos(t * 0.45 + d.ph) * 1.3) * s;
      d.y = b.y + (d.oy + Math.sin(t * 0.37 + d.ph) * 1.1) * s;
      ctx.moveTo(b.x, b.y); ctx.lineTo(d.x, d.y);
      for (const k of d.kids) { k.x = d.x + k.ox * s; k.y = d.y + k.oy * s; ctx.moveTo(d.x, d.y); ctx.lineTo(k.x, k.y); }
    }
    ctx.stroke();
  }
  for (const d of b.sats) {
    for (const k of d.kids) {
      dot(k.x, k.y, k.r * s, 'rgba(190,194,201,0.62)');
      posById.set(k.node.id, k); hits.push({ x: k.x, y: k.y, r: 4, node: k.node, body: b, kid: k });
    }
    const fill = d.kind === 'session' ? `rgba(236,237,240,${0.5 + Math.min(0.45, d.r * 0.09)})` : 'rgba(200,203,209,0.6)';
    dot(d.x, d.y, d.r * s, fill);
    posById.set(d.node.id, d);
    hits.push({ x: d.x, y: d.y, r: Math.max(5, d.r * s + 3), node: d.node, body: b, sat: d });
    if (d.kind === 'session') drawAccent(d, s, t, a);
  }
  if (b.sprite) {
    const S = b.spriteSize * b.s; ctx.drawImage(b.sprite, b.x - S / 2, b.y - S / 2, S, S);
    hits.push({ x: b.x, y: b.y, r: BADGE_R[b.ring] * s + 3, node: b.node, body: b });
  } else {
    dot(b.x, b.y, 2.6 * s, 'rgba(214,216,220,0.8)');
    hits.push({ x: b.x, y: b.y, r: 7, node: b.node, body: b });
  }
  posById.set(b.node.id, b);
  if ((state.labels && b.ring <= 2) || hot) {
    ctx.font = `600 ${11 * K / Math.sqrt(cam.z)}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    ctx.fillStyle = hot ? `rgba(${LIME},0.95)` : 'rgba(235,236,240,0.62)';
    ctx.fillText(trunc(b.node.label, 22), b.x, b.y + (BADGE_R[b.ring] || 4) * s + 6 * K);
  }
  ctx.globalAlpha = 1;
}

function drawBrain(t, ie) {
  if (!state.brain || !brain) return;
  const breathe = reduceMotion ? 0 : (Math.sin(t * 1.4) * 0.5 + 0.5) * 0.03;
  const S = brain.size * (0.7 + 0.3 * ie) * (1 + breathe);
  const y = cy + (reduceMotion ? 0 : Math.sin(t * 0.8) * 1.6 * K);
  ctx.globalAlpha = ie * (hover && hover.node !== BRAIN_NODE ? 0.45 : 1);
  ctx.drawImage(brain.cv, cx - S / 2, y - S / 2, S, S);
  ctx.globalAlpha = 1;
  const p = { x: cx, y };
  posById.set(BRAIN_NODE.id, p);
  hits.push({ x: cx, y, r: brainR + 4, node: BRAIN_NODE, body: null });
}

function drawLinks(alpha, ids, from) {
  ctx.lineWidth = 0.8 / cam.z;
  if (from) {                                   // hover: curved lime links, fading with distance so far rings stay quiet
    for (const id of ids) {
      const p = posById.get(id); if (!p || p === from) continue;
      const dist = Math.hypot(p.x - from.x, p.y - from.y), f = clamp(1 - dist / (0.75 * U), 0.12, 1);
      const mx = (from.x + p.x) / 2, my = (from.y + p.y) / 2;
      ctx.strokeStyle = `rgba(${LIME},${alpha * f})`; ctx.beginPath();
      ctx.moveTo(from.x, from.y); ctx.quadraticCurveTo(lerp(mx, cx, 0.35), lerp(my, cy, 0.35), p.x, p.y); ctx.stroke();
    }
    return;
  }
  ctx.strokeStyle = `rgba(255,255,255,${alpha})`; ctx.beginPath();
  for (const e of DATA.edges) {
    if (e.r === 'contains_session' || e.r === 'decided' || e.r === 'wing_entity' || e.r === 'wing_handoff' || e.r === 'wing_decision') continue;
    const a = posById.get(e.s), b = posById.get(e.t); if (!a || !b) continue;
    ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
  }
  ctx.stroke();
}

function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (!state.paused) simT += dt;
  if (!drag.active) { spin += spinV; spinV *= 0.94; }
  const intro = reduceMotion ? 1 : Math.min(1, (now - t0) / 1900), ie = 1 - Math.pow(1 - intro, 3);
  const t = state.paused ? simT : now / 1000;
  cx = lerp(cx, cxTarget(), 0.08);
  if (focus) { cam.tx = focus.x; cam.ty = focus.y; }
  heroEl.classList.toggle('is-off', !state.hero || cam.tz > 1.25);   // headline steps aside while zoomed in
  cam.x = lerp(cam.x, cam.tx, 0.1); cam.y = lerp(cam.y, cam.ty, 0.1); cam.z = lerp(cam.z, cam.tz, 0.1);

  for (const b of bodies) {
    const rx = RING_RX[b.ring] * U * (0.3 + 0.7 * ie), ry = rx * TILT;
    const th = b.theta0 + RING_SPEED[b.ring] * simT + spin * (1 - b.ring * 0.12);
    b.x = cx + rx * Math.cos(th); b.y = cy + ry * Math.sin(th); b.z = Math.sin(th);
    b.s = 0.86 + 0.14 * b.z;
    b.a = (0.42 + 0.29 * (b.z + 1)) * ie * (b.ring === 3 ? 0.72 : 1);
  }
  bodies.sort((p, q) => p.z - q.z);

  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, fg.width, fg.height);
  ctx.setTransform(DPR * cam.z, 0, 0, DPR * cam.z, DPR * (W / 2 - cam.x * cam.z), DPR * (H / 2 - cam.y * cam.z));
  ctx.lineWidth = 1 / cam.z;
  const rs = 0.3 + 0.7 * ie;
  RING_RX.forEach((f, i) => { ctx.strokeStyle = `rgba(255,255,255,${i === 0 ? 0.11 : 0.085})`; ctx.beginPath(); ctx.ellipse(cx, cy, f * U * rs, f * U * rs * TILT, 0, 0, TAU); ctx.stroke(); });
  DECOR_RX.forEach(f => { ctx.strokeStyle = 'rgba(255,255,255,0.05)'; ctx.beginPath(); ctx.ellipse(cx, cy, f * U * rs, f * U * rs * TILT, 0, 0, TAU); ctx.stroke(); });

  hits = []; posById = new Map();
  let i = 0;
  for (; i < bodies.length && bodies[i].z < 0; i++) drawBody(bodies[i], t);   // back half, behind the centre
  drawBrain(t, ie);
  for (; i < bodies.length; i++) drawBody(bodies[i], t);                      // front half
  if (state.links) drawLinks(0.05, null, null);
  if (hover) { const from = posById.get(hover.node.id); if (from) drawLinks(0.42, hover.ids, from); }

  // hover is resolved against this frame's geometry, so it follows moving bodies
  const h = mouse.inside && !(drag.active && drag.total > 4) ? pick(mouse.x, mouse.y) : null;
  if (!h) hover = null;
  else if (!hover || hover.node !== h.node) hover = { node: h.node, body: h.body, ids: relatedIds(h.node) };
  fg.classList.toggle('is-hit', !!h);
  showTip(h);
  requestAnimationFrame(frame);
}

// Debug hook for automated checks: every drawn satellite must carry a real node.
window.__orbit = { counts: () => ({ bodies: bodies.length, sats: bodies.reduce((n, b) => n + b.sats.length, 0), kids: bodies.reduce((n, b) => n + b.sats.reduce((m, d) => m + d.kids.length, 0), 0), nodeless: bodies.reduce((n, b) => n + b.sats.filter(d => !d.node).length, 0) }), state };

resize();
requestAnimationFrame(frame);
})();
</script>
</body>
</html>
"""
