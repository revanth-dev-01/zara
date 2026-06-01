# ZARA — MVP Development Plan

> **Purpose of this file:** This document is the single source of truth for building the ZARA voice assistant MVP. It is written to serve as context for AI agents and developers working on the project. Every architectural decision, dependency, directory layout, feature, and integration is documented here. Do not begin development without reading this file in full.

---

## Table of Contents

1. [What is ZARA?](#1-what-is-zara)
2. [Architecture Overview](#2-architecture-overview)
3. [Tech Stack — Verified Versions](#3-tech-stack--verified-versions)
4. [Directory Structure](#4-directory-structure)
5. [Component Deep-Dives](#5-component-deep-dives)
   - [5.1 System Tray App (Tauri + React)](#51-system-tray-app-tauri--react)
   - [5.2 Three.js Orb](#52-threejs-orb)
   - [5.3 Dashboard](#53-dashboard)
   - [5.4 Python FastAPI Backend](#54-python-fastapi-backend)
   - [5.5 Wake Word (Porcupine)](#55-wake-word-porcupine)
   - [5.6 Voice Pipeline (STT → LLM → TTS)](#56-voice-pipeline-stt--llm--tts)
   - [5.7 Claude Task Engine](#57-claude-task-engine)
   - [5.8 SQLite Memory](#58-sqlite-memory)
6. [Feature Specifications](#6-feature-specifications)
7. [API Integrations](#7-api-integrations)
8. [Setup & Installation Flow](#8-setup--installation-flow)
9. [Data Flow Diagrams](#9-data-flow-diagrams)
10. [MVP Scope — In/Out](#10-mvp-scope--inout)
11. [Development Phases](#11-development-phases)
12. [References](#12-references)

---

## 1. What is ZARA?

ZARA is a local-first, AI-powered voice assistant that lives in the system tray. It listens for a wake word ("Wakeup ZARA"), activates, and uses Claude as its reasoning and task execution engine. ZARA can:

- Perform OS-level tasks (create/read/write files, run scripts, open apps) via Claude tool calls
- Answer questions with concise, conversational summaries ("your table has 3 outliers, want me to fix it?")
- Read out morning briefings (calendar events, priority emails) on first activation of the day
- Maintain long-term memory of all sessions and tasks via SQLite FTS5
- Display a live, animated Three.js orb that reacts to audio state
- Show a CCS-style informational dashboard with task history, pipeline status, and session analytics

Everything ZARA produces — outputs, logs, config — lives in `~/zara/`.

**Primary LLM:** Claude (Anthropic). Claude handles all reasoning, tool execution, and response generation.

---

## 2. Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                   DESKTOP (Tauri + React)                    │
│  ┌──────────────┐    ┌──────────────────────────────────┐   │
│  │  System Tray │    │        Dashboard (React SPA)     │   │
│  │  + Orb (R3F) │    │  Hero │ Pipeline │ Tasks │ Memory│   │
│  └──────┬───────┘    └──────────────────┬─────────────┘    │
│         │  WebSocket (ws://localhost:8765)│                  │
└─────────┼──────────────────────────────-┼──────────────────┘
          │                               │
┌─────────▼───────────────────────────────▼──────────────────┐
│               Python FastAPI Backend (Sidecar)              │
│                                                             │
│  ┌─────────────┐  ┌────────────┐  ┌──────────────────────┐ │
│  │  Porcupine  │  │  Whisper   │  │   Claude Tool Router │ │
│  │ Wake Word   │  │  STT       │  │   (Anthropic SDK)    │ │
│  └──────┬──────┘  └─────┬──────┘  └──────────┬───────────┘ │
│         │               │                    │              │
│  ┌──────▼───────────────▼────────────────────▼───────────┐ │
│  │              ZARA Core Orchestrator                    │ │
│  │  state: IDLE → WAKE → LISTEN → THINK → SPEAK → IDLE   │ │
│  └──────────────────────────┬───────────────────────────┘  │
│                             │                               │
│  ┌──────────────────────────▼───────────────────────────┐  │
│  │                  ElevenLabs TTS                       │  │
│  │              (Streaming Audio Output)                 │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │            SQLite DB (~/zara/zara.db)                 │  │
│  │          FTS5 full-text search on memory              │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        Anthropic API  OpenAI API    ElevenLabs API
        (Claude)       (Whisper)     (TTS)
```

---

## 3. Tech Stack — Verified Versions

> All versions verified as of May 2026.

### Frontend (Bun + Vite)

| Package | Version | Purpose |
|---|---|---|
| `@tauri-apps/api` | 2.11.0 | Tauri JS bindings |
| `@tauri-apps/cli` | 2.11.2 | Tauri build/dev CLI |
| `@tauri-apps/plugin-autostart` | 2.x | Auto-start at OS login |
| `@tauri-apps/plugin-shell` | 2.x | Spawn/communicate with Python sidecar |
| `react` / `react-dom` | 19.2.6 | UI framework |
| `react-router` | 7.14.2 | Routing (`react-router-dom` is gone in v7 — import from `react-router`) |
| `three` | 0.184.0 | 3D orb rendering |
| `@react-three/fiber` | 9.6.1 | React renderer for Three.js |
| `@react-three/drei` | 10.7.7 | Three.js helpers (shaders, controls) |
| `motion` | 12.40.0 | Animations (formerly `framer-motion` — use `motion` package, import from `motion/react`) |
| `tailwindcss` | 4.3.0 | Styling (v4 is CSS-first: `@import "tailwindcss"`, no `tailwind.config.js`) |
| `shadcn/ui` | latest | Component library (install via `npx shadcn@latest init`, NOT an npm dep) |
| `@tanstack/react-query` | 5.100.13 | Async state / data fetching |
| `@tanstack/react-table` | 8.21.3 | Task history tables |
| `recharts` | 3.8.1 | Session analytics charts |
| `zustand` | 5.0.13 | Global state management (orb state, connection status) |
| `lucide-react` | 1.16.0 | Icons |
| `sonner` | 2.0.7 | Toast notifications |
| `typescript` | latest | Type safety |

> **Note on Tauri System Tray:** Tray is built into Tauri v2 core via `tauri::tray::TrayIconBuilder`. There is NO separate tray plugin — do not install one.

### Python Package Manager

| Tool | Version | Purpose |
|---|---|---|
| `uv` | latest | Python package manager and project tool (replaces pip/venv/pip-tools) |

`uv` is used for all Python dependency management. It is significantly faster than pip, handles virtual environments automatically, and produces a lockfile (`uv.lock`) for reproducible installs. Install via:
```bash
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

The backend uses a `pyproject.toml` (not `requirements.txt`). `uv` reads it directly.

### Backend (Python ≥ 3.10)

| Package | Version | Purpose |
|---|---|---|
| `fastapi[standard]` | 0.136.1 | HTTP + WebSocket server (`[standard]` bundles uvicorn) |
| `uvicorn` | 0.47.0 | ASGI server |
| `websockets` | 16.0 | WebSocket support (used internally by FastAPI) |
| `anthropic` | 0.104.0 | Claude API SDK |
| `openai` | 2.17.0 | Whisper STT API |
| `elevenlabs` | 2.45.0 | TTS streaming (`client.text_to_speech.stream()`) |
| `pvporcupine` | 4.0.2 | Wake word detection (requires free Picovoice AccessKey) |
| `sounddevice` | 0.5.5 | Cross-platform mic capture (preferred over `pyaudio`) |
| `numpy` | 2.4.6 | Audio buffer processing |
| `python-dotenv` | 1.2.2 | Load `.env` config |
| `pyinstaller` | 6.20.0 | Bundle Python backend into sidecar binary (dev dependency) |

**`backend/pyproject.toml`** (full spec — agents must use this, not a requirements.txt):
```toml
[project]
name = "zara-backend"
version = "0.1.0"
description = "ZARA voice assistant backend"
requires-python = ">=3.10"
dependencies = [
    "fastapi[standard]>=0.136.1",
    "uvicorn>=0.47.0",
    "websockets>=16.0",
    "anthropic>=0.104.0",
    "openai>=2.17.0",
    "elevenlabs>=2.45.0",
    "pvporcupine>=4.0.2",
    "sounddevice>=0.5.5",
    "numpy>=2.4.6",
    "python-dotenv>=1.2.2",
]

[dependency-groups]
dev = [
    "pyinstaller>=6.20.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

### Rust (Tauri backend — `src-tauri/`)

| Crate | Purpose |
|---|---|
| `tauri` | Core framework |
| `tauri-plugin-autostart` | Auto-start Rust crate (companion to npm plugin) |
| `tauri-plugin-shell` | Sidecar process management |

---

## 4. Directory Structure

```
~/zara/                          ← User data root (created on first run)
  config.toml                    ← API keys, preferences, wake word sensitivity
  zara.db                        ← SQLite FTS5 database
  tasks/                         ← Claude task outputs (files, results)
  logs/                          ← Session logs (JSONL format)
  briefings/                     ← Morning briefing transcripts

zara/                            ← Source code repo root
  src-tauri/                     ← Tauri (Rust) app shell
    binaries/                    ← PyInstaller sidecar binary goes here
      server-x86_64-pc-windows-msvc.exe
    src/
      lib.rs                     ← Tauri app setup, tray icon, sidecar spawn
      main.rs
    tauri.conf.json              ← Bundle config, sidecar declaration, permissions
    Cargo.toml
  src/                           ← React frontend
    components/
      orb/
        Orb.tsx                  ← Three.js/R3F animated orb component
        OrbScene.tsx             ← R3F Canvas wrapper
      dashboard/
        HeroBar.tsx              ← Status tiles + logo
        PipelineViz.tsx          ← SVG bezier flow: Mic→STT→LLM→TTS
        TaskFeed.tsx             ← Recent tasks with status chips
        MemoryBrowser.tsx        ← FTS5-powered conversation search
        SessionChart.tsx         ← Recharts area chart (session volume)
      ui/                        ← shadcn/ui components
      layout/
        AppSidebar.tsx
        Topbar.tsx
    pages/
      Home.tsx
      Tasks.tsx
      Memory.tsx
      Settings.tsx
    store/
      orbStore.ts                ← Zustand: orb state (idle/listening/thinking/speaking)
      connectionStore.ts         ← WebSocket connection state
    lib/
      websocket.ts               ← WebSocket client singleton
      api.ts                     ← TanStack Query hooks
    styles/
      globals.css                ← Tailwind v4 entry (@import "tailwindcss")
    main.tsx
    App.tsx
  backend/                       ← Python FastAPI backend
    main.py                      ← FastAPI app entry, WebSocket server
    core/
      orchestrator.py            ← ZARA state machine (IDLE→WAKE→LISTEN→THINK→SPEAK)
      wake_word.py               ← Porcupine integration
      stt.py                     ← Whisper STT via OpenAI SDK
      llm.py                     ← Claude via Anthropic SDK, tool definitions
      tts.py                     ← ElevenLabs streaming TTS
      memory.py                  ← SQLite FTS5 read/write
    tools/                       ← Claude tool implementations
      file_ops.py                ← create_file, read_file, write_file, list_dir
      shell_exec.py              ← run_command (subprocess with timeout + output cap)
      web_search.py              ← search_web (for general queries)
      calendar.py                ← get_calendar_events (Google Calendar API)
      email_reader.py            ← get_priority_emails (Gmail API)
    config.py                    ← Load ~/zara/config.toml + .env
    models.py                    ← Pydantic models for WS messages
    pyproject.toml               ← uv project manifest (replaces requirements.txt)
    uv.lock                      ← uv lockfile (commit this — ensures reproducible builds)
  package.json
  bun.lockb
  tsconfig.json
  README.md
  plan.md                        ← This file
```

---

## 5. Component Deep-Dives

### 5.1 System Tray App (Tauri + React)

**Role:** The persistent container. Boots at OS login. Lives in the system tray. Spawns the Python backend as a sidecar on startup.

**Behavior:**
- On launch: silently starts in tray. No window shown.
- Tray icon states: `idle` (dim), `listening` (pulsing), `thinking` (spinning), `speaking` (glowing)
- Right-click tray menu: Open Dashboard | Mute | Settings | Quit
- Left-click tray icon: toggles the orb window (small floating window with the Three.js orb)

**Sidecar setup (critical):**
1. Build Python backend using `uv run`:
   ```bash
   cd backend
   uv run pyinstaller --onefile main.py -n server --clean
   ```
   `uv run` executes pyinstaller inside the project's virtual environment without needing to activate it manually.
2. Copy output to `src-tauri/binaries/server-x86_64-pc-windows-msvc.exe` (platform suffix required by Tauri)
3. In `tauri.conf.json`:
   ```json
   {
     "bundle": {
       "externalBin": ["binaries/server"]
     }
   }
   ```
4. In `src-tauri/capabilities/default.json` — add `shell:allow-execute` permission
5. In `lib.rs` — spawn sidecar on app start:
   ```rust
   use tauri_plugin_shell::ShellExt;
   app.shell().sidecar("server").unwrap().spawn().unwrap();
   ```

**Auto-start:**
```rust
use tauri_plugin_autostart::MacosLauncher;
app.handle().plugin(tauri_plugin_autostart::init(MacosLauncher::LaunchAgent, None))?;
```

---

### 5.2 Three.js Orb

**Role:** Visual representation of ZARA's state. Lives in a small always-on-top floating window (separate from dashboard). Reacts to audio amplitude in real time.

**States and visuals:**

| State | Visual |
|---|---|
| `IDLE` | Slow dark pulse. Low opacity. Barely visible. |
| `LISTENING` | Brightens. Surface ripples based on mic amplitude. |
| `THINKING` | Slow internal glow rotation. Waiting color (amber). |
| `SPEAKING` | Surface deforms and pulses in sync with TTS audio frequency data. |

**Implementation:**
- Built with `@react-three/fiber` + `@react-three/drei`
- Orb geometry: `IcosahedronGeometry` with subdivision level 4-6
- Shader: custom vertex shader displaces vertices based on `uTime` + `uAmplitude` uniforms
- Audio amplitude fed from backend via WebSocket as `{ type: "audio_amplitude", value: 0.0–1.0 }`
- Zustand `orbStore` holds `{ state, amplitude }` — orb reads this via `useOrbStore()`
- Reference for orb visual style: [ElevenLabs Orb UI Component](https://ui.elevenlabs.io/docs/components/orb)

**Example orb store:**
```ts
// store/orbStore.ts
import { create } from 'zustand'

type OrbState = 'idle' | 'listening' | 'thinking' | 'speaking'

interface OrbStore {
  state: OrbState
  amplitude: number
  setState: (s: OrbState) => void
  setAmplitude: (a: number) => void
}

export const useOrbStore = create<OrbStore>((set) => ({
  state: 'idle',
  amplitude: 0,
  setState: (s) => set({ state: s }),
  setAmplitude: (a) => set({ amplitude: a }),
}))
```

---

### 5.3 Dashboard

**Role:** Informational control panel. Opened from tray. Full-screen Tauri window.

**Visual Design (CCS-inspired — see [kaitranntt/ccs](https://github.com/kaitranntt/ccs)):**

- **Background:** Dark warm charcoal `oklch(0.21 0.006 100)` (~RGB 38,38,36)
- **Accent:** Terracotta/rust (warm orange-red, similar to CCS "Crail" `oklch(0.52 0.15 39.87)`)
- **Cards:** `rounded-2xl`, visible low-contrast border, `bg-card/50` with `backdrop-blur`
- **Ambient glow:** Absolute-positioned `blur-[100px]` colored divs behind hero section. Emerald = healthy, Rose = error/warning
- **Radial dot-grid texture** on hero card background
- **Framer Motion** (`motion` package) for page entrance animations

**Layout:**

```
┌─────────────────────────────────────────────────────────────────┐
│ Sidebar (collapsible)  │         Main Content                   │
│  Home                  │  ┌────────────────────────────────┐   │
│  Tasks                 │  │ HeroBar: Orb + 4 KPI tiles     │   │
│  Memory                │  │ (Sessions · Tasks · Latency ·  │   │
│  Settings              │  │  Last Active)                  │   │
│                        │  └────────────────────────────────┘   │
│                        │  ┌────────────────────────────────┐   │
│                        │  │ PipelineViz (SVG bezier flow)  │   │
│                        │  │ Mic → Whisper → Claude → 11EL  │   │
│                        │  └────────────────────────────────┘   │
│                        │  ┌──────────────┐ ┌───────────────┐   │
│                        │  │  Task Feed   │ │ SessionChart  │   │
│                        │  │  (last 10)   │ │ (Recharts)    │   │
│                        │  └──────────────┘ └───────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

**HeroBar KPI tiles:**

| Tile | Data source |
|---|---|
| Sessions Today | `SELECT COUNT(*) FROM sessions WHERE date(created_at)=date('now')` |
| Tasks Run | `SELECT COUNT(*) FROM tasks WHERE status='completed'` |
| Avg Latency | Average `duration_ms` from last 20 sessions |
| Last Active | `MAX(created_at)` from sessions table |

**PipelineViz:** SVG canvas with 4 node circles (Mic, Whisper, Claude, ElevenLabs) connected by bezier curves. Animated pulse dot travels along active path. Node color reacts to current pipeline state from WebSocket. Technique borrowed from CCS `AccountFlowViz` component.

**Task Feed:** TanStack Table. Columns: Time | Task Summary | Status | Output Preview. Status chips: `done` (green), `running` (amber pulsing), `failed` (red). Clicking a row opens detail panel with full output.

**Memory Browser:** Search input bound to `GET /memory/search?q=`. Results show conversation snippets with timestamps. Powered by SQLite FTS5 `MATCH` queries.

**SessionChart:** Recharts `AreaChart` with gradient fill. X-axis = last 7 days. Y-axis = session count. `ResponsiveContainer` for fluid width.

---

### 5.4 Python FastAPI Backend

**Role:** The brain of ZARA. Runs as a sidecar process. Exposes WebSocket + HTTP endpoints consumed by the Tauri frontend.

**Entry point:** `backend/main.py`

**WebSocket endpoint:** `ws://localhost:8765/ws`

**WebSocket message types (JSON):**

```ts
// Frontend → Backend
{ type: "ping" }
{ type: "get_status" }

// Backend → Frontend
{ type: "state_change", state: "idle"|"listening"|"thinking"|"speaking" }
{ type: "audio_amplitude", value: 0.0 }     // real-time mic level
{ type: "transcript", text: "..." }          // STT result
{ type: "llm_chunk", text: "..." }           // streaming LLM token
{ type: "tts_playing" }                      // TTS started
{ type: "task_update", task: TaskObject }    // task status changed
{ type: "error", message: "..." }
```

**HTTP endpoints:**

| Method | Path | Purpose |
|---|---|---|
| GET | `/status` | Health check, returns backend state |
| GET | `/tasks` | List recent tasks from SQLite |
| GET | `/tasks/{id}` | Get task detail + output |
| GET | `/memory/search?q=` | FTS5 search over sessions |
| GET | `/memory/sessions` | List recent sessions |
| GET | `/config` | Return current config (keys redacted) |
| POST | `/config` | Update config values |

**State machine (`core/orchestrator.py`):**

```
IDLE ──(wake word detected)──► WAKE
WAKE ──(verified)──────────► LISTENING
LISTENING ──(silence/end)──► THINKING
THINKING ──(LLM response)──► SPEAKING
SPEAKING ──(TTS done)──────► IDLE (or LISTENING if follow-up window open)

Follow-up: After SPEAKING, stay in LISTENING state for 5 seconds.
If user speaks → re-enter THINKING. If silence → return to IDLE.
```

---

### 5.5 Wake Word (Porcupine)

**Library:** `pvporcupine` 4.0.2

**Wake phrase:** `"Wakeup ZARA"` (custom keyword model from Picovoice Console, or use built-in "Jarvis"/"Alexa" for development)

**Setup:**
- Free AccessKey from [picovoice.ai](https://picovoice.ai) — required
- Custom wake word: upload phrase to Picovoice Console → download `.ppn` file → place in `~/zara/wake_word.ppn`
- During development: use built-in keyword (e.g., `"jarvis"`) to avoid `.ppn` dependency

**Implementation sketch:**
```python
# core/wake_word.py
import pvporcupine
import sounddevice as sd
import numpy as np

def listen_for_wake_word(access_key: str, keyword_path: str, callback):
    porcupine = pvporcupine.create(access_key=access_key, keyword_paths=[keyword_path])
    
    def audio_callback(indata, frames, time, status):
        pcm = (indata[:, 0] * 32767).astype(np.int16)
        result = porcupine.process(pcm)
        if result >= 0:
            callback()  # Wake word detected
    
    with sd.InputStream(samplerate=porcupine.sample_rate,
                        blocksize=porcupine.frame_length,
                        channels=1, dtype='float32',
                        callback=audio_callback):
        # Block until shutdown event
        ...
```

---

### 5.6 Voice Pipeline (STT → LLM → TTS)

**Step 1 — STT (Whisper):**
- Record audio after wake word until silence (sounddevice VAD: ~1.5s of silence = end of speech)
- Send audio buffer to OpenAI Whisper API:
  ```python
  # core/stt.py
  from openai import OpenAI
  client = OpenAI(api_key=...)
  
  def transcribe(audio_bytes: bytes) -> str:
      transcript = client.audio.transcriptions.create(
          model="whisper-1",
          file=("audio.wav", audio_bytes, "audio/wav"),
      )
      return transcript.text
  ```

**Step 2 — LLM (Claude):**
- Send transcript + memory context + system prompt to Claude
- Stream response tokens back to frontend via WebSocket `llm_chunk` messages
- Execute tool calls as they arrive (see Section 5.7)
  ```python
  # core/llm.py
  from anthropic import Anthropic
  client = Anthropic(api_key=...)
  
  def stream_response(messages, tools):
      with client.messages.stream(
          model="claude-haiku-4-5-20251001",
          max_tokens=1024,
          system=SYSTEM_PROMPT,
          messages=messages,
          tools=tools,
      ) as stream:
          for text in stream.text_stream:
              yield text
  ```
- Default model: `claude-haiku-4-5-20251001` (fast, low cost, sufficient for voice)
- Fallback: `claude-sonnet-4-6` for complex tasks (configurable in `config.toml`)

**Step 3 — TTS (ElevenLabs):**
- Stream Claude's text response to ElevenLabs as it arrives (do not wait for full response)
- Play audio via `sounddevice` output stream
- Send amplitude data to frontend every ~50ms for orb animation
  ```python
  # core/tts.py
  from elevenlabs import ElevenLabs
  client = ElevenLabs(api_key=...)
  
  def stream_speech(text: str, voice_id: str):
      audio_stream = client.text_to_speech.stream(
          text=text,
          voice_id=voice_id,
          model_id="eleven_flash_v2_5",  # lowest latency model
      )
      for chunk in audio_stream:
          yield chunk  # raw audio bytes
  ```

**Latency target:** < 1.5s from end of user speech to start of ZARA audio response.

---

### 5.7 Claude Task Engine

**Role:** Claude is not just a chatbot — it is ZARA's task executor. When given a task, Claude uses tool calls to perform it, saves results to `~/zara/tasks/`, then gives the user a concise summary.

**Design principle — Concise Output Mode:**
> Claude should never read out walls of text. For any task that produces structured data (tables, lists, file contents), Claude:
> 1. Performs the task silently
> 2. Saves the full output to `~/zara/tasks/{task_id}/output.{ext}`
> 3. Responds verbally with a 1-2 sentence summary: "Done — I found 3 priority emails from today. I've saved the summary to your tasks folder, want me to read them out?"

**Available Tools (defined in `backend/tools/`):**

| Tool | Function | Description |
|---|---|---|
| `create_file` | `file_ops.py` | Create a new file at a given path |
| `read_file` | `file_ops.py` | Read file contents (truncated if > 10KB) |
| `write_file` | `file_ops.py` | Overwrite file contents |
| `list_directory` | `file_ops.py` | List files in a directory |
| `run_command` | `shell_exec.py` | Run a shell command (30s timeout, stdout/stderr captured) |
| `search_web` | `web_search.py` | Search the web and return top results |
| `get_calendar_events` | `calendar.py` | Fetch today's/upcoming Google Calendar events |
| `get_priority_emails` | `email_reader.py` | Fetch unread priority emails from Gmail |
| `save_task_output` | built-in | Save any string/data to `~/zara/tasks/{id}/` |

**Tool definitions are passed to Claude as the `tools` parameter** in every API call. Claude decides when to use them.

**System Prompt (stored in `backend/core/llm.py`):**
```
You are ZARA, a personal voice assistant running on the user's computer.
You are concise, helpful, and action-oriented. You execute tasks directly using your tools.

Rules:
- Keep all spoken responses under 3 sentences unless the user asks for more detail.
- When a task produces a file or structured output, save it to ~/zara/tasks/ and summarize it verbally.
- Never read out raw file contents or tables aloud — summarize instead.
- Always confirm before running shell commands that modify system state.
- Address the user by name if you know it (check memory first).
- If unsure, ask one clarifying question — don't guess.
```

**Task logging (SQLite `tasks` table):**
```sql
CREATE TABLE tasks (
    id          TEXT PRIMARY KEY,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    summary     TEXT,           -- 1-line description of what was requested
    status      TEXT,           -- 'running' | 'completed' | 'failed'
    output_path TEXT,           -- path to ~/zara/tasks/{id}/
    duration_ms INTEGER,
    session_id  TEXT
);
```

---

### 5.8 SQLite Memory

**Database location:** `~/zara/zara.db`

**Schema:**

```sql
-- Sessions: each activation (wake word → idle) is one session
CREATE TABLE sessions (
    id          TEXT PRIMARY KEY,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    duration_ms INTEGER,
    transcript  TEXT,           -- full user transcript for this session
    summary     TEXT            -- Claude's 1-line summary of what happened
);

-- Messages: individual exchanges within a session
CREATE TABLE messages (
    id          TEXT PRIMARY KEY,
    session_id  TEXT REFERENCES sessions(id),
    role        TEXT,           -- 'user' | 'assistant'
    content     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Tasks: Claude tool-call executions
CREATE TABLE tasks (
    id          TEXT PRIMARY KEY,
    session_id  TEXT REFERENCES sessions(id),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    summary     TEXT,
    status      TEXT,
    output_path TEXT,
    duration_ms INTEGER
);

-- FTS5 virtual table for memory search
CREATE VIRTUAL TABLE memory_fts USING fts5(
    content,
    session_id UNINDEXED,
    created_at UNINDEXED,
    content='messages',
    content_rowid='rowid'
);

-- Trigger to keep FTS in sync
CREATE TRIGGER messages_ai AFTER INSERT ON messages BEGIN
    INSERT INTO memory_fts(rowid, content, session_id, created_at)
    VALUES (new.rowid, new.content, new.session_id, new.created_at);
END;
```

**Memory context for Claude:** Before each LLM call, fetch the last N relevant memories:
```python
def get_context(query: str, n: int = 5) -> list[str]:
    conn.execute(
        "SELECT content FROM memory_fts WHERE memory_fts MATCH ? ORDER BY rank LIMIT ?",
        (query, n)
    )
```

---

## 6. Feature Specifications

### 6.1 Morning Briefing

**Trigger:** First wake word activation of the day (checked via `SELECT MAX(created_at) FROM sessions WHERE date(created_at) = date('now')`)

**Behavior:**
1. ZARA wakes up, checks if briefing has been delivered today
2. If not: fetches calendar events + priority emails in parallel
3. Claude synthesizes a 30-45 second briefing
4. TTS streams the briefing
5. Briefing transcript saved to `~/zara/briefings/YYYY-MM-DD.md`
6. After briefing: ZARA stays in LISTENING state for follow-up commands

**Briefing format (Claude prompt):**
```
Summarize today's schedule and priority emails as a concise morning briefing.
Keep it under 60 seconds of speech. Format:
1. Date and day of week
2. Top 3 calendar events today (time + title)
3. Number of unread priority emails, and the top 1-2 subjects
4. One closing line (e.g., "Looks like a busy afternoon — anything you want me to help with?")
```

### 6.2 Follow-up Window

After ZARA finishes speaking:
- Start a 5-second silence timer
- If user speaks within 5 seconds → process as follow-up (no re-wake needed)
- If silence > 5 seconds → return to IDLE
- Visual indicator: orb dims slowly during the 5-second window

### 6.3 Task Output Saving

Every Claude task that produces output:
- Gets a UUID `task_id`
- Output saved to `~/zara/tasks/{task_id}/`
- Dashboard Task Feed updates in real time via WebSocket
- ZARA announces: "Done — I've saved it to your ZARA tasks folder"

### 6.4 Config File (`~/zara/config.toml`)

```toml
[api_keys]
anthropic = ""
openai = ""
elevenlabs = ""
picovoice = ""

[voice]
elevenlabs_voice_id = "21m00Tcm4TlvDq8ikWAM"  # default ElevenLabs voice
tts_model = "eleven_flash_v2_5"
wake_word_path = ""  # path to .ppn file, empty = use dev keyword

[llm]
default_model = "claude-haiku-4-5-20251001"
complex_task_model = "claude-sonnet-4-6"

[preferences]
user_name = ""
follow_up_timeout_seconds = 5
morning_briefing_enabled = true
startup_with_os = true

[paths]
zara_root = "~/zara"
```

---

## 7. API Integrations

### 7.1 Anthropic (Claude)

- **SDK:** `anthropic` 0.104.0
- **Models:** `claude-haiku-4-5-20251001` (default), `claude-sonnet-4-6` (complex tasks)
- **Usage:** Streaming messages with tool use
- **Docs:** https://docs.anthropic.com/en/api/

### 7.2 OpenAI (Whisper STT)

- **SDK:** `openai` 2.17.0
- **Model:** `whisper-1`
- **Usage:** `client.audio.transcriptions.create()`
- **Docs:** https://platform.openai.com/docs/api-reference/audio

### 7.3 ElevenLabs (TTS)

- **SDK:** `elevenlabs` 2.45.0
- **Model:** `eleven_flash_v2_5` (lowest latency)
- **Usage:** `client.text_to_speech.stream()` for streaming audio
- **Docs:** https://elevenlabs.io/docs/api-reference/text-to-speech

### 7.4 Picovoice (Wake Word)

- **SDK:** `pvporcupine` 4.0.2
- **AccessKey:** Free at https://picovoice.ai/console/
- **Wake phrase:** "Wakeup ZARA" (custom `.ppn`) or dev keyword during development
- **Docs:** https://picovoice.ai/docs/porcupine/

### 7.5 Google Calendar + Gmail (Optional for MVP)

- **Auth:** OAuth 2.0 (stored in `~/zara/google_token.json`)
- **Libraries:** `google-api-python-client`, `google-auth-oauthlib`
- **Scopes:** `calendar.readonly`, `gmail.readonly`
- **Note:** Can be skipped for initial MVP — morning briefing gracefully skips if not configured

---

## 8. Setup & Installation Flow

### Prerequisites

| Tool | Version | Install |
|---|---|---|
| Bun | latest | https://bun.sh |
| Rust + Cargo | stable | https://rustup.rs |
| Python | ≥ 3.10 | https://python.org/downloads |
| uv | latest | `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"` |
| Microsoft C++ Build Tools | latest | Required for Rust on Windows — https://visualstudio.microsoft.com/visual-cpp-build-tools/ |
| WebView2 Runtime | latest | Pre-installed on Windows 11. If missing: https://developer.microsoft.com/en-us/microsoft-edge/webview2/ |

---

### Developer Setup (from source)

```bash
# 1. Clone the repo
git clone https://github.com/your-org/zara
cd zara

# 2. Install frontend dependencies
bun install

# 3. Set up Python backend with uv
cd backend
uv sync                  # creates .venv + installs all deps from pyproject.toml + uv.lock
cd ..

# 4. Copy .env template and fill in API keys
cp backend/.env.example backend/.env
# Edit backend/.env with your keys (or use the setup wizard later)

# 5. Run in dev mode — two terminals:

# Terminal 1: Python backend (uv run keeps it inside the venv)
cd backend && uv run uvicorn main:app --port 8765 --reload

# Terminal 2: Tauri frontend
bun run tauri dev
```

**Adding a new Python dependency:**
```bash
cd backend
uv add <package-name>          # adds to pyproject.toml + updates uv.lock
uv add --dev <package-name>    # dev-only dependency (e.g. testing tools)
```

**Removing a dependency:**
```bash
cd backend
uv remove <package-name>
```

---

### Production Build

```bash
# Step 1: Build Python sidecar binary
cd backend
uv run pyinstaller --onefile main.py -n server --clean

# Windows: copy to Tauri binaries dir with platform suffix
cp dist/server.exe ../src-tauri/binaries/server-x86_64-pc-windows-msvc.exe

# macOS:
# cp dist/server ../src-tauri/binaries/server-aarch64-apple-darwin   (Apple Silicon)
# cp dist/server ../src-tauri/binaries/server-x86_64-apple-darwin    (Intel)

cd ..

# Step 2: Build Tauri app + installer
bun run tauri build
# Output: src-tauri/target/release/bundle/
#   Windows: nsis/ZARA_0.1.0_x64-setup.exe  (recommended)
#            msi/ZARA_0.1.0_x64_en-US.msi
```

---

### Desktop App Distribution

#### Installer Outputs

Tauri builds the following installers from `bun run tauri build`:

| Platform | File | Location |
|---|---|---|
| Windows (NSIS) | `ZARA_x.x.x_x64-setup.exe` | `src-tauri/target/release/bundle/nsis/` |
| Windows (MSI) | `ZARA_x.x.x_x64_en-US.msi` | `src-tauri/target/release/bundle/msi/` |
| macOS (DMG) | `ZARA_x.x.x_x64.dmg` | `src-tauri/target/release/bundle/dmg/` |

> **Recommended for distribution:** NSIS `.exe` on Windows (smaller, user-friendly installer wizard). `.msi` is for enterprise/IT deployment via Group Policy.

#### Tauri Bundle Config (`src-tauri/tauri.conf.json`)

```json
{
  "productName": "ZARA",
  "version": "0.1.0",
  "identifier": "ai.zara.app",
  "bundle": {
    "active": true,
    "targets": "all",
    "icon": ["icons/32x32.png", "icons/128x128.png", "icons/icon.icns", "icons/icon.ico"],
    "externalBin": ["binaries/server"],
    "windows": {
      "certificateThumbprint": null,
      "digestAlgorithm": "sha256",
      "timestampUrl": ""
    },
    "nsis": {
      "displayLanguageSelector": false,
      "languages": ["English"],
      "installMode": "currentUser"
    }
  }
}
```

> `installMode: "currentUser"` means the installer does NOT require admin/UAC elevation — users can install ZARA without IT permissions.

#### Tauri Updater (Auto-update)

Add to `src-tauri/tauri.conf.json` to enable silent background updates:

```json
{
  "plugins": {
    "updater": {
      "active": true,
      "pubkey": "YOUR_PUBLIC_KEY_HERE",
      "endpoints": [
        "https://github.com/your-org/zara/releases/latest/download/latest.json"
      ],
      "dialog": false,
      "windows": {
        "installMode": "quiet"
      }
    }
  }
}
```

Generate the key pair once:
```bash
bun run tauri signer generate -w ~/.tauri/zara.key
# Save the public key to tauri.conf.json, keep private key secret
```

`latest.json` (uploaded to GitHub Releases with each release):
```json
{
  "version": "0.2.0",
  "notes": "Bug fixes and improvements",
  "pub_date": "2026-05-23T00:00:00Z",
  "platforms": {
    "windows-x86_64": {
      "signature": "...",
      "url": "https://github.com/your-org/zara/releases/download/v0.2.0/ZARA_0.2.0_x64-setup.exe"
    }
  }
}
```

---

### End-User Installation Instructions

These are the instructions a user sees when downloading ZARA (e.g. from a GitHub Releases page or website):

---

#### Installing ZARA on Windows

**Requirements:** Windows 10/11 (64-bit). No other software needed.

**Step 1 — Download**
Download `ZARA_x.x.x_x64-setup.exe` from the [Releases page](https://github.com/your-org/zara/releases/latest).

**Step 2 — Install**
Run the installer. It does not require administrator permissions. ZARA installs to `%LOCALAPPDATA%\ZARA\`.

**Step 3 — First Launch**
ZARA opens a setup wizard on first run. You will need:
- An [Anthropic API key](https://console.anthropic.com/) (Claude)
- An [OpenAI API key](https://platform.openai.com/api-keys) (Whisper STT)
- An [ElevenLabs API key](https://elevenlabs.io/) (voice output)
- A [Picovoice AccessKey](https://picovoice.ai/console/) (wake word — free)

The wizard tests each key before saving. Takes ~2 minutes.

**Step 4 — Start using ZARA**
After setup, ZARA lives in your system tray. Say **"Wakeup ZARA"** to activate.
ZARA will auto-start with Windows on next login.

**Uninstall:** Settings → Apps → ZARA → Uninstall. This removes the app but keeps your `~/zara/` data folder (delete manually if desired).

---

#### Installing ZARA on macOS

**Requirements:** macOS 12 Monterey or later.

**Step 1 — Download**
Download `ZARA_x.x.x_x64.dmg` (Intel) or `ZARA_x.x.x_aarch64.dmg` (Apple Silicon) from the Releases page.

**Step 2 — Install**
Open the `.dmg` and drag ZARA to your Applications folder.

**Step 3 — Allow the app** *(first launch only)*
macOS may show "ZARA cannot be opened because it is from an unidentified developer." To bypass:
```
System Settings → Privacy & Security → scroll down → "Open Anyway"
```
Or via Terminal: `xattr -dr com.apple.quarantine /Applications/ZARA.app`

**Step 4 — Grant microphone access**
On first launch, macOS will prompt for microphone access. Click **Allow** — ZARA cannot function without it.

**Step 5 — Setup wizard**
Same as Windows (enter API keys, test mic, test wake word).

---

### First-Run Setup Wizard

On first launch (detected by absence of `~/zara/config.toml`):

1. **Welcome screen** — ZARA introduction, what it does
2. **API Key entry** — Claude (required), OpenAI (required), ElevenLabs (required), Picovoice (required)
3. **Mic test** — Records 3 seconds, plays back. Confirms mic works.
4. **Wake word test** — Asks user to say "Wakeup ZARA". Confirms detection.
5. **Voice test** — ZARA speaks a test phrase via ElevenLabs. Confirms TTS works.
6. **Name + preferences** — User's name, briefing on/off, startup on/off
7. **Health check** — Tests all APIs, shows pass/fail per service
8. **Done** — Creates `~/zara/` directory structure, writes `config.toml`, starts ZARA

---

## 9. Data Flow Diagrams

### Wake → Response Flow

```
[Microphone] ──sounddevice──► [Porcupine]
                                    │
                            wake word detected
                                    │
                                    ▼
                          [State: LISTENING]
                          [WS: state_change → listening]
                                    │
                         record until silence
                                    │
                                    ▼
                          [OpenAI Whisper API]
                          [WS: transcript → "..."]
                                    │
                            transcript text
                                    │
                                    ▼
                          [State: THINKING]
                          [WS: state_change → thinking]
                                    │
                    SQLite FTS5 memory context fetch
                                    │
                                    ▼
                          [Anthropic Claude API]
                          streaming response + tool calls
                                    │
                     ┌──────────────┴──────────────┐
                     ▼                             ▼
              [Tool Call]                  [Text Response]
              execute tool                 stream chunks
              save to ~/zara/tasks/       [WS: llm_chunk]
                     │                             │
                     └──────────────┬──────────────┘
                                    ▼
                          [State: SPEAKING]
                          [ElevenLabs stream()]
                          [WS: tts_playing]
                          [WS: audio_amplitude → 0.0–1.0]
                                    │
                              audio plays
                                    │
                          follow-up window (5s)
                                    │
                     ┌──────────────┴──────────────┐
                     ▼                             ▼
             user speaks again               silence > 5s
             → LISTENING                    → IDLE
```

---

## 10. MVP Scope — In/Out

### In MVP

- [x] Wake word detection (Porcupine, dev keyword or custom `.ppn`)
- [x] Whisper STT
- [x] Claude as LLM + task executor (file ops, shell commands)
- [x] ElevenLabs streaming TTS
- [x] Three.js animated orb with state reactions
- [x] Tauri system tray app (Windows primary, macOS secondary)
- [x] Python FastAPI backend as sidecar
- [x] SQLite FTS5 memory
- [x] CCS-style dashboard (Hero, Pipeline, Task Feed, Memory, Session Chart)
- [x] Concise output mode (summarize → save to `~/zara/tasks/`)
- [x] `~/zara/` directory structure
- [x] `config.toml` configuration
- [x] First-run setup wizard
- [x] Morning briefing (calendar + email — gracefully skipped if Google not configured)
- [x] Follow-up window (5s post-response listening)
- [x] Desktop installer (`.exe` on Windows)

### Post-MVP (v2+)

- [ ] SpeechBrain voice biometrics (owner verification gate)
- [ ] Google OAuth / MCP Server integration for calendar + email
- [ ] Advanced OS automation (window management, DND, system settings)
- [ ] macOS + Linux full support
- [ ] Multi-wake-word support
- [ ] Custom voice cloning (ElevenLabs voice lab)
- [ ] i18n / multi-language
- [ ] Plugin system for custom tools

---

## 11. Development Phases

### Phase 1 — Backend Pipeline (Week 1)
Goal: Voice pipeline works end-to-end in terminal (no UI)

- [ ] `backend/` project scaffold with `uv init`, `pyproject.toml`, `config.py`
- [ ] `uv sync` verified — all deps install cleanly
- [ ] `core/wake_word.py` — Porcupine listening loop
- [ ] `core/stt.py` — Whisper transcription
- [ ] `core/llm.py` — Claude streaming with tool definitions
- [ ] `core/tts.py` — ElevenLabs streaming playback
- [ ] `core/orchestrator.py` — State machine wiring all above
- [ ] `core/memory.py` — SQLite schema + read/write
- [ ] `tools/file_ops.py` + `tools/shell_exec.py` — Basic Claude tools
- [ ] `main.py` — FastAPI app + WebSocket endpoint
- [ ] Test: say "Wakeup ZARA", ask it to create a file, hear response

### Phase 2 — Tauri Shell + Orb (Week 2)
Goal: System tray app with working orb

- [ ] Tauri project scaffold (`bun run tauri init`)
- [ ] Install all frontend deps (`bun install`)
- [ ] Tailwind v4 setup (`@import "tailwindcss"` in globals.css)
- [ ] shadcn/ui init (`npx shadcn@latest init`)
- [ ] WebSocket client singleton (`lib/websocket.ts`)
- [ ] Zustand stores (`orbStore.ts`, `connectionStore.ts`)
- [ ] `Orb.tsx` — Three.js/R3F orb with 4 state visuals
- [ ] Tray icon setup in `lib.rs` with state-reactive icons
- [ ] Sidecar spawn on app start
- [ ] Test: orb reacts to backend state changes

### Phase 3 — Dashboard (Week 3)
Goal: Full dashboard with live data

- [ ] `AppSidebar.tsx` + `Topbar.tsx` layout
- [ ] `HeroBar.tsx` — 4 KPI tiles from SQLite
- [ ] `PipelineViz.tsx` — SVG bezier flow viz
- [ ] `TaskFeed.tsx` — TanStack Table with real task data
- [ ] `SessionChart.tsx` — Recharts area chart
- [ ] `MemoryBrowser.tsx` — FTS5 search UI
- [ ] TanStack Query hooks for all HTTP endpoints
- [ ] Motion page transitions
- [ ] Ambient glow background (emerald/rose based on connection state)

### Phase 4 — Setup Wizard + Polish (Week 4)
Goal: Installable, first-run ready

- [ ] Setup wizard flow (multi-step React pages)
- [ ] Health check endpoint + UI
- [ ] `config.toml` read/write from backend + frontend Settings page
- [ ] Morning briefing implementation
- [ ] Follow-up window logic in orchestrator
- [ ] `uv run pyinstaller` sidecar build script + Tauri bundle config
- [ ] Tauri updater keypair generation + `latest.json` workflow
- [ ] Windows NSIS installer build + test
- [ ] Write end-user install instructions (README / releases page)
- [ ] End-to-end QA: fresh install on clean machine with no dev tools installed

---

## 12. References

### Repos

| Reference | URL | Used for |
|---|---|---|
| CCS Dashboard | https://github.com/kaitranntt/ccs | Dashboard visual design, layout patterns, component architecture |
| Tauri v2 Sidecar Example | https://github.com/dieharders/example-tauri-v2-python-server-sidecar | Tauri + Python sidecar pattern |
| rogeriochaves/bmo | https://github.com/rogeriochaves/bmo | Wake word + Whisper + ElevenLabs pipeline reference |
| kristofferv98/VoiceProcessingToolkit | https://github.com/kristofferv98/VoiceProcessingToolkit | Porcupine + ElevenLabs + FastAPI reference |
| ElevenLabs Orb UI | https://ui.elevenlabs.io/docs/components/orb | Orb visual design reference |

### Documentation

| Docs | URL |
|---|---|
| Tauri v2 | https://v2.tauri.app |
| Tauri Sidecar | https://v2.tauri.app/develop/sidecar/ |
| Tauri System Tray | https://v2.tauri.app/learn/system-tray/ |
| Tauri Autostart Plugin | https://v2.tauri.app/plugin/autostart/ |
| Anthropic API | https://docs.anthropic.com/en/api/ |
| OpenAI Whisper API | https://platform.openai.com/docs/api-reference/audio |
| ElevenLabs TTS | https://elevenlabs.io/docs/api-reference/text-to-speech |
| Picovoice Porcupine | https://picovoice.ai/docs/porcupine/ |
| React Three Fiber | https://r3f.docs.pmnd.rs |
| Tailwind CSS v4 | https://tailwindcss.com/docs |
| shadcn/ui | https://ui.shadcn.com/docs |
| motion (Framer) | https://motion.dev/docs/react-upgrade-guide |
| FastAPI | https://fastapi.tiangolo.com |
| SQLite FTS5 | https://www.sqlite.org/fts5.html |
| uv | https://docs.astral.sh/uv/ |
| uv pyproject.toml | https://docs.astral.sh/uv/concepts/projects/dependencies/ |
| Tauri Updater | https://v2.tauri.app/plugin/updater/ |
| Tauri Bundle Config | https://v2.tauri.app/reference/config/#bundleconfig |
| PyInstaller | https://pyinstaller.org/en/stable/ |

---

*Last updated: 2026-05-23*
*Plan version: 1.1 — MVP (uv + desktop distribution)*
