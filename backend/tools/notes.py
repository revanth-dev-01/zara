"""Personal notes — create, read, list, delete."""
import logging
from pathlib import Path

from config import ZARA_ROOT

log = logging.getLogger("zara.tools.notes")

_NOTES_DIR = ZARA_ROOT / "notes"


def _safe(title: str) -> str:
    return "".join(c if c.isalnum() or c == "-" else "_" for c in title).strip("_")


def _dir() -> Path:
    _NOTES_DIR.mkdir(parents=True, exist_ok=True)
    return _NOTES_DIR


def create_note(title: str, content: str) -> str:
    path = _dir() / f"{_safe(title)}.md"
    path.write_text(f"# {title}\n\n{content}", encoding="utf-8")
    log.info("Note saved: %s", path.name)
    return f"Note '{title}' saved."


def list_notes() -> str:
    files = sorted(_dir().glob("*.md"))
    if not files:
        return "No notes saved yet."
    titles = [f.stem.replace("_", " ") for f in files]
    return "Notes: " + ", ".join(titles)


def read_note(title: str) -> str:
    path = _dir() / f"{_safe(title)}.md"
    if not path.exists():
        matches = [f for f in _dir().glob("*.md") if title.lower() in f.stem.lower()]
        if matches:
            path = matches[0]
        else:
            return f"Note '{title}' not found. {list_notes()}"
    return path.read_text(encoding="utf-8")


def delete_note(title: str) -> str:
    path = _dir() / f"{_safe(title)}.md"
    if not path.exists():
        return f"Note '{title}' not found."
    path.unlink()
    log.info("Note deleted: %s", path.name)
    return f"Note '{title}' deleted."
