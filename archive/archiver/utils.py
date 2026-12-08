"""Shared low-level utilities: atomic IO, hashing, timestamps, zstd, read-only SQLite."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

UUID_RE = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def normalize_wing_name(name: str) -> str:
    """Match MemPalace 3.12.0 config.normalize_wing_name exactly."""
    slug = name.strip().lower().replace(" ", "_").replace("-", "_")
    slug = re.sub(r"[^\w.']+", "_", slug)
    slug = re.sub(r"\.{2,}", ".", slug)
    return slug[:120].strip("_.'")


def sanitize_filename(value: str, max_len: int = 96) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    cleaned = re.sub(r"_{2,}", "_", cleaned).strip("._-")
    if not cleaned:
        cleaned = "item"
    return cleaned[:max_len]


def normalize_timestamp(value: Any) -> str | None:
    """Normalize ISO 8601, Go datetime, or epoch ms/s into ISO 8601 with offset/Z.

    Returns None when value is empty or unparseable (never invents dates).
    """
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        if value <= 0:
            return None
        # Heuristic: epoch milliseconds if > 1e11
        sec = value / 1000.0 if value > 1e11 else float(value)
        try:
            dt = datetime.fromtimestamp(sec, tz=timezone.utc)
            return dt.isoformat(timespec="seconds").replace("+00:00", "Z")
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw or raw.startswith("0001-01-01"):
        return None
    # Handle Go nanosecond format: "2026-11-25 20:17:24.3212979+00:00"
    m = re.match(
        r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:?\d{2})?$",
        raw,
    )
    if m:
        date_part, time_part, frac, tz_part = m.groups()
        frac_norm = ("." + (frac[:6]).ljust(6, "0")) if frac else ""
        if tz_part:
            if tz_part == "Z":
                tz_norm = "+00:00"
            elif len(tz_part) == 5:
                tz_norm = tz_part[:3] + ":" + tz_part[3:]
            else:
                tz_norm = tz_part
        else:
            tz_norm = "+00:00"
        try:
            dt = datetime.fromisoformat(f"{date_part}T{time_part}{frac_norm}{tz_norm}")
            out = dt.isoformat(timespec="seconds")
            return out[:-6] + "Z" if out.endswith("+00:00") else out
        except ValueError:
            return None
    try:
        iso = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        out = dt.isoformat(timespec="seconds")
        return out[:-6] + "Z" if out.endswith("+00:00") else out
    except ValueError:
        return None


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_turns(turns: list[dict[str, Any]]) -> str:
    """Stable SHA-256 fingerprint of extracted message content only (decoupled from title)."""
    canonical = [
        {
            "role": t.get("role", ""),
            "text": t.get("text", ""),
            "time": t.get("time"),
        }
        for t in turns
    ]
    blob = json.dumps(canonical, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    return sha256_text(blob)


def hash_title_state(title: str | None, title_source: str | None) -> str:
    blob = json.dumps(
        {"title": title or "", "title_source": title_source or ""},
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return sha256_text(blob)


def write_text_atomic(path: Path, text: str) -> None:
    """Atomically write UTF-8 text via temp file in same directory + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise


def write_json_atomic(path: Path, data: Any, indent: int = 2) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=indent) + "\n"
    write_text_atomic(path, text)


@contextlib.contextmanager
def open_text_maybe_zst(path: Path) -> Iterator[io.TextIOBase]:
    """Open a plain UTF-8 file or .zst compressed UTF-8 file in strict read-only mode.

    Supports both Python 3.14 stdlib ``compression.zstd`` and ``zstandard`` package.
    """
    if path.suffix.lower() != ".zst":
        with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
            yield f
        return

    try:
        from compression import zstd as stdlib_zstd  # type: ignore[import-not-found]
    except ImportError:
        stdlib_zstd = None

    if stdlib_zstd is not None:
        with stdlib_zstd.open(path, "rt", encoding="utf-8-sig", errors="replace") as f:
            yield f
        return

    try:
        import zstandard  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "Cannot read .zst files: neither Python 3.14 compression.zstd nor 'zstandard' package is available."
        ) from exc

    dctx = zstandard.ZstdDecompressor()
    with open(path, "rb") as raw:
        with dctx.stream_reader(raw, read_across_frames=True) as reader:
            text_stream = io.TextIOWrapper(reader, encoding="utf-8-sig", errors="replace")
            try:
                yield text_stream
            finally:
                text_stream.detach()


@contextlib.contextmanager
def connect_sqlite_ro(db_path: Path, timeout: float = 15.0) -> Iterator[sqlite3.Connection]:
    """Open an application SQLite DB strictly read-only with live WAL visibility.

    Never writes to the source directory. If direct read-only queries hit a transient
    lock or WAL contention, falls back to SQLite's online ``backup()`` into ``:memory:``.
    """
    uri = db_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=timeout)
    conn.row_factory = sqlite3.Row
    try:
        # Ensure we do not write anything even accidentally
        conn.execute("PRAGMA query_only = ON")
        yield conn
    except sqlite3.OperationalError:
        mem = sqlite3.connect(":memory:")
        mem.row_factory = sqlite3.Row
        try:
            conn.backup(mem)
            yield mem
        finally:
            mem.close()
    finally:
        conn.close()


def has_live_wal(db_path: Path) -> bool:
    wal = Path(str(db_path) + "-wal")
    return wal.exists() and wal.stat().st_size > 0
