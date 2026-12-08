"""Atomic artifact renderers for session files, searchable MemPalace text, index, and reports."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .redact import redact_searchable_output
from .utils import utc_now_iso, write_json_atomic, write_text_atomic

TITLE_SOURCE_AR = {
    "original": "أصلي",
    "generated": "مولّد",
    "fallback": "احتياطي",
}


def render_summary_markdown(
    session_row: dict[str, Any],
    summary_obj: dict[str, Any],
) -> str:
    title = session_row["title"] or session_row["session_key"]
    origin_ar = TITLE_SOURCE_AR.get(session_row.get("title_source") or "fallback", "احتياطي")
    started = session_row.get("started_at") or "غير متاح"
    ended = session_row.get("last_activity_at") or "غير متاح"
    project_label = session_row.get("project_id") or "غير مصنّف (قيد المراجعة)"
    wing_label = session_row.get("wing") or "غير محدد"
    extraction_label = (
        f"جزئي ({session_row.get('partial_reason') or session_row.get('extraction_mode')})"
        if session_row.get("is_partial")
        else f"كامل ({session_row.get('extraction_mode')})"
    )

    lines = [
        f"# {title}",
        "",
        summary_obj["summary"],
        "",
        "## بيانات السيشن",
        f"- مفتاح السيشن: `{session_row['session_key']}`",
        f"- المصدر: `{session_row['source']}`",
        f"- المشروع: `{project_label}` (wing: `{wing_label}`)",
        f"- نوع العنوان: {origin_ar} (`{session_row.get('title_source')}`)",
        f"- أول وآخر رسالة مستخرجة: `{started}` — `{ended}`",
        f"- حالة الاستخراج: {extraction_label}",
        f"- عدد الرسائل المستخرجة: {session_row.get('turn_count', 0)} (مستخدم: {session_row.get('user_turns', 0)}، مساعد: {session_row.get('assistant_turns', 0)})",
        f"- رسائل الاستدلال: {', '.join(summary_obj.get('source_turns') or [])}",
    ]
    if session_row.get("redaction_applied"):
        lines.append(f"- تنقيح قبل التلخيص: نعم ({session_row.get('redaction_notes')})")
    if session_row.get("subagent_count"):
        lines.append(f"- جلسات فرعية مرتبطة (subagents): {session_row['subagent_count']}")
    lines.append("- [ملف الرسائل المحلية](transcript.json)")
    lines.append("- [البيانات الوصفية](meta.json)")

    outcomes = summary_obj.get("outcomes") or []
    if outcomes:
        lines.extend(["", "## النتائج والمخرجات"])
        for o in outcomes:
            lines.append(f"- {o}")

    decisions = summary_obj.get("decisions") or []
    if decisions:
        lines.extend(["", "## القرارات"])
        for d in decisions:
            reason = f" — السبب: {d['reason']}" if d.get("reason") else ""
            turns = f" (الرسائل: {', '.join(d['source_turns'])})" if d.get("source_turns") else ""
            lines.append(f"- {d['decision']}{reason}{turns}")

    open_items = summary_obj.get("open_items") or []
    if open_items:
        lines.extend(["", "## نقاط مفتوحة / غير محسومة"])
        for item in open_items:
            lines.append(f"- {item}")

    lines.append("")
    return "\n".join(lines)


def build_mempalace_drawer_content(
    session_row: dict[str, Any],
    summary_obj: dict[str, Any],
    *,
    max_chars: int = 780,
) -> str:
    """Build a compact, single-chunk (<= 780 chars) redacted searchable card for MemPalace.

    MemPalace 3.12.0 auto-chunks any drawer longer than 800 characters. Keeping the
    searchable card under ``max_chars`` ensures 1 session = 1 MemPalace drawer so
    every search result carries title, session_key, dates, source, summary, and the
    exact local archive reference without splitting across chunks. Full outcomes,
    decisions, and open items remain in local ``summary.md`` and ``summary.json``.
    """
    title = redact_searchable_output(session_row["title"] or session_row["session_key"])[:110]
    origin_ar = TITLE_SOURCE_AR.get(session_row.get("title_source") or "fallback", "احتياطي")
    started = (session_row.get("started_at") or "unknown")[:19]
    ended = (session_row.get("last_activity_at") or "unknown")[:19]
    ext_tag = f"جزئي:{session_row.get('partial_reason')}" if session_row.get("is_partial") else "كامل"
    summary_ref = session_row.get("summary_md_ref") or session_row.get("transcript_ref") or ""
    transcript_ref = session_row.get("transcript_ref") or ""

    header = "\n".join(
        [
            f"العنوان: {title}",
            f"session_key: {session_row['session_key']} | {session_row['source']} | {origin_ar} | {ext_tag}",
            f"المشروع: {session_row.get('project_id') or 'unmapped'} | التاريخ: {started} — {ended}",
        ]
    )
    if summary_ref and transcript_ref and Path(summary_ref).parent == Path(transcript_ref).parent:
        footer = f"المرجع: {summary_ref} (+ transcript.json)"
    elif summary_ref and transcript_ref:
        footer = f"المرجع: {summary_ref}\nالنص: {transcript_ref}"
    else:
        footer = f"المرجع: {summary_ref or transcript_ref}"

    # Budget remaining space for redacted Arabic summary (+ brief decision/outcome cues if room)
    budget = max(120, max_chars - len(header) - len(footer) - 12)
    summary_clean = redact_searchable_output(" ".join(summary_obj["summary"].split()))
    if len(summary_clean) > budget:
        summary_clean = summary_clean[: budget - 1].rstrip() + "…"
    else:
        rem = budget - len(summary_clean)
        extras: list[str] = []
        for d in summary_obj.get("decisions") or []:
            dec = redact_searchable_output(" ".join(str(d.get("decision") or "").split()))
            if dec:
                extras.append(dec)
        if extras and rem > 30:
            cue = " | قرارات: " + "؛ ".join(extras)
            if len(cue) > rem:
                cue = cue[: rem - 1].rstrip() + "…"
            summary_clean = summary_clean + cue

    return f"{header}\nالملخص: {summary_clean}\n{footer}"


def write_batch_index_markdown(
    rows: list[dict[str, Any]],
    index_path: Path,
    archive_root: Path,
    *,
    heading: str = "فهرس أرشيف السيشنز",
) -> Path:
    lines = [
        f"# {heading}",
        "",
        f"آخر تحديث: `{utc_now_iso()}` — عدد السجلات: **{len(rows)}**",
        "",
        "| المشروع (wing) | المصدر | التاريخ | السيشن | نوع العنوان | الحالة | الاستخراج | Drawer ID |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        title = " ".join((r.get("title") or r["session_key"]).split())
        title = title.replace("|", " ").replace("[", "(").replace("]", ")")
        origin_ar = TITLE_SOURCE_AR.get(r.get("title_source") or "fallback", "احتياطي")
        date_short = str(r.get("started_at") or r.get("last_activity_at") or "—")[:10]
        ref = r.get("summary_md_ref") or r.get("transcript_ref") or ""
        if ref:
            try:
                rel = Path(ref).resolve().relative_to(index_path.parent.resolve()).as_posix()
                link = f"[{title}]({rel})"
            except ValueError:
                link = f"[{title}]({Path(ref).as_posix()})"
        else:
            link = title
        ext = "جزئي" if r.get("is_partial") else (r.get("extraction_mode") or "—")
        did = f"`{r['drawer_id']}`" if r.get("drawer_id") else "—"
        wing = r.get("wing") or "unmapped"
        lines.append(
            f"| `{wing}` | `{r['source']}` | `{date_short}` | {link} | {origin_ar} | `{r['status']}` | {ext} | {did} |"
        )
    write_text_atomic(index_path, "\n".join(lines) + "\n")
    return index_path


def write_report_files(
    counts: dict[str, Any],
    report_dir: Path,
    *,
    index_path: Path,
    extra: dict[str, Any] | None = None,
) -> tuple[Path, Path]:
    report_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": utc_now_iso(),
        "index_path": str(index_path),
        "counts": counts,
        "extra": extra or {},
    }
    json_path = report_dir / "latest-report.json"
    md_path = report_dir / "latest-report.md"
    write_json_atomic(json_path, payload)

    by_status = counts.get("by_status") or {}
    lines = [
        "# Session Archive Report",
        "",
        f"- Generated at: `{payload['generated_at']}`",
        f"- Batch index path: `{index_path}`",
        f"- Total tracked sessions: **{counts.get('total', 0)}**",
        "",
        "## Status Breakdown",
        "",
        "| Status | Count |",
        "|---|---:|",
    ]
    for k, v in sorted(by_status.items()):
        lines.append(f"| `{k}` | {v} |")

    lines.extend(
        [
            "",
            "## By Source",
            "",
            "| Source | Total | Top-Level | Indexed | Awaiting Summary | Summary Ready | Partial | Needs Export | Failed |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for src, s in (counts.get("by_source") or {}).items():
        lines.append(
            f"| `{src}` | {s['total']} | {s['top_level']} | {s['indexed']} | {s['awaiting_summary']} | "
            f"{s['summary_ready']} | {s['partial']} | {s['needs_export']} | {s['failed']} |"
        )

    lines.extend(
        [
            "",
            "## By Project / Wing",
            "",
            "| Project | Wing | Mapping | Total | Indexed | Awaiting Summary | Partial | Needs Export |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for p in counts.get("by_project") or []:
        lines.append(
            f"| `{p['project_id']}` | `{p['wing'] or '-'}` | `{p['project_status']}` | "
            f"{p['total']} | {p['indexed']} | {p['awaiting_summary']} | {p['partial']} | {p['needs_export']} |"
        )

    if counts.get("partial_reasons"):
        lines.extend(["", "## Partial Extraction Reasons", ""])
        for reason, cnt in sorted(counts["partial_reasons"].items()):
            lines.append(f"- `{reason}`: {cnt}")

    if counts.get("needs_export_reasons"):
        lines.extend(["", "## Needs Export Reasons", ""])
        for reason, cnt in sorted(counts["needs_export_reasons"].items()):
            lines.append(f"- `{reason}`: {cnt}")

    if extra:
        lines.extend(["", "## Run Details", "", "```json", json.dumps(extra, ensure_ascii=False, indent=2), "```"])

    write_text_atomic(md_path, "\n".join(lines) + "\n")
    return md_path, json_path
