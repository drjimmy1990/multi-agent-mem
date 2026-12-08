"""Deterministic, idempotent Temporal KG & Cross-Wing Tunnel synchronizer."""
from __future__ import annotations

import json
import math
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import PILOT_WING
from .mempalace_client import MemPalaceClient, MemPalaceError
from .pipeline import ArchiveConfig
from .projects import ProjectResolver, normalize_raw_project_path
from .utils import connect_sqlite_ro, normalize_timestamp, normalize_wing_name

CLIENT_ENTITY_BY_SOURCE: dict[str, str] = {
    "antigravity": "Antigravity",
    "antigravity-ide": "Antigravity",
    "antigravity-cli": "Antigravity",
    "codex": "Codex",
    "claude": "Claude_Code",
}

EXCLUDED_TUNNEL_ENTITIES: frozenset[str] = frozenset({"Antigravity", "Codex", "Claude_Code"})

DEFAULT_MAX_TRIPLES_PER_WING = 18
DEFAULT_MAX_TUNNELS_PER_WING = 3
DEFAULT_MAX_TUNNELS_TOTAL = 30
MIN_SHARED_ENTITIES_FOR_TUNNEL = 2

_PREDICATE_ORDER: dict[str, int] = {
    "developed_with": 0,
    "uses_stack": 1,
    "integrates_with": 2,
    "adopted_pattern": 3,
}

_IDE_FILE_TAG_RE = re.compile(r"<ide_opened_file>.*?(?:</ide_opened_file>|$)", re.I | re.S)
_NEGATED_CLAUSE_RE = re.compile(
    r"(?:"
    r"(?:بدلاً|بدلًا|بدل)\s+من"
    r"|instead\s+of|rather\s+than|as\s+opposed\s+to"
    r"|دون\s+(?:حسابات|استخدام|تعديل|لمس|الحاجة\s+إلى)"
    r"|بدون\s+(?:استخدام|الحاجة\s+إلى)"
    r"|without\s+(?:using|modifying|touching)"
    r")\s+[^،,.؛\n]{1,70}",
    re.I,
)


@dataclass(frozen=True)
class EntityRule:
    canonical: str
    predicate: str  # uses_stack | integrates_with | adopted_pattern
    patterns: tuple[re.Pattern[str], ...]
    decision_only: bool = False


def _p(pattern: str, flags: int = re.I) -> re.Pattern[str]:
    return re.compile(pattern, flags)


def _ascii_token(pattern: str, flags: int = re.I) -> re.Pattern[str]:
    """Match an ASCII tech token even when prefixed by Arabic conjunctions like ``وReact``."""
    return re.compile(rf"(?<![A-Za-z0-9_])(?:{pattern})(?![A-Za-z0-9_])", flags)


# Curated high-precision bilingual taxonomy (80 canonical tech/platform/pattern entities)
TAXONOMY_RULES: tuple[EntityRule, ...] = (
    # --- Frontend & UI (uses_stack) ---
    EntityRule("Next.js", "uses_stack", (_ascii_token(r"Next\.?js(?:\s*\d+)?"), _ascii_token(r"Next\s+1[3-9]", 0), _ascii_token(r"next\.config\.(?:ts|js|mjs)"), _p(r"\.next-[ab](?![A-Za-z0-9_])"))),
    EntityRule("React", "uses_stack", (_ascii_token(r"React(?:\.js|JS)?(?:\s*\d+)?", 0), _ascii_token(r"React\s+Native"), _p(r"ريأكت"))),
    EntityRule("TypeScript", "uses_stack", (_ascii_token(r"TypeScript"), _ascii_token(r"npx\s+tsc|tsc\s+--noEmit"), _ascii_token(r"[A-Za-z0-9_-]+\.tsx?", 0), _p(r"تايب\s*سكربت"))),
    EntityRule("JavaScript", "uses_stack", (_ascii_token(r"JavaScript"), _p(r"جافاسكربت|جافا\s*سكربت"))),
    EntityRule("Tailwind_CSS", "uses_stack", (_ascii_token(r"Tailwind(?:\s*CSS)?(?:\s*v?\d+)?"), _p(r"تيلويند"))),
    EntityRule("Three.js", "uses_stack", (_ascii_token(r"Three\.?js"),)),
    EntityRule("Canvas2D", "uses_stack", (_ascii_token(r"Canvas\s*2D"), _ascii_token(r"HTML5?\s*Canvas"))),
    EntityRule("Framer_Motion", "uses_stack", (_ascii_token(r"Framer\s*Motion"),)),
    EntityRule("GSAP", "uses_stack", (_ascii_token(r"GSAP|GreenSock"),)),
    EntityRule("Vite", "uses_stack", (_ascii_token(r"Vite(?:\.js)?", 0), _ascii_token(r"vitejs"))),
    EntityRule("HTML5_CSS3", "uses_stack", (_ascii_token(r"HTML5|CSS3"), _ascii_token(r"HTML\s*(?:/|&|and)\s*CSS"), _p(r"HTML\s+تفاعلي(?:ة)?"))),
    EntityRule("Shadcn_UI", "uses_stack", (_ascii_token(r"shadcn(?:/ui)?"),)),
    # --- Backend & Languages (uses_stack) ---
    EntityRule("Python", "uses_stack", (_ascii_token(r"Python(?:\s*3(?:\.\d+)?)?"), _ascii_token(r"pytest|unittest|pyproject\.toml"), _ascii_token(r"[A-Za-z0-9_-]+\.py", 0), _p(r"بايثون"))),
    EntityRule("Node.js", "uses_stack", (_ascii_token(r"Node\.?js"), _ascii_token(r"node\s+[A-Za-z0-9_./-]+\.m?js", 0))),
    EntityRule("Laravel", "uses_stack", (_ascii_token(r"Laravel"), _p(r"لارافيل"))),
    EntityRule("PHP", "uses_stack", (_ascii_token(r"PHP(?:\s*\d+(?:\.\d+)?)?", 0), _ascii_token(r"php\.ini"))),
    EntityRule("Livewire", "uses_stack", (_ascii_token(r"Livewire"),)),
    EntityRule("FastAPI", "uses_stack", (_ascii_token(r"FastAPI"),)),
    EntityRule("Express", "uses_stack", (_ascii_token(r"Express(?:\.js|js)"), _ascii_token(r"Express(?=\s+(?:API|server|app|backend|router|middleware|framework))", 0))),
    EntityRule("PowerShell", "uses_stack", (_ascii_token(r"PowerShell"), _ascii_token(r"[A-Za-z0-9_-]+\.ps1"))),
    EntityRule("Go", "uses_stack", (_ascii_token(r"Golang"), _ascii_token(r"Go\s+(?:language|SDK|backend|service|runtime|1\.\d+)", 0), _ascii_token(r"written\s+in\s+Go", 0))),
    EntityRule("CSharp", "uses_stack", (_p(r"(?<![A-Za-z0-9_])C#(?![A-Za-z0-9_])", 0), _ascii_token(r"CSharp"), _p(r"(?<![A-Za-z0-9_])\.NET(?:\s*\d+)?(?![A-Za-z0-9_])", 0))),
    # --- Data & Memory (uses_stack / integrates_with) ---
    EntityRule("SQLite", "uses_stack", (_ascii_token(r"SQLite3?"), _ascii_token(r"[A-Za-z0-9_-]+\.sqlite3?"))),
    EntityRule("PostgreSQL", "uses_stack", (_ascii_token(r"PostgreSQL|Postgres"), _p(r"بوستجرس"))),
    EntityRule("MySQL", "uses_stack", (_ascii_token(r"MySQL"),)),
    EntityRule("Supabase", "integrates_with", (_ascii_token(r"Supabase"), _p(r"سوبابيس"))),
    EntityRule("Prisma", "uses_stack", (_ascii_token(r"Prisma"),)),
    EntityRule("Redis", "uses_stack", (_ascii_token(r"Redis"),)),
    EntityRule("ChromaDB", "uses_stack", (_ascii_token(r"Chroma(?:DB)?"),)),
    EntityRule("MemPalace", "integrates_with", (_ascii_token(r"MemPalace"),)),
    EntityRule("GitNexus", "integrates_with", (_ascii_token(r"GitNexus"),)),
    EntityRule("EmbeddingGemma", "uses_stack", (_ascii_token(r"EmbeddingGemma"),)),
    # --- Media, Video & Game Engines (uses_stack / integrates_with) ---
    EntityRule("Remotion", "uses_stack", (_ascii_token(r"Remotion(?:\s*\d+)?"),)),
    EntityRule("HyperFrames", "uses_stack", (_ascii_token(r"HyperFrames"),)),
    EntityRule("Godot_4", "uses_stack", (_ascii_token(r"Godot(?:\s*4(?:\.\d+)*)?"),)),
    EntityRule("FFmpeg", "uses_stack", (_ascii_token(r"FFmpeg"),)),
    EntityRule("Gemini_TTS", "integrates_with", (_ascii_token(r"Gemini[_\s-]+TTS"), _ascii_token(r"Gemini\s+API"), _p(r"صوت\s+Koda"), _ascii_token(r"gemini-[\d.]+-flash-tts"))),
    EntityRule("HeyGen", "integrates_with", (_ascii_token(r"HeyGen"),)),
    EntityRule("VTracer", "uses_stack", (_ascii_token(r"VTracer"),)),
    EntityRule("WebRTC", "uses_stack", (_ascii_token(r"WebRTC"),)),
    EntityRule("Sharp", "uses_stack", (_p(r"مكتبة\s+sharp(?![A-Za-z0-9_])"), _ascii_token(r"sharp(?=\s+(?:image|library|لتحويل|لبناء))"))),
    # --- Commerce, SaaS & Integrations (integrates_with) ---
    EntityRule("WordPress", "integrates_with", (_ascii_token(r"WordPress"), _p(r"ووردبريس"))),
    EntityRule("WooCommerce", "integrates_with", (_ascii_token(r"WooCommerce"), _p(r"ووكومرس"))),
    EntityRule("Shopify", "integrates_with", (_ascii_token(r"Shopify"), _p(r"شوبيفاي"))),
    EntityRule("Salla", "integrates_with", (_ascii_token(r"Salla"), _p(r"منصة\s+سلة|شركاء\s+سلة|أحداث\s+سلة"), _p(r"(?<![\w])سلة(?=\s+(?:Webhook|Partners|App))"))),
    EntityRule("Zid", "integrates_with", (_ascii_token(r"Zid", 0),)),
    EntityRule("Stripe", "integrates_with", (_ascii_token(r"Stripe"),)),
    EntityRule("Paymob", "integrates_with", (_ascii_token(r"Paymob"),)),
    EntityRule("Moyasar", "integrates_with", (_ascii_token(r"Moyasar"), _p(r"ميسر"))),
    EntityRule("AliExpress", "integrates_with", (_ascii_token(r"AliExpress"),)),
    EntityRule("n8n", "integrates_with", (_ascii_token(r"n8n"),)),
    EntityRule("Meta_Graph_API", "integrates_with", (_ascii_token(r"Meta\s+Graph\s+API"), _ascii_token(r"fb_publisher"), _ascii_token(r"Facebook\s+(?:Reel|Page|Graph|Ads)"), _p(r"(?:على|من)\s+فيسبوك|فيسبوك\s+ويوتيوب|لفيسبوك"))),
    EntityRule("WhatsApp_API", "integrates_with", (_ascii_token(r"WhatsApp"), _p(r"واتساب|واتس\s*آب"))),
    EntityRule("Telegram_Bot_API", "integrates_with", (_ascii_token(r"Telegram"), _p(r"تيليجرام|تليجرام"))),
    EntityRule("YouTube", "integrates_with", (_ascii_token(r"YouTube"), _ascii_token(r"yt_publisher"), _p(r"يوتيوب"))),
    EntityRule("Typebot", "integrates_with", (_ascii_token(r"Typebot"),)),
    EntityRule("SIP_Trunk", "integrates_with", (_ascii_token(r"SIP\s+Trunk"), _ascii_token(r"VoIP"))),
    # --- DevOps, Infra, Mobile & AI APIs ---
    EntityRule("Docker", "uses_stack", (_ascii_token(r"Docker|Dockerfile|docker-compose"),)),
    EntityRule("PM2", "uses_stack", (_ascii_token(r"PM2"),)),
    EntityRule("Nginx", "uses_stack", (_ascii_token(r"Nginx"),)),
    EntityRule("Cloudflare", "integrates_with", (_ascii_token(r"Cloudflare"),)),
    EntityRule("Playwright", "uses_stack", (_ascii_token(r"Playwright"),)),
    EntityRule("GitHub", "integrates_with", (_ascii_token(r"GitHub"),)),
    EntityRule("Ollama", "integrates_with", (_ascii_token(r"Ollama"),)),
    EntityRule("MCP_Protocol", "uses_stack", (_ascii_token(r"MCP", 0), _ascii_token(r"Model\s+Context\s+Protocol"))),
    EntityRule("OpenAI_API", "integrates_with", (_ascii_token(r"OpenAI(?:\s+API)?"), _ascii_token(r"openai[-_]gateway"), _p(r"compatible-mode/v1"))),
    EntityRule("Anthropic_API", "integrates_with", (_ascii_token(r"Anthropic"), _p(r"/apps/anthropic"))),
    EntityRule("Qwen_API", "integrates_with", (_ascii_token(r"Qwen(?:\s+Cloud|\s*3(?:\.\d+)?)?"), _ascii_token(r"dashscope"))),
    EntityRule("Android", "uses_stack", (_ascii_token(r"Android"),)),
    EntityRule("Jetpack_Compose", "uses_stack", (_ascii_token(r"Jetpack\s+Compose"),)),
    EntityRule("Tailscale", "integrates_with", (_ascii_token(r"Tailscale"),)),
    EntityRule("MediaMTX", "uses_stack", (_ascii_token(r"MediaMTX"),)),
    # --- Architectural Patterns (adopted_pattern, matched in decisions[] & decisions drawers) ---
    EntityRule("Read_Only_SQLite", "adopted_pattern", (_ascii_token(r"read-only.*\bSQLite|SQLite.*\bread-only"), _p(r"SQLite\s+للقراءة\s+فقط"), _ascii_token(r"PRAGMA\s+query_only|connect_sqlite_ro")), decision_only=True),
    EntityRule("RTL_Arabic_UX", "adopted_pattern", (_ascii_token(r"RTL(?:-friendly)?"), _p(r"من\s+اليمين\s+لليسار|صورة\s+RTL|واجهة\s+عربية")), decision_only=True),
    EntityRule("Auth_RBAC", "adopted_pattern", (_ascii_token(r"RBAC|IDOR|JWT|RLS|OAuth"), _p(r"فحوصات\s+الملكية|صلاحيات\s+(?:المشرف|المستخدم)|المصادقة")), decision_only=True),
    EntityRule("Idempotent_Webhooks", "adopted_pattern", (_ascii_token(r"idempoten(?:t|cy)|Salla\s+Webhook|Webhook"), _p(r"منع\s+الدفع\s+المزدوج|إلغاء\s+طلبات\s+الدفع\s+المفتوحة|عدم\s+التكرار"), _ascii_token(r"reconcil(?:e|iation)")), decision_only=True),
    EntityRule("SEO_Architecture", "adopted_pattern", (_ascii_token(r"SEO|claude-seo|SSR|sitemap"), _p(r"السيو")), decision_only=True),
    EntityRule("Offline_First_Architecture", "adopted_pattern", (_ascii_token(r"zero-CDN|offline|self-contained"), _p(r"محليًا\s+بدل|العمل\s+محليًا|دون\s+تلوث\s+سحابي")), decision_only=True),
    EntityRule("Container_Deployment", "adopted_pattern", (_p(r"Docker.*(?:deploy|نشر|تحديثات)|(?:deploy|نشر|تحديثات).*Docker"), _ascii_token(r"deploy\.sh|VPS"), _p(r"\.next-[ab](?![A-Za-z0-9_])")), decision_only=True),
    EntityRule("Rate_Limiting", "adopted_pattern", (_ascii_token(r"rate[- ]limit(?:ing|er)?"), _p(r"محدّد\s+(?:معدل\s+)?الطلبات|تقييد\s+المعدل")), decision_only=True),
    EntityRule("Secret_Redaction", "adopted_pattern", (_ascii_token(r"redact(?:ion|ed)"), _p(r"تنقيح\s+الأسرار|منع\s+تسرب\s+الأسرار|عدم\s+تسريب")), decision_only=True),
    EntityRule("Multi_Agent_Orchestration", "adopted_pattern", (_ascii_token(r"multi[- ]agent|parallel\s+(?:agents|subagents)"), _p(r"وكيلاً?\s+بالتوازي|وكلاء\s+فحص\s+بالتوازي")), decision_only=True),
)

STACK_RULES: tuple[EntityRule, ...] = tuple(r for r in TAXONOMY_RULES if not r.decision_only)
DECISION_RULES: tuple[EntityRule, ...] = tuple(r for r in TAXONOMY_RULES if r.decision_only)


@dataclass
class _TripleCandidate:
    subject: str
    predicate: str
    obj: str
    source_file: str
    score: float = 0.0
    evidence_ids: set[str] | None = None
    earliest_date: str | None = None
    best_drawer_id: str = ""
    best_drawer_date: str | None = None

    def record_evidence(
        self,
        *,
        evidence_id: str,
        weight: float,
        event_date: str | None,
        drawer_id: str,
    ) -> None:
        if self.evidence_ids is None:
            self.evidence_ids = set()
        if evidence_id not in self.evidence_ids:
            self.evidence_ids.add(evidence_id)
        self.score += weight
        if event_date and (self.earliest_date is None or event_date < self.earliest_date):
            self.earliest_date = event_date
        if drawer_id:
            if not self.best_drawer_id:
                self.best_drawer_id = drawer_id
                self.best_drawer_date = event_date
            elif event_date and (self.best_drawer_date is None or event_date < self.best_drawer_date):
                self.best_drawer_id = drawer_id
                self.best_drawer_date = event_date


def _date_day(iso: str | None) -> str | None:
    if not iso:
        return None
    norm = normalize_timestamp(iso)
    if norm:
        return norm[:10]
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", str(iso).strip())
    return m.group(1) if m else None


def _clean_title_for_scan(title: str | None) -> str:
    text = str(title or "").strip()
    if not text:
        return ""
    text = _IDE_FILE_TAG_RE.sub(" ", text)
    return " ".join(text.split())


def _strip_negated_clauses(text: str) -> str:
    if not text:
        return ""
    return _NEGATED_CLAUSE_RE.sub(" ", text)


def _match_rules(text: str, rules: tuple[EntityRule, ...]) -> list[EntityRule]:
    if not text:
        return []
    cleaned = _strip_negated_clauses(text)
    matched: list[EntityRule] = []
    for rule in rules:
        if any(pat.search(cleaned) for pat in rule.patterns):
            matched.append(rule)
    return matched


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


def _load_sessions_ro(
    db_path: Path,
    *,
    proj_filter: set[str] | None = None,
) -> list[dict[str, Any]]:
    if not db_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with connect_sqlite_ro(db_path) as conn:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "sessions" not in tables:
            return []
        for row in conn.execute(
            """
            SELECT session_key, source, project_id, wing, project_status, raw_project,
                   title, title_source, started_at, last_activity_at, fs_mtime_hint,
                   summary_json_ref, summary_text, drawer_id
            FROM sessions
            WHERE is_subagent = 0
            ORDER BY COALESCE(started_at, last_activity_at, fs_mtime_hint, '') ASC, session_key ASC
            """
        ):
            d = dict(row)
            wing = normalize_wing_name(str(d.get("wing") or d.get("project_id") or ""))
            if not wing or d.get("project_status") != "mapped" or wing == "unmapped":
                continue
            if proj_filter and wing not in proj_filter and (d.get("project_id") or "") not in proj_filter:
                continue
            d["_wing"] = wing
            rows.append(d)
    return rows


def _build_wing_workspace_map(
    resolver: ProjectResolver,
    session_rows: list[dict[str, Any]],
) -> dict[str, str]:
    wing_paths: dict[str, str] = {}
    for entry in resolver.projects.values():
        wing = normalize_wing_name(str(entry.get("wing") or entry.get("project_id") or ""))
        paths = entry.get("paths") or []
        if wing and paths:
            norm = normalize_raw_project_path(str(paths[0]))
            if norm:
                wing_paths[wing] = norm
    for row in session_rows:
        w = row["_wing"]
        if w not in wing_paths and row.get("raw_project"):
            norm = normalize_raw_project_path(str(row["raw_project"]))
            if norm:
                wing_paths[w] = norm
    return wing_paths


def _fetch_mempalace_context(
    mp: MemPalaceClient,
    *,
    proj_filter: set[str] | None = None,
) -> tuple[bool, list[dict[str, Any]], list[dict[str, Any]]]:
    """Fetch MemPalace decisions drawers and existing tunnels when reachable."""
    try:
        mp.status()
    except MemPalaceError:
        return False, [], []

    decisions: list[dict[str, Any]] = []
    try:
        offset = 0
        while True:
            page = mp.list_drawers(room="decisions", limit=100, offset=offset)
            drawers = page.get("drawers") or []
            for d in drawers:
                meta = d.get("metadata") or {}
                wing = normalize_wing_name(str(d.get("wing") or meta.get("wing") or ""))
                if not wing or wing == PILOT_WING:
                    continue
                if proj_filter and wing not in proj_filter:
                    continue
                did = str(d.get("drawer_id") or "")
                content = str(d.get("content_preview") or "")
                if did:
                    try:
                        full = mp.get_drawer(did)
                        if full.get("content"):
                            content = str(full["content"])
                    except MemPalaceError:
                        pass
                decisions.append(
                    {
                        "drawer_id": did,
                        "wing": wing,
                        "content": content,
                        "filed_at": meta.get("filed_at") or meta.get("last_modified"),
                    }
                )
            total = int(page.get("total") or 0)
            offset += len(drawers)
            if not drawers or offset >= total:
                break
    except MemPalaceError:
        pass

    tunnels: list[dict[str, Any]] = []
    try:
        tunnels = mp.list_tunnels()
    except MemPalaceError:
        tunnels = []

    return True, decisions, tunnels


def _load_existing_triples_ro(kg_db: Path) -> set[tuple[str, str, str]]:
    existing: set[tuple[str, str, str]] = set()
    if not kg_db.is_file():
        return existing
    try:
        with connect_sqlite_ro(kg_db) as conn:
            tables = {
                r[0]
                for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            if "triples" not in tables:
                return existing
            if "entities" in tables:
                rows = conn.execute(
                    """
                    SELECT t.subject, COALESCE(s.name, t.subject) AS sub_name,
                           t.predicate,
                           t.object, COALESCE(o.name, t.object) AS obj_name
                    FROM triples t
                    LEFT JOIN entities s ON t.subject = s.id
                    LEFT JOIN entities o ON t.object = o.id
                    WHERE t.valid_to IS NULL
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT subject, subject AS sub_name, predicate, object, object AS obj_name
                    FROM triples
                    WHERE valid_to IS NULL
                    """
                ).fetchall()
            for r in rows:
                pred = str(r["predicate"] or "").strip().lower().replace(" ", "_")
                if not pred:
                    continue
                for s_val in (str(r["subject"] or ""), str(r["sub_name"] or "")):
                    for o_val in (str(r["object"] or ""), str(r["obj_name"] or "")):
                        s_clean = s_val.strip().lower()
                        o_clean = o_val.strip().lower()
                        if s_clean and o_clean:
                            existing.add((s_clean, pred, o_clean))
    except (sqlite3.Error, OSError):
        return existing
    return existing


def _augment_existing_triples_via_mcp(
    mp: MemPalaceClient,
    subjects: list[str],
    existing: set[tuple[str, str, str]],
) -> None:
    for subj in subjects:
        try:
            resp = mp.kg_query(entity=subj, direction="outgoing")
        except MemPalaceError:
            continue
        facts = resp.get("active_facts")
        if facts is None:
            facts = [f for f in (resp.get("facts") or []) if not f.get("valid_to")]
        for f in facts or []:
            if not isinstance(f, dict) or f.get("valid_to"):
                continue
            s = str(f.get("subject") or subj).strip().lower()
            p = str(f.get("predicate") or "").strip().lower().replace(" ", "_")
            o = str(f.get("object") or "").strip().lower()
            if s and p and o:
                existing.add((s, p, o))


def _extract_existing_tunnel_pairs(tunnels: list[dict[str, Any]]) -> set[tuple[str, str]]:
    pairs: set[tuple[str, str]] = set()
    for t in tunnels or []:
        if not isinstance(t, dict):
            continue
        src = t.get("source") or {}
        tgt = t.get("target") or {}
        wa = normalize_wing_name(str(src.get("wing") or t.get("wing_a") or t.get("source_wing") or ""))
        wb = normalize_wing_name(str(tgt.get("wing") or t.get("wing_b") or t.get("target_wing") or ""))
        if wa and wb and wa != wb:
            pairs.add((min(wa, wb), max(wa, wb)))
    return pairs


def _collect_wing_candidates(
    session_rows: list[dict[str, Any]],
    decision_drawers: list[dict[str, Any]],
    wing_workspace_map: dict[str, str],
) -> tuple[dict[str, dict[tuple[str, str], _TripleCandidate]], dict[str, str]]:
    """Aggregate candidate triples per wing and best drawer ID per wing."""
    by_wing: dict[str, dict[tuple[str, str], _TripleCandidate]] = {}
    wing_best_drawer: dict[str, str] = {}

    def _add_hit(
        *,
        wing: str,
        predicate: str,
        obj: str,
        evidence_id: str,
        weight: float,
        event_date: str | None,
        drawer_id: str,
    ) -> None:
        bucket = by_wing.setdefault(wing, {})
        key = (predicate, obj)
        cand = bucket.get(key)
        if cand is None:
            cand = _TripleCandidate(
                subject=wing,
                predicate=predicate,
                obj=obj,
                source_file=wing_workspace_map.get(wing, ""),
            )
            bucket[key] = cand
        cand.record_evidence(
            evidence_id=evidence_id,
            weight=weight,
            event_date=event_date,
            drawer_id=drawer_id,
        )

    for row in session_rows:
        wing = row["_wing"]
        skey = row["session_key"]
        drawer_id = str(row.get("drawer_id") or "").strip()
        if drawer_id and wing not in wing_best_drawer:
            wing_best_drawer[wing] = drawer_id
        event_date = (
            _date_day(row.get("started_at"))
            or _date_day(row.get("last_activity_at"))
            or _date_day(row.get("fs_mtime_hint"))
        )

        # 1. Agent Client Workflow Fact (developed_with)
        client_entity = CLIENT_ENTITY_BY_SOURCE.get(str(row.get("source") or "").strip().lower())
        if client_entity:
            _add_hit(
                wing=wing,
                predicate="developed_with",
                obj=client_entity,
                evidence_id=f"session:{skey}:client",
                weight=3.0,
                event_date=event_date,
                drawer_id=drawer_id,
            )

        # 2. Scan session title (cleaned of noisy IDE file path tags)
        clean_title = _clean_title_for_scan(row.get("title"))
        for rule in _match_rules(clean_title, STACK_RULES):
            _add_hit(
                wing=wing,
                predicate=rule.predicate,
                obj=rule.canonical,
                evidence_id=f"session:{skey}",
                weight=1.25,
                event_date=event_date,
                drawer_id=drawer_id,
            )

        # 3. Scan summary.json (or summary_text fallback)
        sobj = _read_summary_json(row.get("summary_json_ref"))
        if sobj:
            segments: list[tuple[str, float, bool]] = []
            if sobj.get("summary"):
                segments.append((str(sobj["summary"]), 1.0, False))
            for out in sobj.get("outcomes") or []:
                if out:
                    segments.append((str(out), 1.0, False))
            for item in sobj.get("open_items") or []:
                if item:
                    segments.append((str(item), 0.5, False))
            for dec in sobj.get("decisions") or []:
                if not isinstance(dec, dict):
                    continue
                dec_text = " ".join(
                    p for p in (str(dec.get("decision") or ""), str(dec.get("reason") or "")) if p
                )
                if dec_text:
                    segments.append((dec_text, 2.0, True))

            seen_session_entities: set[tuple[str, str]] = set()
            for text, weight, is_decision in segments:
                for rule in _match_rules(text, STACK_RULES):
                    already = (rule.predicate, rule.canonical) in seen_session_entities
                    seg_w = weight * 0.25 if already else weight
                    seen_session_entities.add((rule.predicate, rule.canonical))
                    _add_hit(
                        wing=wing,
                        predicate=rule.predicate,
                        obj=rule.canonical,
                        evidence_id=f"session:{skey}",
                        weight=seg_w,
                        event_date=event_date,
                        drawer_id=drawer_id,
                    )
                if is_decision:
                    for rule in _match_rules(text, DECISION_RULES):
                        _add_hit(
                            wing=wing,
                            predicate=rule.predicate,
                            obj=rule.canonical,
                            evidence_id=f"session:{skey}",
                            weight=weight,
                            event_date=event_date,
                            drawer_id=drawer_id,
                        )
        elif row.get("summary_text"):
            for rule in _match_rules(str(row["summary_text"]), STACK_RULES):
                _add_hit(
                    wing=wing,
                    predicate=rule.predicate,
                    obj=rule.canonical,
                    evidence_id=f"session:{skey}",
                    weight=1.0,
                    event_date=event_date,
                    drawer_id=drawer_id,
                )

    # 4. MemPalace decisions room drawers
    for d in decision_drawers:
        wing = d["wing"]
        did = str(d.get("drawer_id") or "").strip()
        d_date = _date_day(d.get("filed_at"))
        content = str(d.get("content") or "")
        for rule in _match_rules(content, TAXONOMY_RULES):
            _add_hit(
                wing=wing,
                predicate=rule.predicate,
                obj=rule.canonical,
                evidence_id=f"mpdec:{did}",
                weight=2.0,
                event_date=d_date,
                drawer_id=did,
            )

    return by_wing, wing_best_drawer


def _select_top_wing_triples(
    by_wing: dict[str, dict[tuple[str, str], _TripleCandidate]],
    *,
    max_per_wing: int,
) -> list[_TripleCandidate]:
    selected: list[_TripleCandidate] = []
    for wing in sorted(by_wing.keys()):
        cands = list(by_wing[wing].values())
        client_cands = sorted(
            (c for c in cands if c.predicate == "developed_with"),
            key=lambda c: (-c.score, c.earliest_date or "9999-99-99", c.obj),
        )
        tech_cands = sorted(
            (c for c in cands if c.predicate != "developed_with"),
            key=lambda c: (
                -c.score,
                -len(c.evidence_ids or ()),
                _PREDICATE_ORDER.get(c.predicate, 9),
                c.earliest_date or "9999-99-99",
                c.obj,
            ),
        )
        keep_clients = client_cands[:3]
        remaining_slots = max(0, max_per_wing - len(keep_clients))
        wing_selected = keep_clients + tech_cands[:remaining_slots]
        selected.extend(wing_selected)
    return selected


def _plan_cross_wing_tunnels(
    planned_triples: list[_TripleCandidate],
    wing_best_drawer: dict[str, str],
    *,
    max_per_wing: int = DEFAULT_MAX_TUNNELS_PER_WING,
    max_total: int = DEFAULT_MAX_TUNNELS_TOTAL,
    min_shared: int = MIN_SHARED_ENTITIES_FOR_TUNNEL,
) -> list[dict[str, Any]]:
    wing_entities: dict[str, set[str]] = {}
    for tr in planned_triples:
        if tr.predicate == "developed_with" or tr.obj in EXCLUDED_TUNNEL_ENTITIES:
            continue
        wing_entities.setdefault(tr.subject, set()).add(tr.obj)

    active_wings = sorted(w for w, ents in wing_entities.items() if ents)
    n_wings = len(active_wings)
    if n_wings < 2:
        return []

    df: dict[str, int] = {}
    for ents in wing_entities.values():
        for ent in ents:
            df[ent] = df.get(ent, 0) + 1
    idf = {ent: math.log((n_wings + 1.0) / (cnt + 0.5)) + 1.0 for ent, cnt in df.items()}

    candidates: list[dict[str, Any]] = []
    for i, wa in enumerate(active_wings):
        ents_a = wing_entities[wa]
        for wb in active_wings[i + 1 :]:
            shared = sorted(ents_a & wing_entities[wb], key=lambda e: (-idf[e], e))
            if len(shared) < min_shared:
                continue
            score = round(sum(idf[e] for e in shared), 4)
            label_items = shared[:5]
            label = "shared stack: " + ", ".join(label_items)
            if len(shared) > 5:
                label += f" (+{len(shared) - 5})"
            candidates.append(
                {
                    "source_wing": wa,
                    "target_wing": wb,
                    "shared_entities": shared,
                    "score": score,
                    "label": label,
                    "source_drawer_id": wing_best_drawer.get(wa, ""),
                    "target_drawer_id": wing_best_drawer.get(wb, ""),
                }
            )

    candidates.sort(
        key=lambda c: (-c["score"], -len(c["shared_entities"]), c["source_wing"], c["target_wing"])
    )

    chosen: list[dict[str, Any]] = []
    per_wing_count: dict[str, int] = {}
    for cand in candidates:
        if len(chosen) >= max_total:
            break
        wa, wb = cand["source_wing"], cand["target_wing"]
        if per_wing_count.get(wa, 0) >= max_per_wing or per_wing_count.get(wb, 0) >= max_per_wing:
            continue
        chosen.append(cand)
        per_wing_count[wa] = per_wing_count.get(wa, 0) + 1
        per_wing_count[wb] = per_wing_count.get(wb, 0) + 1

    return chosen


def _sample_triples_across_wings(
    records: list[dict[str, Any]],
    limit: int = 36,
) -> list[dict[str, Any]]:
    by_wing: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        by_wing.setdefault(rec["subject"], []).append(rec)
    wings = sorted(by_wing.keys())
    for w in wings:
        # Showcase stack/platform/pattern triples before client workflow triples
        by_wing[w].sort(key=lambda r: (r["predicate"] == "developed_with", -r["score"], r["object"]))
    sampled: list[dict[str, Any]] = []
    idx = 0
    while len(sampled) < limit:
        added_any = False
        for w in wings:
            bucket = by_wing[w]
            if idx < len(bucket):
                sampled.append(bucket[idx])
                added_any = True
                if len(sampled) >= limit:
                    break
        if not added_any:
            break
        idx += 1
    return sampled


def sync_knowledge_graph(
    config: ArchiveConfig,
    *,
    projects: list[str] | None = None,
    dry_run: bool = False,
    palace_dir: Path | None = None,
    client: MemPalaceClient | None = None,
    max_triples_per_wing: int = DEFAULT_MAX_TRIPLES_PER_WING,
) -> dict[str, Any]:
    """Synchronize canonical stack, platform, workflow, decision triples & cross-wing tunnels.

    Reads ``archive.sqlite`` and ``knowledge_graph.sqlite3`` strictly read-only, extracts
    canonical entities from session summaries/titles and MemPalace ``decisions`` drawers,
    and writes missing triples and explicit tunnels solely through ``MemPalaceClient``.
    100% idempotent: existing triples and tunnels are skipped without duplication.
    """
    resolver = ProjectResolver(config.projects_map_path) if config.projects_map_path.is_file() else None
    proj_filter = (
        {resolver.resolve_filter(p) for p in projects}
        if projects and resolver
        else ({normalize_wing_name(p) for p in projects} if projects else None)
    )

    ws_root = config.archive_root.parent
    p_dir = palace_dir or (ws_root / "palace")
    kg_db = p_dir / "knowledge_graph.sqlite3"
    mp = client or MemPalaceClient(url=config.mcp_url, timeout=20)

    session_rows = _load_sessions_ro(config.db_path, proj_filter=proj_filter)
    wing_workspace_map = (
        _build_wing_workspace_map(resolver, session_rows)
        if resolver
        else {
            r["_wing"]: normalize_raw_project_path(str(r.get("raw_project") or ""))
            for r in session_rows
            if r.get("raw_project")
        }
    )

    mp_available, decision_drawers, raw_existing_tunnels = _fetch_mempalace_context(
        mp, proj_filter=proj_filter
    )

    by_wing, wing_best_drawer = _collect_wing_candidates(
        session_rows, decision_drawers, wing_workspace_map
    )
    planned_cands = _select_top_wing_triples(by_wing, max_per_wing=max_triples_per_wing)
    planned_tunnels = _plan_cross_wing_tunnels(planned_cands, wing_best_drawer)

    # Deduplication state: combine read-only local KG SQLite + live MCP kg_query
    existing_triples = _load_existing_triples_ro(kg_db)
    planned_subjects = sorted({c.subject for c in planned_cands})
    if mp_available and planned_subjects:
        _augment_existing_triples_via_mcp(mp, planned_subjects, existing_triples)
    existing_tunnel_pairs = _extract_existing_tunnel_pairs(raw_existing_tunnels)

    triples_added = 0
    triples_skipped_existing = 0
    triple_records: list[dict[str, Any]] = []
    warnings: list[str] = []

    if not dry_run and not mp_available and (planned_cands or planned_tunnels):
        raise MemPalaceError(
            f"MemPalace server at {mp.url} is unreachable; cannot execute live sync-kg"
        )

    for cand in planned_cands:
        key = (cand.subject.lower(), cand.predicate.lower(), cand.obj.lower())
        if key in existing_triples:
            triples_skipped_existing += 1
            status = "skipped_existing"
        elif dry_run:
            status = "would_add"
        else:
            mp.kg_add(
                subject=cand.subject,
                predicate=cand.predicate,
                obj=cand.obj,
                valid_from=cand.earliest_date,
                source_drawer_id=cand.best_drawer_id,
                source_file=cand.source_file,
            )
            existing_triples.add(key)
            triples_added += 1
            status = "added"

        triple_records.append(
            {
                "subject": cand.subject,
                "predicate": cand.predicate,
                "object": cand.obj,
                "valid_from": cand.earliest_date,
                "source_drawer_id": cand.best_drawer_id,
                "source_file": cand.source_file,
                "evidence_count": len(cand.evidence_ids or ()),
                "score": round(cand.score, 2),
                "status": status,
            }
        )

    tunnels_added = 0
    tunnels_skipped_existing = 0
    tunnels_skipped_unpublished = 0
    tunnel_records: list[dict[str, Any]] = []

    for tun in planned_tunnels:
        wa, wb = tun["source_wing"], tun["target_wing"]
        pair = (min(wa, wb), max(wa, wb))
        if pair in existing_tunnel_pairs:
            tunnels_skipped_existing += 1
            status = "skipped_existing"
        elif dry_run:
            status = "would_add"
        else:
            try:
                mp.create_tunnel(
                    source_wing=wa,
                    source_room=config.room,
                    target_wing=wb,
                    target_room=config.room,
                    label=tun["label"],
                    source_drawer_id=tun["source_drawer_id"],
                    target_drawer_id=tun["target_drawer_id"],
                )
                existing_tunnel_pairs.add(pair)
                tunnels_added += 1
                status = "added"
            except MemPalaceError as exc:
                if "does not exist in wing" in str(exc):
                    tunnels_skipped_unpublished += 1
                    status = "skipped_unpublished_room"
                    warnings.append(f"Skipped tunnel {wa} <-> {wb}: {exc}")
                else:
                    raise

        tunnel_records.append(
            {
                "source_wing": wa,
                "source_room": config.room,
                "target_wing": wb,
                "target_room": config.room,
                "label": tun["label"],
                "shared_entities": tun["shared_entities"],
                "score": tun["score"],
                "status": status,
            }
        )

    entities_discovered = sorted({c.obj for c in planned_cands})
    wings_scanned = sorted(
        {r["_wing"] for r in session_rows} | {d["wing"] for d in decision_drawers}
    )

    return {
        "dry_run": dry_run,
        "mempalace_available": mp_available,
        "sessions_scanned": len(session_rows),
        "decisions_drawers_scanned": len(decision_drawers),
        "wings_scanned": len(wings_scanned),
        "triples_planned": len(planned_cands),
        "triples_added": triples_added,
        "triples_skipped_existing": triples_skipped_existing,
        "tunnels_planned": len(planned_tunnels),
        "tunnels_added": tunnels_added,
        "tunnels_skipped_existing": tunnels_skipped_existing,
        "tunnels_skipped_unpublished": tunnels_skipped_unpublished,
        "entities_discovered": entities_discovered,
        "sample_triples": _sample_triples_across_wings(triple_records, limit=36),
        "sample_tunnels": tunnel_records[:30],
        "warnings": warnings,
    }
