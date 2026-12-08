"""Reusable local session archive backed by SQLite and MemPalace."""

PARSER_VERSION = "2.0.0"
SUMMARY_SCHEMA_VERSION = "1.0.0"
DEFAULT_ROOM = "sessions"
DEFAULT_MCP_URL = "http://127.0.0.1:8765/mcp"
PILOT_WING = "archive_pilot"

ALL_SOURCES = (
    "antigravity",
    "antigravity-ide",
    "antigravity-cli",
    "codex",
    "claude",
)
