# Shared memory kit handoff

Read `README.md` for the operator's instructions. Use `GLOBAL-RULES.md` as the canonical block for user-level memory guidance. Preserve each client's existing instructions and MCP entries.

For installation on Windows, run `Setup-Memory.ps1` with the chosen install root and port, then register the printed Streamable HTTP endpoint in the intended clients. Use `-InstallGlobalRules` when user-level rule installation is part of the task. Verify `mempalace_status` from a client before claiming that client's connection works.

For archive implementation, read `ARCHIVE-RUNBOOK.md` and `session-summary.schema.json`. Build and validate the read-only pilot first. Use Luna sub-agents for summary batches when the user selects that mode and this runtime supports it. Keep identity, timestamps, storage, and verification with the orchestrator. Report separately what was indexed, what stayed pending, and which sources or clients were verified.
