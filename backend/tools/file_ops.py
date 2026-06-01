"""File operation tools for Claude."""
import uuid
from pathlib import Path

from config import ZARA_ROOT

MAX_READ_BYTES = 10 * 1024  # 10KB


def _resolve(path: str) -> Path:
    p = Path(path).expanduser()
    return p


def create_file(path: str, content: str) -> str:
    p = _resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"Created: {p}"


def read_file(path: str) -> str:
    p = _resolve(path)
    if not p.exists():
        return f"Error: {p} does not exist"
    data = p.read_bytes()
    if len(data) > MAX_READ_BYTES:
        return data[:MAX_READ_BYTES].decode("utf-8", errors="replace") + "\n[truncated]"
    return data.decode("utf-8", errors="replace")


def write_file(path: str, content: str) -> str:
    p = _resolve(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"Written: {p}"


def list_directory(path: str) -> str:
    p = _resolve(path)
    if not p.exists():
        return f"Error: {p} does not exist"
    if not p.is_dir():
        return f"Error: {p} is not a directory"
    entries = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name))
    lines = [f"{'[DIR] ' if e.is_dir() else '      '}{e.name}" for e in entries[:100]]
    return "\n".join(lines) or "(empty)"


def save_task_output(task_id: str, content: str, extension: str = "txt") -> str:
    out_dir = ZARA_ROOT / "tasks" / task_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"output.{extension}"
    out_file.write_text(content, encoding="utf-8")

    # Persist a completed task record so it shows in the dashboard
    first_line = content.split("\n")[0].strip()
    # Use the filename stem as summary if first line looks like raw content (URL, code, etc.)
    if first_line.startswith(("http", "#", "{", "[", "<")) or len(first_line) > 80:
        summary = f"Task {task_id[:8]} ({extension})"
    else:
        summary = first_line[:120] or f"Task {task_id[:8]}"
    try:
        from core.memory import get_global_store
        get_global_store().record_task(task_id, summary, str(out_file))
    except Exception:
        pass  # Never break the tool call over a DB write

    return f"Saved to {out_file}"
