"""ZARA FastAPI backend — WebSocket + HTTP server."""
import asyncio
import logging
import time
from contextlib import asynccontextmanager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logging.getLogger("googleapiclient.discovery_cache").setLevel(logging.WARNING)

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from core.memory import get_global_store
from core.orchestrator import ZaraOrchestrator
from models import ConfigUpdate

# ── Globals ───────────────────────────────────────────────────────────────────

_start_time = time.time()
_clients: set[WebSocket] = set()
_memory = get_global_store()
_orchestrator: ZaraOrchestrator | None = None


# ── Broadcast ─────────────────────────────────────────────────────────────────

async def broadcast(msg: dict):
    dead = set()
    for ws in _clients:
        try:
            await ws.send_json(msg)
        except Exception:
            dead.add(ws)
    _clients.difference_update(dead)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _orchestrator
    loop = asyncio.get_event_loop()
    _orchestrator = ZaraOrchestrator(
        broadcast=lambda msg: asyncio.run_coroutine_threadsafe(broadcast(msg), loop)
    )
    _orchestrator.start(loop)
    yield
    if _orchestrator:
        _orchestrator.stop()


app = FastAPI(title="ZARA Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:1420", "tauri://localhost"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── WebSocket ─────────────────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    _clients.add(ws)
    if _orchestrator:
        await ws.send_json({"type": "state_change", "state": _orchestrator.state.value})
    try:
        while True:
            data = await ws.receive_json()
            if data.get("type") == "ping":
                await ws.send_json({"type": "pong"})
    except WebSocketDisconnect:
        _clients.discard(ws)


# ── HTTP endpoints ────────────────────────────────────────────────────────────

@app.get("/status")
def get_status():
    stats = _memory.get_stats()
    return {
        "state": _orchestrator.state.value if _orchestrator else "idle",
        "connected_clients": len(_clients),
        "uptime_seconds": round(time.time() - _start_time, 1),
        **stats,
    }


@app.get("/tasks")
def list_tasks():
    return _memory.get_tasks()


@app.get("/tasks/{task_id}")
def get_task(task_id: str):
    from fastapi import HTTPException
    task = _memory.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/memory/search")
def search_memory(q: str = ""):
    if not q:
        return []
    return _memory.search_memory(q)


@app.get("/memory/sessions")
def list_sessions():
    return _memory.get_recent_sessions()


@app.get("/memories")
def list_memories(type: str = ""):
    """List structured memories, optionally filtered by type."""
    return _memory.get_memories(type or None)


@app.post("/memories")
def save_memory(payload: dict):
    """Save or update a structured memory."""
    t = payload.get("type", "")
    key = payload.get("key", "")
    value = payload.get("value", "")
    if t not in ("user", "feedback", "project", "reference") or not key or not value:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="type, key, and value required; type must be user/feedback/project/reference")
    _memory.save_memory(t, key, value)
    return {"ok": True}


@app.delete("/memories/{key}")
def delete_memory(key: str):
    """Delete a memory by key."""
    _memory.delete_memory(key)
    return {"ok": True}


@app.get("/config")
def get_config():
    from core.llm import DEFAULT_MODEL
    return {
        "wake_word_path": settings.wake_word_path,
        "default_model": settings.default_model or DEFAULT_MODEL,
        "user_name": settings.user_name,
        "follow_up_timeout_seconds": settings.follow_up_timeout_seconds,
        "morning_briefing_enabled": settings.morning_briefing_enabled,
        "openai_configured": bool(settings.openai_api_key),
        "picovoice_configured": bool(settings.picovoice_access_key),
    }


@app.post("/config")
def update_config(update: ConfigUpdate):
    import sys
    from config import ZARA_ROOT

    cfg_path = ZARA_ROOT / "config.toml"
    current: dict = {}

    if cfg_path.exists():
        if sys.version_info >= (3, 11):
            import tomllib
        else:
            try:
                import tomllib  # type: ignore
            except ImportError:
                tomllib = None  # type: ignore
        if tomllib:
            with open(cfg_path, "rb") as f:
                current = tomllib.load(f)

    data = update.model_dump(exclude_none=True)
    key_map = {
        "openai_api_key":  ("api_keys", "openai"),
        "picovoice_access_key": ("api_keys", "picovoice"),
        "wake_word_path": ("voice", "wake_word_path"),
        "default_model": ("llm", "default_model"),
        "user_name": ("preferences", "user_name"),
        "follow_up_timeout_seconds": ("preferences", "follow_up_timeout_seconds"),
        "morning_briefing_enabled": ("preferences", "morning_briefing_enabled"),
    }
    for field, (section, key) in key_map.items():
        if field in data:
            current.setdefault(section, {})[key] = data[field]

    lines = []
    for section, pairs in current.items():
        lines.append(f"[{section}]")
        for k, v in pairs.items():
            if isinstance(v, bool):
                lines.append(f"{k} = {'true' if v else 'false'}")
            elif isinstance(v, (int, float)):
                lines.append(f"{k} = {v}")
            else:
                lines.append(f'{k} = "{v}"')
        lines.append("")
    cfg_path.write_text("\n".join(lines))
    return {"ok": True}


@app.get("/health")
def health_check():
    results: dict[str, str] = {"backend": "ok"}

    if settings.openai_api_key:
        try:
            from openai import OpenAI
            OpenAI(api_key=settings.openai_api_key).models.list()
            results["openai"] = "ok"
        except Exception as e:
            results["openai"] = f"error: {str(e)[:80]}"
    else:
        results["openai"] = "unconfigured"

    results["picovoice"] = "ok" if settings.picovoice_access_key else "unconfigured"

    try:
        _memory.get_stats()
        results["database"] = "ok"
    except Exception as e:
        results["database"] = f"error: {e}"

    return results


@app.post("/trigger")
def manual_trigger():
    """Manually trigger voice pipeline for dev/testing."""
    if _orchestrator:
        _orchestrator.trigger()
        return {"ok": True}
    return {"ok": False, "error": "Orchestrator not running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8765)
