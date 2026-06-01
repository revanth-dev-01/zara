"""
autoDream — background memory consolidation agent.

Three-gate trigger (all must pass):
  1. Session gate: ≥5 completed sessions since last dream
  2. Time gate:    ≥4 hours since last dream
  3. Content gate: at least one session has a non-empty transcript

On trigger, calls the LLM with recent session transcripts and extracts
durable facts into the four-type memory taxonomy (user/feedback/project/reference).
"""
import json
import logging
import re
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.memory import MemoryStore

log = logging.getLogger("zara.dream")

_MIN_SESSIONS = 5
_MIN_HOURS = 4


def should_dream(memory: "MemoryStore") -> bool:
    stats = memory.get_dream_stats()
    sessions_since = stats.get("sessions_since_dream", 0)
    hours_since = (time.time() - stats.get("last_dream_at", 0)) / 3600
    return sessions_since >= _MIN_SESSIONS and hours_since >= _MIN_HOURS


def run_dream(memory: "MemoryStore") -> None:
    """Extract memories from recent session transcripts and store them."""
    log.info("autoDream starting…")

    sessions = memory.get_sessions_since_dream()
    if not sessions:
        log.info("autoDream: no sessions with transcripts — skipping")
        memory.mark_dream_complete(0)
        return

    # Build consolidated transcript (cap at ~4000 chars to fit context)
    blocks = []
    for s in sessions:
        t = (s.get("transcript") or "").strip()
        if t:
            blocks.append(f"--- Session {s['id'][:8]} ---\n{t}")
    if not blocks:
        memory.mark_dream_complete(0)
        return

    combined = "\n\n".join(blocks)[:4000]

    extraction_prompt = f"""You are the memory consolidation agent for ZARA, a personal voice assistant.

Your task: analyze the conversation transcripts below and extract durable facts worth keeping in long-term memory.

MEMORY TYPES — only extract facts that clearly fit one of these:
- "user"      : permanent facts about the person — name, job, location, habits, recurring preferences, relationships
- "feedback"  : how they want ZARA to behave — response style, things they corrected, things they explicitly liked or disliked
- "project"   : active ongoing work — current projects, goals, deadlines, tasks they're tracking across sessions
- "reference" : important pointers — file paths, tools, services, URLs, or resources they rely on

WHAT NOT TO EXTRACT:
- Transient state: current directory, what they were doing today, one-off tasks
- Things already obvious from context (e.g., "user uses Windows" if it was just mentioned in passing)
- Anything the user asked to NOT be remembered
- Redundant facts that would duplicate existing memories

ANALYSIS PROCESS:
1. Read all transcripts chronologically
2. For each conversation, identify: what did the user share about themselves? What corrections did they make? What ongoing work did they mention? What tools or files did they reference repeatedly?
3. For each candidate fact, ask: "Would knowing this in a future session make ZARA meaningfully more helpful?" If yes, include it.

Transcripts:
{combined}

Return ONLY a JSON array. Each item must have "type", "key", and "value". Keys should be short snake_case identifiers.
Examples:
  {{"type": "user", "key": "preferred_name", "value": "Sai"}}
  {{"type": "feedback", "key": "response_length", "value": "Prefers short answers, gets annoyed by verbose replies"}}
  {{"type": "project", "key": "current_project", "value": "Building ZARA voice assistant in D:/Coding/zara"}}
  {{"type": "reference", "key": "main_codebase", "value": "D:/Coding/zara — Tauri+React frontend, Python FastAPI backend"}}

If nothing clearly meets the bar, return [].
"""

    try:
        from core.llm import _make_client
        client, model = _make_client()

        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": extraction_prompt}],
                max_tokens=800,
            )
            raw = response.choices[0].message.content.strip()
        finally:
            client.close()
        log.info("autoDream LLM response: %r", raw[:200])

        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            log.info("autoDream: no JSON array found in response")
            memory.mark_dream_complete(len(sessions))
            return

        items = json.loads(match.group())
        saved = 0
        for item in items:
            if all(k in item for k in ("type", "key", "value")):
                if item["type"] in ("user", "feedback", "project", "reference"):
                    memory.save_memory(item["type"], item["key"], str(item["value"]))
                    log.info("Dream saved: [%s] %s = %s", item["type"], item["key"], str(item["value"])[:60])
                    saved += 1

        log.info("autoDream complete — %d sessions processed, %d memories saved", len(sessions), saved)

    except Exception as e:
        log.error("autoDream failed: %s", e, exc_info=True)

    memory.mark_dream_complete(len(sessions))
