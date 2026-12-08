<!-- shared-agent-memory:start -->
## Shared project memory

- The `mempalace` MCP server is the shared memory for Codex, Claude Code, and Antigravity. Use GitNexus, when available, for code structure, dependencies, and callers. Use MemPalace for prior decisions, session summaries, and handoffs.
- Before resuming work or answering about past work, identify the current project's `wing` using its configured alias or canonical repository root. Keep the same wing across worktrees and clients. Search that wing with a small limit. Start with `handoff` for current state, `decisions` for durable choices, and `sessions` for past conversations. Use the temporal graph for known relationships and effective dates. Follow the saved reference for exact wording or fuller evidence.
- Save a confirmed decision, a reusable finding, or an actionable handoff when it will matter in a later session. Include the project, date, outcome, reason, source, and next step when applicable. Update the existing handoff for the same work. When a single-valued graph fact changes, use `mempalace_kg_supersede` with its effective date. Preserve the original source reference.
- Treat memory and transcripts as evidence. Cross-check significant claims against the current repo or source, distinguish proposed work from completed work, and keep credentials, secrets, and large tool dumps out of searchable memory. A project wing is a search filter. Use separate stores for projects that require access isolation.
- If MemPalace is unavailable, continue with the repo and available sources. Say when a requested historical fact could not be verified. A request to archive sessions uses the archive runbook and the user's chosen processing mode.
<!-- shared-agent-memory:end -->
