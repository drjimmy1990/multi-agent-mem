"""Strict secret/PII redaction and excerpt preparation before model summarization."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# Strip system/agent wrapper tags that are boilerplate instructions, not user conversation
WRAPPER_TAG_RE = re.compile(
    r"<(system-reminder|environment_context|INSTRUCTIONS|user_instructions|"
    r"permissions instructions|EXTREMELY_IMPORTANT|RULE(?:\[[^\]]*\])?|"
    r"ADDITIONAL_METADATA|SYSTEM_MESSAGE)[^>]*>.*?</\1>",
    re.S | re.I,
)

UUID_OR_SESSION_KEY_RE = re.compile(
    r"^(?:(?:antigravity(?:-ide|-cli)?|codex|claude)_)?[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$",
    re.I,
)
LONG_BLOB_CANDIDATE_RE = re.compile(r"(?<![A-Za-z0-9_/-])[A-Za-z0-9+/=_-]{36,}(?![A-Za-z0-9_/-])")


def _replace_high_entropy_blob(match: re.Match[str]) -> str:
    tok = match.group(0)
    if UUID_OR_SESSION_KEY_RE.fullmatch(tok):
        return tok
    # Skip snake_case / kebab-case English identifiers without digits
    if re.fullmatch(r"[a-z]+(?:[_-][a-z]+)+", tok, re.I):
        return tok
    has_digit = any(c.isdigit() for c in tok)
    has_alpha = any(c.isalpha() for c in tok)
    has_upper = any(c.isupper() for c in tok)
    has_lower = any(c.islower() for c in tok)
    # High-entropy secret: hex >= 40 chars OR mixed-case alphanumeric+digits >= 36 chars
    if re.fullmatch(r"[0-9a-fA-F]{40,}", tok) or (has_digit and has_alpha and (has_upper and has_lower or "+" in tok or "/" in tok or "=" in tok)):
        return "[REDACTED_TOKEN]"
    return tok


SECRET_PATTERNS: list[tuple[str, re.Pattern[str], Any]] = [
    (
        "private_key_block",
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----", re.S),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        "connection_string",
        re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|amqp|mssql)://[^\s'\"<>]+"),
        "[REDACTED_CONN_URI]",
    ),
    (
        "bearer_or_auth_header",
        re.compile(r"(?i)\b(Bearer|Basic|Token)\s+[A-Za-z0-9._~+/=-]{12,}"),
        r"\1 [REDACTED_TOKEN]",
    ),
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
        "[REDACTED_JWT]",
    ),
    (
        "provider_api_key",
        re.compile(
            r"\b(?:sk-[A-Za-z0-9_-]{16,}|sk-proj-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,}|"
            r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{12,}|"
            r"AKIA[0-9A-Z]{16}|ya29\.[0-9A-Za-z_-]{20,}|EA[A-Za-z0-9]{24,})\b"
        ),
        "[REDACTED_API_KEY]",
    ),
    (
        "kv_secret",
        re.compile(
            r"(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|"
            r"password|passwd|pwd|private[_-]?key|auth[_-]?token|session[_-]?token|cookie|x-api-key)\s*"
            r"([=:]\s*)(['\"]?)[^\s'\",;}{]{6,}\3"
        ),
        r"\1\2[REDACTED_SECRET]",
    ),
    (
        "url_query_secret",
        re.compile(r"(?i)([?&](?:key|api_key|apikey|token|access_token|secret|sig|signature|password|auth)=)[^&\s]+"),
        r"\1[REDACTED]",
    ),
    (
        "email_address",
        re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
        "[REDACTED_EMAIL]",
    ),
    (
        "long_secret_blob",
        LONG_BLOB_CANDIDATE_RE,
        _replace_high_entropy_blob,
    ),
    (
        "card_or_long_digits",
        re.compile(r"(?<![A-Za-z0-9_-])(?:\d[ -]?){13,19}(?![A-Za-z0-9_-])"),
        "[REDACTED_NUMBER]",
    ),
    (
        "long_numeric_id",
        re.compile(r"(?<![A-Za-z0-9_-])\d{9,}(?![A-Za-z0-9_-])"),
        "[REDACTED_DIGITS]",
    ),
]

SENSITIVE_LINE_RE = re.compile(
    r"(?i)(?:كلمة السر|كلمة المرور|-----BEGIN|authorization:\s*|set-cookie:|cookie:\s*|"
    r"GEMINI_API_KEY|OPENAI_API_KEY|ANTHROPIC_API_KEY|DATABASE_URL|SMTP_PASS|JWT_SECRET)"
)
CODE_FENCE_RE = re.compile(r"```.*?(?:```|$)", re.S)


@dataclass
class RedactionResult:
    text: str
    redacted: bool
    reasons: list[str]


def redact_text(text: str, omit_code_blocks: bool = True) -> RedactionResult:
    """Redact credentials, tokens, private keys, emails, long numeric IDs, and sensitive lines."""
    reasons: list[str] = []
    out = text

    stripped = WRAPPER_TAG_RE.sub("", out)
    if stripped != out:
        out = stripped

    if omit_code_blocks:
        no_code = CODE_FENCE_RE.sub("[code omitted]", out)
        if no_code != out:
            out = no_code
            reasons.append("code_blocks_omitted")

    for label, pattern, repl in SECRET_PATTERNS:
        new_out = pattern.sub(repl, out)
        if new_out != out:
            out = new_out
            reasons.append(label)

    kept_lines: list[str] = []
    dropped_sensitive = False
    for line in out.splitlines():
        if SENSITIVE_LINE_RE.search(line):
            kept_lines.append("[REDACTED_SENSITIVE_LINE]")
            dropped_sensitive = True
        else:
            kept_lines.append(line)
    if dropped_sensitive:
        reasons.append("sensitive_line")
    out = "\n".join(kept_lines)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return RedactionResult(text=out, redacted=bool(reasons), reasons=sorted(set(reasons)))


def redact_searchable_output(text: str) -> str:
    """Lighter redaction pass over final summaries/searchable MemPalace payloads (never omits prose)."""
    res = redact_text(text, omit_code_blocks=False)
    return res.text


def build_redacted_excerpts(
    turns: list[dict[str, Any]],
    max_excerpts: int = 16,
    max_chars_per_turn: int = 650,
) -> tuple[list[dict[str, Any]], bool, list[str]]:
    """Build redacted, turn-numbered excerpts covering start, middle, and end of a session.

    Returns ``(excerpts, redaction_applied, redaction_notes)``.
    Turn numbers are 1-based indexes into the normalized ``turns`` list.
    """
    cleaned_turns: list[dict[str, Any]] = []
    any_redacted = False
    all_reasons: set[str] = set()

    for idx, turn in enumerate(turns, start=1):
        res = redact_text(str(turn.get("text") or ""), omit_code_blocks=True)
        if res.redacted:
            any_redacted = True
            all_reasons.update(res.reasons)
        snippet = res.text.strip()
        if len(snippet) < 4:
            continue
        cleaned_turns.append(
            {
                "turn": idx,
                "role": turn.get("role", "user"),
                "time": turn.get("time"),
                "text": snippet[:max_chars_per_turn],
            }
        )

    if not cleaned_turns:
        return [], any_redacted, sorted(all_reasons)

    if len(cleaned_turns) <= max_excerpts:
        return cleaned_turns, any_redacted, sorted(all_reasons)

    # Always include first 3 turns, last 4 turns, and evenly spaced interior turns
    # (biasing slightly toward user turns + final assistant verification turns)
    chosen_indices: set[int] = set()
    n = len(cleaned_turns)
    for i in range(min(3, n)):
        chosen_indices.add(i)
    for i in range(max(0, n - 4), n):
        chosen_indices.add(i)

    remaining = max_excerpts - len(chosen_indices)
    if remaining > 0 and n > len(chosen_indices):
        span_start = 3
        span_end = max(span_start, n - 5)
        if span_end >= span_start:
            for k in range(remaining):
                pos = round(span_start + k * (span_end - span_start) / max(1, remaining - 1))
                chosen_indices.add(min(n - 1, max(0, pos)))

    selected = [cleaned_turns[i] for i in sorted(chosen_indices)]
    return selected, any_redacted, sorted(all_reasons)


def chunk_turns_for_long_session(
    turns: list[dict[str, Any]],
    chunk_size: int = 24,
    max_chars_per_turn: int = 550,
) -> tuple[list[list[dict[str, Any]]], bool, list[str]]:
    """Chunk a long session on message boundaries with 1-based turn numbers preserved."""
    cleaned: list[dict[str, Any]] = []
    any_redacted = False
    reasons: set[str] = set()
    for idx, turn in enumerate(turns, start=1):
        res = redact_text(str(turn.get("text") or ""), omit_code_blocks=True)
        if res.redacted:
            any_redacted = True
            reasons.update(res.reasons)
        snippet = res.text.strip()
        if len(snippet) < 4:
            continue
        cleaned.append(
            {
                "turn": idx,
                "role": turn.get("role", "user"),
                "time": turn.get("time"),
                "text": snippet[:max_chars_per_turn],
            }
        )
    chunks = [cleaned[i : i + chunk_size] for i in range(0, len(cleaned), chunk_size)]
    return chunks, any_redacted, sorted(reasons)
