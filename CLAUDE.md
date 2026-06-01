# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## What is ZARA?

A local-first, AI-powered voice assistant that lives in the system tray. It listens for a wake word ("Wakeup ZARA"), then runs a voice pipeline: Porcupine → Whisper STT → Claude (Anthropic) → ElevenLabs TTS. ZARA executes Claude tool calls for OS-level tasks and maintains long-term memory via SQLite FTS5. Everything user-facing lives in `~/zara/` (config, db, task outputs, logs).

**plan.md is the authoritative architecture document** — read it before making significant structural changes.

---

## Architecture

Three-process desktop app:

1. **Tauri shell** (`src-tauri/`) — Rust, spawns the Python sidecar on launch, manages system tray and two windows
2. **React SPA** (`src/`) — Dashboard + floating orb, communicates with backend via WebSocket only
3. **Python FastAPI sidecar** (`backend/`) — All voice logic, AI, memory, tools; exposes `ws://localhost:8765/ws` and HTTP endpoints

The Tauri sidecar binary (`binaries/server-x86_64-pc-windows-msvc.exe`) is built from the Python backend via PyInstaller and bundled into the Tauri installer.

### Voice pipeline state machine
`IDLE → WAKE → LISTENING → THINKING → SPEAKING → IDLE` (or back to LISTENING on follow-up within 5s)

State changes broadcast to all WebSocket clients as `state_change` messages. The orb shader and dashboard react to these in real-time.

### WebSocket message types
`state_change` | `audio_amplitude` | `transcript` | `llm_chunk` | `tts_playing` | `task_update` | `error`

### Key backend files
- `backend/core/orchestrator.py` — state machine, session lifecycle, morning briefing
- `backend/core/llm.py` — Claude API integration, 17 tool definitions, conversation compaction (>20 messages → summarize), memory context injection
- `backend/core/memory.py` — SQLite schema, FTS5 virtual table, memory taxonomy (user/feedback/project/reference)
- `backend/agents/dream.py` — background memory consolidation agent (autoDream)
- `backend/tools/` — one file per tool category; `__init__.py` is the tool registry
- `backend/config.py` — loads `~/zara/config.toml` then `.env`; auto-creates default config on first run

### Key frontend files
- `src/store/orbStore.ts` — Zustand: orb visual state + audio amplitude
- `src/store/connectionStore.ts` — Zustand: WebSocket connection status
- `src/lib/websocket.ts` — WebSocket singleton with exponential backoff reconnect
- `src/lib/api.ts` — TanStack Query hooks for HTTP endpoints
- `src/components/orb/Orb.tsx` — Three.js icosahedron with GLSL vertex shader; per-state color/animation config
- `src/pages/` — Home (dashboard), Tasks, Memory, Settings, Setup (first-run wizard)

---

## Commands

### Frontend (use Bun, not npm)
```bash
bun install                   # install dependencies
bun run dev                   # Vite dev server only (port 1420)
bun run tauri dev             # full Tauri dev (spawns frontend + sidecar)
bun run build                 # tsc + Vite build
bun run tauri build           # production Tauri bundle (NSIS installer)
```

### Python backend
```bash
cd backend
uv sync                       # install dependencies (use uv, not pip)
uv run python main.py         # run backend standalone (for backend-only dev)
uv run uvicorn main:app --reload --port 8765  # with hot reload
```

### Rust / Tauri
```bash
cd src-tauri
cargo build                   # check Rust compiles
cargo clippy                  # lint
```

### PyInstaller sidecar (for bundling)
```bash
cd backend
uv run pyinstaller --onefile --name server main.py
# then move dist/server.exe to src-tauri/binaries/server-x86_64-pc-windows-msvc.exe
```

---

## Configuration

User config lives at `~/zara/config.toml`. The backend auto-creates it with empty API key fields on first run. Required keys:

```toml
[api_keys]
openai = ""        # Whisper STT
picovoice = ""     # Porcupine wake word
anthropic = ""     # Claude LLM (primary)
elevenlabs = ""    # TTS

[voice]
wake_word_path = ""   # path to .ppn wake word file from Picovoice Console
```

---

## Common Tasks

**Add a new Claude tool:**
1. Create `backend/tools/your_tool.py` with the implementation
2. Register it in `backend/tools/__init__.py` (tool schema + function mapping)
3. `llm.py` reads the registry automatically — no changes needed there

**Change orb behavior for a new state:**
Edit the per-state config object in `src/components/orb/Orb.tsx`

**Add a new WebSocket message type:**
1. Add the Pydantic model to `backend/models.py`
2. Broadcast from the appropriate place in `backend/core/orchestrator.py`
3. Handle in `src/lib/websocket.ts` dispatch logic

**Add a new dashboard page:**
1. Create `src/pages/YourPage.tsx`
2. Add route in `src/App.tsx`
3. Add nav entry in `src/components/layout/AppSidebar.tsx`

---

## Tech Notes

- **Package manager:** Bun for frontend, `uv` for Python — never use npm or pip
- **Tailwind:** v4 (CSS-first, no `tailwind.config.js`). All config via CSS variables in `src/styles/globals.css`
- **Path alias:** `@/` maps to `src/` in both TypeScript and Vite
- **Two Tauri windows:** `main` (1200×800 dashboard) and `orb` (300×300, transparent, always-on-top, frameless)
- **CORS:** Backend only allows `http://localhost:1420` and `tauri://localhost`
- **Latency target:** < 1.5s from end of speech to TTS start
- **Task outputs:** Saved as files in `~/zara/tasks/`; LLM gives 1–2 sentence verbal summary only
