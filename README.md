# ZARA — Voice Assistant

A local-first, AI-powered voice assistant that lives in your system tray. Say "Wakeup ZARA" and it listens, thinks (via Claude), and responds — running tasks, answering questions, reading your calendar, and maintaining memory of every session.

---

## Prerequisites

Install these before anything else.

| Tool | Version | Install |
|---|---|---|
| [Node.js](https://nodejs.org) | 18+ | Required by Bun |
| [Bun](https://bun.sh) | latest | `npm install -g bun` |
| [Rust + Cargo](https://rustup.rs) | stable | `rustup install stable` |
| [Python](https://python.org) | 3.10+ | python.org or Windows Store |
| [uv](https://astral.sh/uv) | latest | See below |
| [Visual Studio C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) | 2019+ | Required by Tauri on Windows |

**Install uv (Python package manager):**
```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**Install Tauri CLI:**
```bash
cargo install tauri-cli
```

---

## 1. Get API Keys

ZARA requires accounts and API keys from the following services:

| Service | Used For | Get Key |
|---|---|---|
| [Anthropic](https://console.anthropic.com) | Claude LLM (reasoning + tasks) | console.anthropic.com |
| [OpenAI](https://platform.openai.com) | Whisper STT (speech-to-text) | platform.openai.com |
| [ElevenLabs](https://elevenlabs.io) | Text-to-speech voice output | elevenlabs.io |
| [Picovoice](https://console.picovoice.ai) | Wake word detection | console.picovoice.ai (free) |

**For the wake word**, log in to the Picovoice Console:
1. Go to **Wake Word** → create a new keyword: `"Wakeup ZARA"`
2. Download the generated `.ppn` file
3. Save it somewhere accessible, e.g., `C:\Users\YourName\zara\wake_word.ppn`

> During development you can skip the custom `.ppn` and use a built-in keyword like `"jarvis"` — set `wake_word_path = ""` in the config and the backend will fall back to it.

---

## 2. Clone & Install Dependencies

```bash
git clone <repo-url>
cd zara
```

**Frontend:**
```bash
bun install
```

**Python backend:**
```bash
cd backend
uv sync
cd ..
```

---

## 3. Configure API Keys

On first run, the backend auto-creates `~/zara/config.toml`. You can either let it generate on first launch, or create it manually now:

**Create `C:\Users\YourName\zara\config.toml`:**
```toml
[api_keys]
openai = "sk-..."
picovoice = "your-picovoice-access-key"
anthropic = "sk-ant-..."
elevenlabs = "your-elevenlabs-api-key"

[voice]
wake_word_path = "C:/Users/YourName/zara/wake_word.ppn"

[llm]
default_model = "claude-haiku-4-5-20251001"

[preferences]
user_name = "Your Name"
follow_up_timeout_seconds = 4
morning_briefing_enabled = true
startup_with_os = true
```

Alternatively, use a `.env` file inside the `backend/` directory (env vars override `config.toml`):
```env
OPENAI_API_KEY=sk-...
PICOVOICE_ACCESS_KEY=...
ANTHROPIC_API_KEY=sk-ant-...
ELEVENLABS_API_KEY=...
```

---

## 4. Run in Development Mode

You need two terminals running simultaneously.

**Terminal 1 — Python backend:**
```bash
cd backend
uv run python main.py
```

The backend starts at `http://localhost:8765`. You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8765
ZARA backend ready. Listening for wake word...
```

**Terminal 2 — Tauri frontend:**
```bash
bun run tauri dev
```

This opens the dashboard window. The floating orb window also appears (300×300, always on top). The app icon appears in your system tray.

> In dev mode, Tauri does **not** spawn the Python sidecar automatically — you must run it manually as above.

---

## 5. Using ZARA

Once both processes are running:

1. **Say the wake word** — "Wakeup ZARA" (or "Jarvis" if using dev fallback)
2. The orb brightens and ZARA starts recording
3. **Speak your request** — ZARA records until you stop talking (~1.5s silence)
4. The orb turns amber while ZARA thinks (Claude processes your request)
5. ZARA responds via ElevenLabs voice and the orb pulses purple while speaking
6. A 4-second follow-up window stays open — you can continue the conversation naturally
7. After silence, ZARA returns to idle (dim orb)

**Dashboard:**
- Click the tray icon → **Open Dashboard** to view task history, pipeline status, session analytics, and memory search
- The **Memory** page lets you full-text search all past conversations
- The **Settings** page lets you update config without editing the TOML file

**Tray menu (right-click tray icon):**
- Open Dashboard
- Quit

### Triggering ZARA Without a Wake Word

If your microphone is unavailable, Picovoice isn't configured, or you just want to test the pipeline, you can manually trigger the voice pipeline via HTTP:

```bash
# Trigger voice pipeline (starts listening immediately)
curl -X POST http://localhost:8765/trigger
```

ZARA will skip the wake word detection and jump straight to the `LISTENING` state — speak your request and the full pipeline (STT → Claude → TTS) runs normally.

**Other useful curl commands:**

```bash
# Check backend status and current state
curl http://localhost:8765/status

# Check all service connections (OpenAI, Picovoice, SQLite)
curl http://localhost:8765/health

# List recent tasks
curl http://localhost:8765/tasks

# Get a specific task by ID
curl http://localhost:8765/tasks/<task_id>

# Search memory / past conversations
curl "http://localhost:8765/memory/search?q=your+search+term"

# List recent sessions
curl http://localhost:8765/memory/sessions

# View current config (API keys are redacted)
curl http://localhost:8765/config

# Update config at runtime (no restart required)
curl -X POST http://localhost:8765/config \
  -H "Content-Type: application/json" \
  -d '{"user_name": "Alex", "morning_briefing_enabled": false}'

# Save a memory entry
curl -X POST http://localhost:8765/memories \
  -H "Content-Type: application/json" \
  -d '{"type": "user", "key": "preferred_name", "value": "Alex"}'

# List all memories (optionally filter by type: user/feedback/project/reference)
curl http://localhost:8765/memories
curl "http://localhost:8765/memories?type=user"

# Delete a memory by key
curl -X DELETE http://localhost:8765/memories/preferred_name
```

---

## 6. Build for Production

### Step 1 — Build the Python sidecar

```bash
cd backend
uv run pyinstaller --onefile main.py -n server --clean
```

Copy the output binary to the Tauri binaries folder:
```bash
# Windows
cp backend/dist/server.exe src-tauri/binaries/server-x86_64-pc-windows-msvc.exe
```

### Step 2 — Build the Tauri installer

```bash
bun run tauri build
```

The installer (`ZARA_0.1.0_x64-setup.exe`) is output to `src-tauri/target/release/bundle/nsis/`.

The installer does **not** require admin rights (currentUser install). It includes the Python sidecar — end users do not need Python installed.

---

## 7. Data & Files

Everything ZARA produces lives in `~/zara/` (`C:\Users\YourName\zara\`):

```
~/zara/
  config.toml          ← API keys and preferences (edit this to configure ZARA)
  zara.db              ← SQLite database (sessions, tasks, memory, FTS5 search index)
  wake_word.ppn        ← Picovoice wake word model file
  tasks/               ← Claude task outputs (files created or written by ZARA)
  logs/                ← Session logs in JSONL format
  briefings/           ← Morning briefing transcripts
```

---

## 8. Troubleshooting

**Backend won't start / "ModuleNotFoundError"**
```bash
cd backend && uv sync
```

**Wake word not detected**
- Check `wake_word_path` in `config.toml` points to a valid `.ppn` file
- Verify `picovoice` API key is correct at [console.picovoice.ai](https://console.picovoice.ai)
- Confirm your microphone is the system default input device

**"OPENAI_API_KEY not set" / STT fails**
- Add `OPENAI_API_KEY` to `~/zara/config.toml` under `[api_keys]` or to `backend/.env`

**Orb not connecting / dashboard shows disconnected**
- Make sure the Python backend is running (`uv run python main.py`)
- Confirm it's on port 8765 — check for port conflicts with `netstat -an | findstr 8765`

**Tauri build fails on Windows**
- Ensure Visual Studio C++ Build Tools are installed (MSVC toolchain)
- Run `rustup target add x86_64-pc-windows-msvc`

**No audio output**
- Verify your ElevenLabs API key and that you have remaining credits
- Check your system default audio output device
