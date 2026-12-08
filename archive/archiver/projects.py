"""Canonical project and wing alias resolver."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

from .utils import normalize_wing_name


@dataclass(frozen=True)
class ProjectMatch:
    project_id: str | None
    wing: str | None
    project_status: str  # "mapped" | "unmapped"
    normalized_path: str


def normalize_raw_project_path(raw: str | None) -> str:
    """Normalize raw workspace URIs, JSON URI arrays, \\\\?\\ prefixes, and Windows drive case."""
    if not raw:
        return ""
    text = raw.strip()
    if not text:
        return ""

    # Antigravity stores workspace_uris as JSON string arrays like '["file:///d%3A/..."]'
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                for item in parsed:
                    if isinstance(item, str) and item.strip():
                        text = item.strip()
                        break
                else:
                    return ""
        except json.JSONDecodeError:
            pass

    if text.lower().startswith("file://"):
        parsed_uri = urlparse(text)
        path_part = unquote(parsed_uri.path or "")
        if re.match(r"^/[A-Za-z]:/", path_part):
            path_part = path_part[1:]
        elif parsed_uri.netloc and not path_part.startswith("/"):
            path_part = f"{parsed_uri.netloc}/{path_part}"
        text = path_part

    # Strip Windows extended path prefix \\?\
    if text.startswith("\\\\?\\"):
        text = text[4:]
    elif text.startswith("//?/"):
        text = text[4:]

    text = text.replace("\\", "/")
    text = re.sub(r"/{2,}", "/", text).rstrip("/")

    # Normalize drive letter to uppercase: c:/... -> C:/...
    if len(text) >= 2 and text[1] == ":" and text[0].isalpha():
        text = text[0].upper() + text[1:]
    return text


class ProjectResolver:
    """Resolves raw paths/workspace URIs/aliases into canonical project_id and MemPalace wing."""

    def __init__(self, map_path: Path) -> None:
        self.map_path = map_path
        if map_path.is_file():
            data = json.loads(map_path.read_text(encoding="utf-8"))
        elif map_path.with_name("projects.example.json").is_file():
            data = json.loads(map_path.with_name("projects.example.json").read_text(encoding="utf-8"))
        else:
            data = {"schema_version": 1, "unmapped_roots": [], "projects": []}

        home_posix = Path.home().as_posix()
        default_unmapped = [
            home_posix,
            f"{home_posix}/Desktop",
            f"{home_posix}/Downloads",
            f"{home_posix}/Documents",
        ]
        self.unmapped_roots = {
            normalize_raw_project_path(p).lower()
            for p in [*default_unmapped, *data.get("unmapped_roots", [])]
            if p
        }
        self._path_rules: list[tuple[str, str, str]] = []  # (norm_path_lower, project_id, wing)
        self._alias_map: dict[str, tuple[str, str]] = {}
        self.projects: dict[str, dict] = {}

        for entry in data.get("projects", []):
            project_id = normalize_wing_name(entry["project_id"])
            wing = normalize_wing_name(entry.get("wing") or project_id)
            self.projects[project_id] = {"project_id": project_id, "wing": wing, **entry}
            for alias in [project_id, wing, *entry.get("aliases", [])]:
                norm_alias = normalize_wing_name(alias)
                if norm_alias:
                    self._alias_map[norm_alias] = (project_id, wing)
                self._alias_map[alias.strip().lower()] = (project_id, wing)
            for p in entry.get("paths", []):
                norm_p = normalize_raw_project_path(p).lower()
                if norm_p:
                    self._path_rules.append((norm_p, project_id, wing))

        # Longest prefix matches first so nested sub-projects win over parent directories
        self._path_rules.sort(key=lambda item: len(item[0]), reverse=True)

    def resolve_path(self, raw_project: str | None) -> ProjectMatch:
        norm = normalize_raw_project_path(raw_project)
        if not norm:
            return ProjectMatch(None, None, "unmapped", "")
        low = norm.lower()

        # Check explicit mapped path prefixes first (longest wins)
        for prefix, project_id, wing in self._path_rules:
            if low == prefix or low.startswith(prefix + "/"):
                return ProjectMatch(project_id, wing, "mapped", norm)

        if low in self.unmapped_roots:
            return ProjectMatch(None, None, "unmapped", norm)

        # Also check if a plain alias string was passed directly
        alias_hit = self._alias_map.get(low) or self._alias_map.get(normalize_wing_name(norm))
        if alias_hit:
            return ProjectMatch(alias_hit[0], alias_hit[1], "mapped", norm)

        return ProjectMatch(None, None, "unmapped", norm)

    def resolve_filter(self, name: str) -> str:
        """Resolve a user CLI --project/--wing filter to canonical project_id/wing slug."""
        low = name.strip().lower()
        if low in self._alias_map:
            return self._alias_map[low][0]
        slug = normalize_wing_name(name)
        if slug in self._alias_map:
            return self._alias_map[slug][0]
        return slug
