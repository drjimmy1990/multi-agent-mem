# multi-agent-mem

**Local-First Shared Semantic Memory, Crash-Safe Multi-Client Session Archiver & 64-View Interactive Knowledge Graph Explorer for AI Coding Agents.**

`multi-agent-mem` unifies **Google Antigravity** (`App`, `IDE`, and `CLI`), **OpenAI Codex CLI**, and **Claude Code** around one local, privacy-preserving semantic memory palace (**MemPalace** + **ONNX EmbeddingGemma-300M**) and an incremental **SQLite Session Archiver**—complete with a zero-CDN, 60-FPS **Interactive Memory & Temporal Knowledge Graph Explorer**.

---

## Why `multi-agent-mem`?

Switching between AI coding agents usually fragments engineering context across incompatible local databases, compressed JSONL streams, and ephemeral chat logs:

- **Cross-Agent Continuity:** Decisions, handoffs, and structured session summaries written in Codex are immediately searchable from Antigravity and Claude Code over a single loopback **Streamable HTTP MCP** endpoint (`http://127.0.0.1:8765/mcp`).
- **100% Local Embeddings & Privacy:** Powered by quantized `embeddinggemma-300m-ONNX` running completely offline after initial setup—no cloud memory SaaS, no external telemetry, and no API keys required for retrieval.
- **Forensic Read-Only Session Archiving:** Reads all 5 client stores strictly in read-only mode, scrubs secrets and tokens before summarization, tracks SHA-256 content hashes separately from title edits, and resumes cleanly after crashes or network drops without duplicating drawers.
- **Visual Second-Brain Exploration:** Renders your entire multi-project memory palace—Wings, Sessions, Architectural Decisions, Handoffs, Temporal KG Triples, Cross-Wing Tunnels, and Bilingual Semantic Links—across **8 Visual Skins × 8 Layouts (64 live views)** in a single zero-CDN HTML/Canvas2D engine.

---

## Visual Preview

*(Rendered on 100% synthetic demo data — zero personal transcripts or private repos exposed.)*

| Obsidian Classic (`Second Brain` — Real Vault Data Default) | Nebula 3D (`Solar Rings` + Deterministic Open Task Badges) |
| :---: | :---: |
| ![Obsidian Classic Second Brain](docs/screenshots/obsidian-classic.png) | ![Nebula 3D Solar Rings](docs/screenshots/solar-rings-open.png) |

<details>
<summary><strong>Preview Built-In Bilingual Visual Guide (<code>/docs</code> — English + Arabic RTL)</strong></summary>
<br />

![Bilingual Visual Guide](docs/screenshots/visual-docs.png)

</details>

---

## Architecture

```mermaid
flowchart LR
  subgraph Stores["Read-Only Client Stores (5 Surfaces)"]
    AG["Antigravity App / IDE / CLI<br/>brain/*.jsonl + FTS + summaries.db"]
    CX["OpenAI Codex CLI<br/>sessions + archived (.jsonl / .zst)"]
    CC["Claude Code<br/>.claude/projects/*/*.jsonl"]
  end

  subgraph Archiver["Incremental Session Archiver (archive/)"]
    AD["Read-Only Adapters<br/>& Secret Redactor"]
    DB[("archive.sqlite<br/>State & SHA-256 Hashes")]
    VAULT["Private Local Vault<br/>transcript.json + summary.json/.md"]
    KG["Deterministic KG & Tunnel Sync<br/>(sync-kg)"]
  end

  subgraph Palace["Shared Loopback Memory (127.0.0.1:8765/mcp)"]
    MP[("MemPalace MCP<br/>EmbeddingGemma-300M ONNX")]
    TKG[("Temporal Knowledge Graph<br/>knowledge_graph.sqlite3 + tunnels.json")]
  end

  subgraph Explorer["Zero-CDN Interactive Graph Explorer"]
    EXP["export-graph<br/>Offline Self-Contained HTML"]
    SRV["serve-graph (127.0.0.1:8766)<br/>Live Search + On-Demand Transcripts"]
  end

  AG & CX & CC -->|"Read-Only"| AD
  AD --> DB & VAULT
  VAULT -->|"Validated Schema"| MP
  VAULT --> KG --> TKG
  DB & MP & TKG --> EXP & SRV
```

---

## Key Features

### 1. Shared Multi-Agent Memory Kit (`memory-kit/`)
- **One-Command Windows Bootstrap (`Setup-Memory.ps1`):** Creates an isolated Python 3.12 virtual environment via `uv`, installs `mempalace==3.12.0`, downloads quantized `onnx-community/embeddinggemma-300m-ONNX` weights into `model-cache/`, launches the loopback MCP daemon, verifies JSON-RPC health, and optionally installs non-destructive global memory rules across Codex, Claude Code, and Antigravity (`install_rules.py`).
- **Structured Project Topology:** Isolates projects by canonical **`wing`** with dedicated rooms:
  - `handoff` — Latest actionable session handoff and next steps.
  - `decisions` — Durable architectural choices, rationales, and commit/turn provenance.
  - `sessions` — Atomic (`<= 780` char) bilingual session cards linked to local full-text transcripts.
- **Temporal Knowledge Graph:** Tracks `(subject, predicate, object, valid_from, valid_to)` triples so superseded architectural facts stay historically auditable without polluting active context.

### 2. Incremental Multi-Client Session Archiver (`archive/session_archive.py`)
- **5 Native Store Adapters:**
  - **Antigravity (`antigravity`, `antigravity-ide`, `antigravity-cli`):** Prioritizes `transcript_full.jsonl` → `transcript.jsonl`, reconciles titles/workspaces from `conversation_summaries.db` (read-only WAL-safe), falls back to FTS excerpts (flagged `is_partial=1`), and cleanly marks binary-only `.pb` trajectories as `needs_export`.
  - **OpenAI Codex (`codex`):** Parses active and archived `.jsonl` and Zstandard `.zst` streams, joining thread titles from `session_index.jsonl` while preserving stable identity when sessions move to `archived_sessions/`.
  - **Claude Code (`claude`):** Extracts top-level project conversations, custom titles, and fallback history prompts.
- **Idempotent State & Crash Recovery:**
  - Stable `(source, source_session_id)` keys (`<source>_<uuid>`).
  - Separates **title-only renames** (updates SQLite + MemPalace metadata without re-running LLM summarization) from **transcript content changes** (`content_sha256` delta triggers re-summarization and in-place `mempalace_update_drawer`).
  - Reconciles `publish_pending` records against remote MemPalace drawers by `session_key` after mid-flight interruptions—guaranteeing zero duplicate drawers.
- **Flexible Summarization Workflows (Zero Ollama Required):**
  - **Auto-Summarize on Sync (`--summarizer auto` — Default):** Uses **Priority 1: headless Antigravity CLI (`agy --model gemini-4-hydrogen-medium`, prompt on stdin via `--input-format stream-json`, strict JSON Schema & batching)** from an isolated unmapped temp directory (zero self-archiving loops). agy reads **every** usable turn of a session (each capped at 650 chars), not a sample; a session over ~120K chars is split on turn boundaries, each part summarized, then merged. **Tool guard:** headless agy is a full agent (commands, files, browser, MCP) and does not ask before a tool runs, so the summarizer reads its event stream and kills the whole process tree on any step other than reading and answering; that session alone then goes to the Gemini API (no tools) with a warning. Then **automatic Priority 2 fallback to Gemini API (`gemini-flash-lite-latest`, currently `gemini-3.5-flash-lite`)** if `agy` is unavailable or times out. Configurable directly inside Graph Explorer **`⚙ Studio`** or CLI (`auto` / `agy` / `gemini-api` / `none`).
  - **Redacted Patch Batches (`--prepare-batches` + `apply-summaries`):** Exports secret-redacted excerpt batches for controlled subagent workers and validates every output against [`memory-kit/session-summary.schema.json`](memory-kit/session-summary.schema.json) and valid turn bounds.
  - **Optional On-Device Ollama (`--summarizer ollama`):** Opt-in local fallback if explicitly requested.

### 3. Interactive Memory & Session Graph Explorer (`export-graph` & `serve-graph`)
- **8 Live-Switchable Visual Skins × 8 Layouts = 64 Views** (100% vanilla HTML/CSS/Canvas2D, **zero external CDNs**, no frontend build step):

| Visual Skins (`SKIN`) | Structural Layouts (`LAYOUT`) |
| :--- | :--- |
| **1. Neural Nebula 3D** — Deep-space volumetric bloom & synaptic light packets | **3D Force** — Project-clustered 3D constellation with full orbit & pan |
| **2. Supermemory Hex** — Editorial dark grid with pill hubs & glowing hexes | **Solar Rings** — Balanced `360°` nested planetary & satellite rings |
| **3. 3D Palace Blueprint** — Isometric CAD decks, drop-pins & holographic scanline | **Dendrite Web** — Living outward neuron arbors & budding synaptic spines |
| **4. Synaptic Brain** — Dual-hemisphere cortical cloud & purple/cyan filaments | **Second Brain** — True `d3-force` Velocity-Verlet MOC dandelions & `360°` equilibrium halo |
| **5. Luxury Astrolabe** — Brushed obsidian & celestial gold orbital reticles | **Palace Tree** — Hierarchical `Wing → Session → Decision` tiers |
| **6. Cyber Telemetry** — High-contrast neon PCB routing & rotating target locks | **Timeline** — Chronological project swimlanes with playback scrubber |
| **7. Neural Dendrites** — Bioluminescent multipolar neuron somas & tapering dendrites | **Radial Ego** — `1-hop` / `2-hop` / `Outer` concentric focus rings |
| **8. Obsidian Graph** — `Midnight Sphere`, `Classic Charcoal` & `Slate Wings` presets × `Group By` (`Project`, `Role`, `AI Client`, `Status`) with interactive spotlight & `👁` visibility legend | **KG Triples** — Entity-centric predicate graph (`ACTIVE` vs dashed `EXPIRED`) |

- **5 Toggleable Edge Layers:** `Structure`, `Summary Decisions`, `Temporal KG Triples`, `Tunnels & Cross-Wing Bridges`, and automatic client-side bilingual (Arabic + English) TF-IDF **`Semantic Links`**.
  - **Streamlined Single-Row Workspace & Zero Style Conflicts:**
  - **Command Search (`/` or `Ctrl+K`):** Grouped instant dropdown (`Hybrid`, `Local`, `Semantic`) with calibrated cosine similarity percentages, keyboard navigation, and radial retrieval pulses.
  - **1-Click Visibility Toggles, Date-Range Filter & Live `⟳ Sync`:** Direct top-bar toggles for `Entities: On/Off` (`E`), deterministic `Open: On/Off` (`O` — yellow open-task count badges across all 7 structured layouts & all 8 skins, plus amber task leaves in `Second Brain`), contextual `Tags: Off/On` (`G` — defaults to 100% real vault data in `Second Brain` with opt-in Concept Tags & 360° halo), non-blocking CSRF-protected **`⟳ Sync`** (scans latest chats, auto-summarizes via **Priority 1 `agy` Hydrogen → Priority 2 Gemini API fallback** with live progress toast, publishes drawers, updates Temporal KG & refreshes the canvas), collapsible bottom-left **`📅 From / To`** typed date inputs + dual-handle range slider + `7d`/`30d`/`90d`/`All` presets, `👁 View ▾` (`Labels: Auto/Minimal/Off/All` [`L`], `Hop`, `Edge Layers`), `📋 Backlog`, `🕒 Recent` (`R`), `⚙ Studio` (`T` / `Shift+R`), compact corner camera dock (`🖐 Pan`, `✋ Move`, `🎯 Fit`, `⏸`, `↺`), and built-in bilingual **`📖 Docs`** (`/docs` EN + Arabic RTL).

---

## Quickstart

### Prerequisites
- **Python 3.11+** (`3.12` recommended for `mempalace`; `3.14` stdlib `compression.zstd` or `zstandard` package supported)
- **[`uv`](https://docs.astral.sh/uv/)** package manager (used by `Setup-Memory.ps1` for fast isolated environments)
- Windows PowerShell (for one-click bootstrap scripts; the Python archiver and Graph Explorer run cross-platform on Windows, macOS, and Linux)

### 1. Bootstrap the Local MemPalace MCP Server

```powershell
# Clone the repository
git clone https://github.com/drjimmy1990/multi-agent-mem.git
cd multi-agent-mem

# Install MemPalace + quantized EmbeddingGemma-300M into this root & wire global agent rules
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\memory-kit\Setup-Memory.ps1 `
  -InstallRoot (Get-Location).Path -Port 8765 -InstallGlobalRules

# Install archiver dependencies (zstandard + jsonschema) into the virtual environment
uv pip install --python .\.venv\Scripts\python.exe zstandard jsonschema
```

### 2. Connect Your AI Coding Agents

Register the single loopback Streamable HTTP endpoint (`http://127.0.0.1:8765/mcp`) in each client:

```powershell
codex mcp add mempalace --url http://127.0.0.1:8765/mcp
claude mcp add --scope user --transport http mempalace http://127.0.0.1:8765/mcp
agy mcp add --type http mempalace http://127.0.0.1:8765/mcp
```

*(For subsequent offline sessions, start the memory daemon anytime via `.\Start-MemPalace.ps1` or `.\memory-kit\Start-Memory.ps1 -InstallRoot .`.)*

### 3. Map Your Local Projects

Copy the clean template to `archive/projects.json` (which is gitignored so your local directory structure stays private) and add your workspace paths:

```powershell
Copy-Item .\archive\projects.example.json .\archive\projects.json
```

### 4. Inventory, Archive, Sync KG & Launch the Graph Explorer

```powershell
# 1. Read-only inventory across all 5 client stores (zero writes)
.\.venv\Scripts\python.exe .\archive\session_archive.py inventory

# 2. Preview planned import actions without writing files or calling a model
.\.venv\Scripts\python.exe .\archive\session_archive.py dry-run --per-project 5

# 3. 1-click Sync + Auto-Summarize (Priority 1: agy Hydrogen -> Fallback: Gemini API) + Temporal KG + offline HTML:
.\Sync-Memory.cmd
# (Fast publish & KG-only without scanning or summarizing:)
.\Sync-Memory.ps1 -Fast
# (Target specific projects or switch Hydrogen effort / fallback engine:)
.\Sync-Memory.ps1 -Projects core_api,web_portal -AgyModel gemini-4-hydrogen-medium -PerProject 5
# (Sessions whose summary failed are skipped on later syncs; retry them explicitly.
#  In the Explorer: ⚙ Studio > "Retry failed summaries (next Sync only)", which turns itself off after one Sync.)
.\Sync-Memory.ps1 -RetryFailed
# (Or run batch subagent workflow manually:)
.\.venv\Scripts\python.exe .\archive\session_archive.py import `
  --per-project 5 --prepare-batches .\archive\batches\batch-01 --batch-size 5
.\.venv\Scripts\python.exe .\archive\session_archive.py apply-summaries `
  .\archive\batches\batch-01\result-*.json --publish

# 4. Launch the Graph Explorer on demand (saves RAM when closed; closes cleanly with Ctrl+C / window X)
.\Open-GraphExplorer.cmd
# (Or directly via Python CLI:)
.\.venv\Scripts\python.exe .\archive\session_archive.py serve-graph --host 127.0.0.1 --port 8766 --open
```

---

## CLI Reference (`archive/session_archive.py`)

| Subcommand | Description |
| :--- | :--- |
| `inventory` | Strict read-only scan across Antigravity (`App`/`IDE`/`CLI`), Codex, and Claude Code stores. |
| `dry-run` | Computes `new`, `title_changed`, `content_changed`, `unchanged`, and `needs_export` counts with zero writes. |
| `import` | Atomically normalizes transcripts into `archive/sessions/`, updates `archive.sqlite`, and optionally summarizes/publishes. |
| `prepare-batches` | Exports strictly redacted JSON excerpt batches only for sessions still awaiting summaries. |
| `apply-summaries` | Validates worker JSON outputs against `session-summary.schema.json` + turn bounds, writes summaries, and publishes. |
| `publish` | Publishes or reconciles `summary_ready` / `publish_pending` sessions to MemPalace idempotently. |
| `sync` | One-command idempotent sync: scans stores (`--scan-stores`), auto-summarizes pending sessions (`--summarizer auto\|agy\|gemini-api\|none`, Priority 1 `agy` Hydrogen → Fallback Gemini API), publishes ready drawers, updates Temporal KG/tunnels, rebuilds reports, and optionally refreshes offline HTML (`--export-graph`). |
| `sync-kg` | Extracts canonical stack, integration, and pattern triples into MemPalace's Temporal KG and links cross-wing tunnels. |
| `search` | Queries local SQLite metadata/summaries and optional MemPalace hybrid semantic + BM25 search (`--semantic`). |
| `open <id>` | Resolves a `session_key`, UUID, or `drawer_id` and prints metadata, summary, and optional `--turns 1-10`. |
| `report` | Generates `archive/INDEX.md` and `archive/reports/latest-report.{md,json}`. |
| `export-graph` | Exports a 100% self-contained, zero-CDN offline HTML explorer + companion bilingual `*-docs.html` visual guide. |
| `serve-graph` | Starts a loopback HTTP server (`127.0.0.1:8766`) serving `/`, `/docs` (EN/AR guide), `/orbit` (Memory Orbit: projects orbiting a hideable brain, real nodes only; press `B` to hide the brain, double-click a node to open it in the Explorer), `/api/graph`, `/api/search`, `/api/transcript`, and optional CSRF-protected async `POST /api/sync` + `GET /api/sync/status` (`--allow-sync` / `--no-allow-sync`). |

---

## Privacy & Security Guarantees

1. **Git-Ignored Personal State:** `.gitignore` strictly excludes `palace/`, `tunnels.json`, `model-cache/`, `.env*`, `archive/projects.json`, `archive/*.sqlite*`, `archive/sessions/`, `archive/batches/`, `archive/reports/`, `archive/INDEX.md`, `archive/graph.html`, and `archive/graph-docs.html`. Only source code, schemas, and generic templates are tracked.
2. **Read-Only Store Access:** Client SQLite databases are opened exclusively via `mode=ro` URIs; source `.jsonl` and `.zst` files are never mutated.
3. **Pre-Model Redaction:** [`archive/archiver/redact.py`](archive/archiver/redact.py) strips PEM blocks, Bearer/JWT tokens, API keys (`sk-*`, `AIza*`, `ghp_*`, AWS keys), connection strings, passwords, and system XML tags before any excerpt leaves the normalizer. Redaction removes secrets, not instructions: archived chats are treated as untrusted text, which is why the agy tool guard above exists.
4. **Zero Raw Transcript Leaks in Static Exports:** `export-graph` embeds only structured summaries and metadata—never raw `transcript.json` turns.
5. **Strict Loopback, CSRF Protection & Path Containment:** `serve-graph` refuses non-loopback hosts (`127.0.0.1` / `localhost` / `::1` only), answers only requests whose `Host` header names one of those (`403` otherwise, blocking DNS-rebinding pages), keeps all read APIs `GET`-only (`POST /api/graph` returns `405`), guards opt-in `POST /api/sync` with a per-session `X-Sync-Token` + loopback `Origin` check (`403` on mismatch) and refuses a sync body it cannot read in full (`413` over 8 KB, `411` chunked, `400` if not a JSON object) instead of syncing on defaults, and validates `transcript_ref` containment inside `archive/` before serving on-demand turns (`403` on outside paths).

---

## Repository Layout

```text
multi-agent-mem/
├── AGENTS.md                         # Workspace memory & code-intelligence instructions
├── CLAUDE.md                         # Claude Code entry pointer
├── Start-MemPalace.ps1               # Offline loopback launcher for always-on MemPalace MCP (:8765)
├── Open-GraphExplorer.ps1 / .cmd     # On-demand Graph Explorer launcher (:8766 — 0 RAM when closed)
├── Sync-Memory.ps1 / .cmd            # One-click idempotent sync launcher (publish + KG + reports + HTML)
├── docs/screenshots/                 # Privacy-safe synthetic showcase screenshots
├── archive/
│   ├── session_archive.py            # Main CLI entrypoint (13 subcommands)
│   ├── projects.example.json         # Clean template for canonical project-to-wing mapping
│   ├── test_session_archive.py       # Self-contained end-to-end unit & HTTP security test suite
│   ├── pilot.py / publish_pilot.py   # Reference scripts from the 25-session baseline study
│   └── archiver/
│       ├── adapters.py               # Read-only parsers for Antigravity (x3), Codex, Claude Code
│       ├── db.py                     # SQLite state machine & read-only WAL helpers
│       ├── redact.py                 # Credential, key, token & secret scrubbing engine
│       ├── projects.py               # Longest-prefix workspace URI & alias resolver
│       ├── summarizer.py             # Schema validator, Ollama client & batch builder
│       ├── mempalace_client.py       # Zero-dependency Streamable HTTP MCP client
│       ├── pipeline.py               # Resumable import, reconciliation, search & open workflows
│       ├── kg_sync.py                # Deterministic Temporal KG & cross-wing tunnel extractor
│       ├── sync_ops.py               # Unified idempotent sync orchestrator (CLI + POST /api/sync)
│       ├── graph.py                  # Truthful multi-source graph & calibrated hybrid search builder
│       ├── graph_ui.py               # Explorer page shell & renderer (inlines static/ into one zero-CDN page)
│       ├── static/
│       │   ├── explorer.js           # Explorer UI code: 8 skins x 8 layouts, Canvas2D (edit the UI here)
│       │   ├── explorer.css          # Explorer styles
│       │   ├── orbit.js              # Memory Orbit UI code (edit the Orbit view here)
│       │   └── orbit.css             # Memory Orbit styles
│       ├── graph_orbit.py            # Memory Orbit (/orbit) page shell & renderer (inlines static/orbit.*)
│       ├── graph_docs.py             # Zero-CDN bilingual (English + Arabic) visual guide (/docs)
│       ├── graph_export.py           # Offline HTML exporter (writes graph.html + graph-docs.html)
│       └── graph_server.py           # Loopback HTTP server (+ CSRF-protected sync)
└── memory-kit/
    ├── Setup-Memory.ps1              # Automated Windows MemPalace + EmbeddingGemma installer
    ├── Start-Memory.ps1              # Configurable offline MemPalace server launcher
    ├── install_rules.py              # Safe managed-block rule installer for Codex/Claude/Antigravity
    ├── GLOBAL-RULES.md               # Cross-agent memory protocol template
    ├── ARCHIVE-RUNBOOK.md            # Complete architectural specification & operational runbook
    ├── README.md                     # Arabic setup & daily workflow guide
    └── session-summary.schema.json   # Strict JSON Schema for session summaries & turn citations
```

---

## Verification & Testing

Run the isolated automated test suite (covers secret redaction, all 5 store adapters, double-run idempotency, title rename vs. content append, mid-flight crash & `publish_pending` reconciliation, Temporal KG active/expired triples, deterministic `sync-kg`, zero-CDN/zero-leak offline HTML export, and loopback HTTP server security):

```powershell
.\.venv\Scripts\python.exe .\archive\test_session_archive.py
```

The suite talks to an in-memory MemPalace stand-in by default, so it needs no running daemon and finishes in about 15 seconds. To run it against the live MemPalace on `127.0.0.1:8765` instead (it only writes to the throwaway wing `test_archive_verify_isolated` and cleans it up):

```powershell
$env:MEMPALACE_LIVE_TESTS = "1"; .\.venv\Scripts\python.exe .\archive\test_session_archive.py; Remove-Item Env:MEMPALACE_LIVE_TESTS
```
