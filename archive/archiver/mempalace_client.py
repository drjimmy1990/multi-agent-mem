"""Streamable HTTP MCP client for MemPalace with crash-safe key reconciliation."""
from __future__ import annotations

import json
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

from . import DEFAULT_MCP_URL, DEFAULT_ROOM
from .utils import normalize_wing_name


class MemPalaceError(RuntimeError):
    pass


class MemPalaceClient:
    def __init__(self, url: str = DEFAULT_MCP_URL, timeout: int = 120) -> None:
        self.url = url
        self.timeout = timeout
        self._req_id = 0

    def call_tool(self, name: str, **arguments: Any) -> dict[str, Any]:
        self._req_id += 1
        body = {
            "jsonrpc": "2.0",
            "id": self._req_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
        req = Request(
            self.url,
            json.dumps(body, ensure_ascii=False).encode("utf-8"),
            {
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        )
        try:
            with urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
        except (URLError, OSError) as exc:
            raise MemPalaceError(f"MemPalace HTTP call {name} failed: {exc}") from exc

        payload = self._decode_response(raw, name)
        if "error" in payload:
            raise MemPalaceError(f"MemPalace RPC error in {name}: {payload['error']}")
        result = payload.get("result") or {}
        if result.get("isError"):
            content = result.get("content") or []
            msg = content[0].get("text") if content and isinstance(content[0], dict) else str(result)
            raise MemPalaceError(f"{name} returned MCP error: {msg}")
        data = result.get("structuredContent")
        if data is None:
            content = result.get("content") or []
            if content and isinstance(content[0], dict) and "text" in content[0]:
                data = json.loads(content[0]["text"])
            else:
                data = {}
        if isinstance(data, dict) and (data.get("error") or data.get("success") is False):
            raise MemPalaceError(f"{name} failed: {data.get('error', 'unknown')}")
        return data

    @staticmethod
    def _decode_response(raw: str, name: str) -> dict[str, Any]:
        stripped = raw.strip()
        if stripped.startswith("{"):
            return json.loads(stripped)
        # Support SSE event-stream replies ("data: {...}")
        for line in reversed(stripped.splitlines()):
            if line.startswith("data:"):
                candidate = line[5:].strip()
                if candidate.startswith("{"):
                    return json.loads(candidate)
        raise MemPalaceError(f"Unexpected non-JSON response from {name}: {stripped[:200]}")

    def status(self) -> dict[str, Any]:
        return self.call_tool("mempalace_status")

    def search(
        self,
        *,
        query: str,
        wing: str | None = None,
        room: str | None = None,
        limit: int = 5,
        candidate_strategy: str | None = None,
    ) -> dict[str, Any]:
        args: dict[str, Any] = {"query": query[:250], "limit": limit}
        if wing:
            args["wing"] = normalize_wing_name(wing)
        if room:
            args["room"] = room
        if candidate_strategy:
            args["candidate_strategy"] = candidate_strategy
        return self.call_tool("mempalace_search", **args)

    def list_drawers(
        self,
        *,
        wing: str | None = None,
        room: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        args: dict[str, Any] = {"limit": limit, "offset": offset}
        if wing:
            args["wing"] = normalize_wing_name(wing)
        if room:
            args["room"] = room
        return self.call_tool("mempalace_list_drawers", **args)

    def get_drawer(self, drawer_id: str) -> dict[str, Any]:
        return self.call_tool("mempalace_get_drawer", drawer_id=drawer_id)

    def add_drawer(
        self,
        *,
        wing: str,
        room: str,
        content: str,
        source_file: str = "",
        added_by: str = "session-archive",
    ) -> dict[str, Any]:
        args: dict[str, Any] = {
            "wing": normalize_wing_name(wing),
            "room": room,
            "content": content,
            "added_by": added_by,
        }
        if source_file:
            args["source_file"] = source_file
        return self.call_tool("mempalace_add_drawer", **args)

    def update_drawer(
        self,
        *,
        drawer_id: str,
        content: str | None = None,
        wing: str | None = None,
        room: str | None = None,
    ) -> dict[str, Any]:
        args: dict[str, Any] = {"drawer_id": drawer_id}
        if content is not None:
            args["content"] = content
        if wing is not None:
            args["wing"] = normalize_wing_name(wing)
        if room is not None:
            args["room"] = room
        return self.call_tool("mempalace_update_drawer", **args)

    def delete_drawer(self, drawer_id: str) -> dict[str, Any]:
        return self.call_tool("mempalace_delete_drawer", drawer_id=drawer_id)

    def find_tunnels(self, *, wing_a: str | None = None, wing_b: str | None = None) -> list[dict[str, Any]]:
        args: dict[str, Any] = {}
        if wing_a:
            args["wing_a"] = normalize_wing_name(wing_a)
        if wing_b:
            args["wing_b"] = normalize_wing_name(wing_b)
        res = self.call_tool("mempalace_find_tunnels", **args)
        return res if isinstance(res, list) else (res.get("tunnels") or [])

    def list_tunnels(self, *, wing: str | None = None) -> list[dict[str, Any]]:
        args: dict[str, Any] = {}
        if wing:
            args["wing"] = normalize_wing_name(wing)
        res = self.call_tool("mempalace_list_tunnels", **args)
        return res if isinstance(res, list) else (res.get("tunnels") or [])

    def graph_stats(self) -> dict[str, Any]:
        res = self.call_tool("mempalace_graph_stats")
        return res if isinstance(res, dict) else {}

    def kg_add(
        self,
        *,
        subject: str,
        predicate: str,
        obj: str,
        valid_from: str | None = None,
        valid_to: str | None = None,
        source_drawer_id: str = "",
        source_file: str = "",
        source_closet: str = "",
    ) -> dict[str, Any]:
        """Add a temporal knowledge-graph triple via mempalace_kg_add."""
        args: dict[str, Any] = {
            "subject": subject,
            "predicate": predicate,
            "object": obj,
        }
        if valid_from:
            args["valid_from"] = valid_from
        if valid_to:
            args["valid_to"] = valid_to
        if source_drawer_id:
            args["source_drawer_id"] = source_drawer_id
        if source_file:
            args["source_file"] = source_file
        if source_closet:
            args["source_closet"] = source_closet
        return self.call_tool("mempalace_kg_add", **args)

    def kg_query(
        self,
        *,
        entity: str,
        direction: str = "both",
        as_of: str | None = None,
    ) -> dict[str, Any]:
        """Query temporal knowledge-graph triples for an entity via mempalace_kg_query."""
        args: dict[str, Any] = {"entity": entity, "direction": direction}
        if as_of:
            args["as_of"] = as_of
        return self.call_tool("mempalace_kg_query", **args)

    def kg_stats(self) -> dict[str, Any]:
        """Return knowledge-graph overview stats via mempalace_kg_stats."""
        res = self.call_tool("mempalace_kg_stats")
        return res if isinstance(res, dict) else {}

    def create_tunnel(
        self,
        *,
        source_wing: str,
        source_room: str,
        target_wing: str,
        target_room: str,
        label: str = "",
        source_drawer_id: str = "",
        target_drawer_id: str = "",
    ) -> dict[str, Any]:
        """Create an explicit cross-wing tunnel via mempalace_create_tunnel."""
        args: dict[str, Any] = {
            "source_wing": normalize_wing_name(source_wing),
            "source_room": source_room,
            "target_wing": normalize_wing_name(target_wing),
            "target_room": target_room,
        }
        if label:
            args["label"] = label
        if source_drawer_id:
            args["source_drawer_id"] = source_drawer_id
        if target_drawer_id:
            args["target_drawer_id"] = target_drawer_id
        return self.call_tool("mempalace_create_tunnel", **args)

    def find_drawer_by_session_key(
        self,
        *,
        session_key: str,
        wing: str,
        room: str = DEFAULT_ROOM,
    ) -> str | None:
        """Reconcile an existing drawer for ``session_key`` in ``(wing, room)``.

        Checks semantic+BM25 union search first, then falls back to paginated listing
        of drawers in ``(wing, room)`` so crash-recovery never creates duplicate drawers.
        """
        norm_wing = normalize_wing_name(wing)
        marker = f"session_key: {session_key}"
        try:
            found = self.search(
                query=session_key,
                wing=norm_wing,
                room=room,
                limit=10,
                candidate_strategy="union",
            )
            for item in found.get("results", []):
                text = item.get("text") or ""
                if marker in text or f"\n{session_key}\n" in text or session_key in text:
                    return str(item["drawer_id"])
        except MemPalaceError:
            pass

        offset = 0
        page_size = 100
        while True:
            page = self.list_drawers(wing=norm_wing, room=room, limit=page_size, offset=offset)
            drawers = page.get("drawers") or []
            for d in drawers:
                did = str(d.get("drawer_id") or "")
                preview = d.get("content_preview") or ""
                if marker in preview or session_key in preview:
                    return did
                meta = d.get("metadata") or {}
                src_path = str(meta.get("source_path") or meta.get("source_file") or "")
                # If preview was truncated or path hints match, fetch full drawer to be 100% certain
                if (session_key.split("_", 1)[-1] in src_path) or preview.endswith("...") or len(preview) >= 180:
                    full = self.get_drawer(did)
                    full_text = full.get("content") or ""
                    if marker in full_text or session_key in full_text:
                        return did
            total = int(page.get("total") or 0)
            offset += len(drawers)
            if not drawers or offset >= total:
                break
        return None
