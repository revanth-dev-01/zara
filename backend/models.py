"""Pydantic models for WebSocket messages and core data types."""
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel


class OrbState(str, Enum):
    idle = "idle"
    listening = "listening"
    thinking = "thinking"
    speaking = "speaking"


class TaskStatus(str, Enum):
    running = "running"
    completed = "completed"
    failed = "failed"


# ── WebSocket messages: Backend → Frontend ────────────────────────────────────

class StateChange(BaseModel):
    type: str = "state_change"
    state: OrbState


class AudioAmplitude(BaseModel):
    type: str = "audio_amplitude"
    value: float  # 0.0–1.0


class Transcript(BaseModel):
    type: str = "transcript"
    text: str


class LLMChunk(BaseModel):
    type: str = "llm_chunk"
    text: str


class TTSPlaying(BaseModel):
    type: str = "tts_playing"


class Task(BaseModel):
    id: str
    created_at: str
    summary: str
    status: TaskStatus
    output_path: Optional[str] = None
    duration_ms: Optional[int] = None
    session_id: Optional[str] = None


class TaskUpdate(BaseModel):
    type: str = "task_update"
    task: Task


class ErrorMessage(BaseModel):
    type: str = "error"
    message: str


class ToolEvent(BaseModel):
    type: str  # "tool_start" or "tool_done"
    tool_name: str
    risk: str   # "LOW" | "MEDIUM" | "HIGH"
    result: Optional[str] = None


class MemoryItem(BaseModel):
    type: str   # "user" | "feedback" | "project" | "reference"
    key: str
    value: str
    created_at: Optional[float] = None
    updated_at: Optional[float] = None


# ── HTTP response models ───────────────────────────────────────────────────────

class StatusResponse(BaseModel):
    state: OrbState
    connected_clients: int
    uptime_seconds: float


class MemoryResult(BaseModel):
    content: str
    session_id: str
    created_at: str


class ConfigUpdate(BaseModel):
    openai_api_key: Optional[str] = None
    picovoice_access_key: Optional[str] = None
    wake_word_path: Optional[str] = None
    default_model: Optional[str] = None
    user_name: Optional[str] = None
    follow_up_timeout_seconds: Optional[int] = None
    morning_briefing_enabled: Optional[bool] = None
