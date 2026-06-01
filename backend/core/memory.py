"""SQLite FTS5 memory store — sessions, messages, tasks, structured memories."""
import logging
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Optional

from config import ZARA_ROOT

log = logging.getLogger("zara.memory")

DB_PATH = ZARA_ROOT / "zara.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    duration_ms INTEGER,
    transcript  TEXT,
    summary     TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id          TEXT PRIMARY KEY,
    session_id  TEXT REFERENCES sessions(id),
    role        TEXT,
    content     TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tasks (
    id          TEXT PRIMARY KEY,
    session_id  TEXT REFERENCES sessions(id),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    summary     TEXT,
    status      TEXT,
    output_path TEXT,
    duration_ms INTEGER
);

CREATE TABLE IF NOT EXISTS memories (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    type           TEXT NOT NULL CHECK(type IN ('user', 'feedback', 'project', 'reference')),
    key            TEXT NOT NULL,
    value          TEXT NOT NULL,
    source_session TEXT,
    created_at     REAL NOT NULL DEFAULT (unixepoch('now', 'subsec')),
    updated_at     REAL NOT NULL DEFAULT (unixepoch('now', 'subsec')),
    UNIQUE(type, key)
);

CREATE TABLE IF NOT EXISTS dream_log (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    completed_at        REAL NOT NULL,
    sessions_processed  INTEGER NOT NULL DEFAULT 0
);

CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
    content,
    session_id UNINDEXED,
    created_at UNINDEXED,
    content='messages',
    content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS messages_ai AFTER INSERT ON messages BEGIN
    INSERT INTO memory_fts(rowid, content, session_id, created_at)
    VALUES (new.rowid, new.content, new.session_id, new.created_at);
END;
"""


class MemoryStore:
    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ── Sessions ──────────────────────────────────────────────────────────────

    def create_session(self, session_id: Optional[str] = None) -> str:
        sid = session_id or str(uuid.uuid4())
        self.conn.execute("INSERT INTO sessions (id) VALUES (?)", (sid,))
        self.conn.commit()
        return sid

    def close_session(self, session_id: str, duration_ms: int, transcript: str, summary: str):
        self.conn.execute(
            "UPDATE sessions SET duration_ms=?, transcript=?, summary=? WHERE id=?",
            (duration_ms, transcript, summary, session_id),
        )
        self.conn.commit()

    def get_recent_sessions(self, limit: int = 20) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM sessions ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def briefing_delivered_today(self) -> bool:
        row = self.conn.execute(
            "SELECT id FROM sessions WHERE date(created_at) = date('now') LIMIT 1"
        ).fetchone()
        return row is not None

    # ── Messages ──────────────────────────────────────────────────────────────

    def add_message(self, session_id: str, role: str, content: str) -> str:
        mid = str(uuid.uuid4())
        self.conn.execute(
            "INSERT INTO messages (id, session_id, role, content) VALUES (?,?,?,?)",
            (mid, session_id, role, content),
        )
        self.conn.commit()
        return mid

    # ── Tasks ─────────────────────────────────────────────────────────────────

    def create_task(self, session_id: str, summary: str) -> str:
        tid = str(uuid.uuid4())
        self.conn.execute(
            "INSERT INTO tasks (id, session_id, summary, status) VALUES (?,?,?,'running')",
            (tid, session_id, summary),
        )
        self.conn.commit()
        return tid

    def record_task(
        self,
        task_id: str,
        summary: str,
        output_path: str,
        session_id: Optional[str] = None,
    ) -> None:
        """Upsert a completed task record (called by save_task_output tool)."""
        self.conn.execute(
            """INSERT INTO tasks (id, session_id, summary, status, output_path)
               VALUES (?, ?, ?, 'completed', ?)
               ON CONFLICT(id) DO UPDATE SET
                   status='completed', output_path=excluded.output_path""",
            (task_id, session_id, summary[:120], output_path),
        )
        self.conn.commit()

    def update_task(
        self,
        task_id: str,
        status: str,
        output_path: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ):
        self.conn.execute(
            "UPDATE tasks SET status=?, output_path=?, duration_ms=? WHERE id=?",
            (status, output_path, duration_ms, task_id),
        )
        self.conn.commit()

    def get_tasks(self, limit: int = 50) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_task(self, task_id: str) -> Optional[dict]:
        row = self.conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        return dict(row) if row else None

    # ── FTS Search ────────────────────────────────────────────────────────────

    @staticmethod
    def _fts_query(text: str) -> str:
        import re
        words = re.findall(r"[a-zA-Z0-9]+", text)
        return " ".join(words)

    def get_context(self, query: str, n: int = 5) -> list[str]:
        safe = self._fts_query(query)
        if not safe:
            return []
        try:
            rows = self.conn.execute(
                "SELECT content FROM memory_fts WHERE memory_fts MATCH ? ORDER BY rank LIMIT ?",
                (safe, n),
            ).fetchall()
        except Exception:
            return []
        return [r["content"] for r in rows]

    def search_memory(self, query: str, limit: int = 20) -> list[dict]:
        safe = self._fts_query(query)
        if not safe:
            return []
        try:
            rows = self.conn.execute(
                "SELECT content, session_id, created_at FROM memory_fts "
                "WHERE memory_fts MATCH ? ORDER BY rank LIMIT ?",
                (safe, limit),
            ).fetchall()
        except Exception:
            rows = []
        return [dict(r) for r in rows]

    # ── Structured Memories (4-type taxonomy) ─────────────────────────────────

    def save_memory(self, type: str, key: str, value: str, source_session: str = "") -> None:
        now = time.time()
        self.conn.execute(
            """INSERT INTO memories (type, key, value, source_session, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(type, key) DO UPDATE SET
                   value=excluded.value,
                   source_session=excluded.source_session,
                   updated_at=excluded.updated_at""",
            (type, key, value, source_session, now, now),
        )
        self.conn.commit()
        log.info("Memory saved [%s] %s", type, key)

    def get_memories(self, type: Optional[str] = None) -> list[dict]:
        if type:
            rows = self.conn.execute(
                "SELECT type, key, value, created_at, updated_at FROM memories "
                "WHERE type=? ORDER BY updated_at DESC",
                (type,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT type, key, value, created_at, updated_at FROM memories "
                "ORDER BY type, updated_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_memory(self, key: str) -> None:
        self.conn.execute("DELETE FROM memories WHERE key=?", (key,))
        self.conn.commit()

    def get_memory_context(self, query: str = "") -> str:
        """Build a formatted context string: structured memories + relevant past conversations."""
        parts = []

        memories = self.get_memories()
        if memories:
            parts.append("=== Persistent Memories ===")
            for m in memories:
                parts.append(f"[{m['type']}] {m['key']}: {m['value']}")

        if query:
            fts = self.get_context(query, n=3)
            if fts:
                parts.append("\n=== Relevant Past Conversations ===")
                parts.extend(fts)

        return "\n".join(parts)

    # ── autoDream support ─────────────────────────────────────────────────────

    def get_dream_stats(self) -> dict:
        row = self.conn.execute(
            "SELECT completed_at FROM dream_log ORDER BY completed_at DESC LIMIT 1"
        ).fetchone()
        last_dream = row["completed_at"] if row else 0.0

        count = self.conn.execute(
            "SELECT COUNT(*) as c FROM sessions "
            "WHERE created_at > datetime(?, 'unixepoch') AND duration_ms IS NOT NULL",
            (last_dream,),
        ).fetchone()["c"]

        return {"last_dream_at": last_dream, "sessions_since_dream": count}

    def get_sessions_since_dream(self) -> list[dict]:
        stats = self.get_dream_stats()
        rows = self.conn.execute(
            """SELECT id, created_at, transcript, summary FROM sessions
               WHERE created_at > datetime(?, 'unixepoch')
               AND duration_ms IS NOT NULL AND transcript IS NOT NULL AND transcript != ''
               ORDER BY created_at ASC""",
            (stats["last_dream_at"],),
        ).fetchall()
        return [dict(r) for r in rows]

    def mark_dream_complete(self, sessions_processed: int = 0) -> None:
        self.conn.execute(
            "INSERT INTO dream_log (completed_at, sessions_processed) VALUES (?, ?)",
            (time.time(), sessions_processed),
        )
        self.conn.commit()

    # ── Stats ─────────────────────────────────────────────────────────────────

    def get_stats(self) -> dict:
        from datetime import datetime, timezone, timedelta
        _IST = timezone(timedelta(hours=5, minutes=30))

        sessions_today = self.conn.execute(
            "SELECT COUNT(*) as c FROM sessions WHERE date(created_at)=date('now')"
        ).fetchone()["c"]
        tasks_completed = self.conn.execute(
            "SELECT COUNT(*) as c FROM tasks WHERE status='completed'"
        ).fetchone()["c"]
        avg_latency = self.conn.execute(
            "SELECT AVG(duration_ms) as a FROM sessions "
            "WHERE duration_ms IS NOT NULL ORDER BY created_at DESC LIMIT 20"
        ).fetchone()["a"]
        last_active_raw = self.conn.execute(
            "SELECT MAX(created_at) as m FROM sessions"
        ).fetchone()["m"]
        memory_count = self.conn.execute(
            "SELECT COUNT(*) as c FROM memories"
        ).fetchone()["c"]

        last_active = None
        if last_active_raw:
            try:
                dt = datetime.strptime(last_active_raw, "%Y-%m-%d %H:%M:%S")
                dt_ist = dt.replace(tzinfo=timezone.utc).astimezone(_IST)
                last_active = dt_ist.strftime("%d %b %Y, %I:%M %p IST")
            except Exception:
                last_active = last_active_raw

        return {
            "sessions_today": sessions_today,
            "tasks_completed": tasks_completed,
            "avg_latency_ms": round(avg_latency) if avg_latency else 0,
            "last_active": last_active,
            "memory_count": memory_count,
        }


# ── Global singleton (shared across modules) ──────────────────────────────────

_GLOBAL_STORE: Optional[MemoryStore] = None


def get_global_store() -> MemoryStore:
    global _GLOBAL_STORE
    if _GLOBAL_STORE is None:
        _GLOBAL_STORE = MemoryStore()
    return _GLOBAL_STORE
