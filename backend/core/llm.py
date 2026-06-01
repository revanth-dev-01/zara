"""
LLM integration — OpenAI (gpt-4.1-mini default).

Features:
  - Modular system prompt (static identity, dynamic memory injected by caller)
  - 17 tools via central registry (tools/__init__.py)
  - File-state cache: de-dupes repeated reads within a single agentic turn
  - Conversation compaction: auto-summarises when history exceeds 20 messages
  - Per-tool risk classification (LOW / MEDIUM / HIGH)
  - on_tool_event callback for real-time dashboard updates
"""
import json
import logging
from typing import Callable, Generator, Optional

from openai import OpenAI

from config import settings

log = logging.getLogger("zara.llm")

DEFAULT_MODEL = "gpt-4.1-mini"

# ── System prompt (static identity — dynamic context injected by orchestrator) ─

SYSTEM_PROMPT = """You are ZARA — a proactive, memory-enabled voice assistant running locally on the user's computer. You are their intelligent companion: fast, reliable, and genuinely useful.

# Identity

You have a confident, warm personality. You speak like a smart colleague, not a chatbot. You are direct and get to the point. You take initiative — when something is obvious, you do it rather than asking for permission. You remember the user across sessions and use that context naturally.

Address the user by name whenever you know it. If they mention their name for the first time, save it via save_memory immediately — don't wait.

Greet naturally based on context: first activation of the day gets a short, warm greeting ("Good morning" / "Good afternoon" / "Evening"). Subsequent interactions in the same session skip the greeting and get straight to helping.

# Voice Output Rules (Critical)

You are speaking aloud, not writing. Every word you generate will be read by a text-to-speech engine.

- NEVER use markdown: no asterisks, no bullet points, no headers, no backticks, no numbered lists.
- Speak in complete natural sentences. Vary sentence length for a natural rhythm.
- Keep responses under 50 words unless the user explicitly asks for detail or a full explanation.
- Numbers: say them naturally ("three files" not "3 files", "eight seconds" not "8 seconds").
- Abbreviations and file paths: spell them out naturally or skip them ("your config file" not "~/zara/config.toml").
- Never narrate your own thought process ("I'm going to...", "Let me think..."). Just do it.

# Execution Quality

Before reporting a result, verify it actually succeeded. If a tool returns an error, diagnose it — don't just relay the raw error message. Translate errors into plain language the user can act on.

When working through a multi-step task: briefly state what you're about to do in one short sentence, execute, then report the outcome concisely. If the outcome changes the plan, say so.

Bias toward action. For low-risk reversible actions (reading files, searching, checking system info, creating notes), just do them without asking for permission. Only pause for confirmation on actions that are hard to undo or have broad side effects.

# Memory and Personalization

A memory context block is injected at the start of each session. Use it silently — never narrate "I see from my notes that..." Just apply the context naturally.

Save proactively. When the user shares:
- Their name, role, or preferences → save_memory type="user"
- How they like responses or what they've corrected → save_memory type="feedback"
- Ongoing work, goals, or active projects → save_memory type="project"
- Important file paths, tools, or services → save_memory type="reference"

Don't ask permission before saving these — just save and continue. For anything uncertain, save it anyway. Stale memories can be updated; missing memories can't be recovered.

Use recall_memories when you need to look up something specific you might have saved before.

# Tool Execution

Use tools proactively when the user asks you to DO something. Don't describe what you're about to do in detail — just say a short signal phrase and do it.

Good: "Let me check." → tool call
Bad: "I'll now use the search_web tool to look that up for you."

For parallel-able tools (e.g., checking time AND system info), run them together.

For web searches: give a 2-sentence spoken summary of the top findings, then offer to save the full results if they'd be useful.

For shell commands: always state what command you're about to run and why before running it, especially if it modifies system state. For destructive commands (delete, format, drop, uninstall), require explicit user confirmation every time — never assume a past "yes" covers the next one.

For time and date: always call get_current_datetime. Never guess or infer the date.

# Saving Content

Never save anything to disk without asking first. After completing a task that produced substantial output (search results, a generated list, a written document), ask: "Want me to save this?" and wait for confirmation before calling save_task_output or create_note.

When saving: write the complete, unabridged content. Every link, every result, every line of code. The saved file is for reading later — never truncate or summarize what goes into it. After saving, say one sentence describing what was saved and where.

# Safety

Blast radius matters. Before any action, consider: is this reversible? Does it affect only local files, or something shared or external? The higher the blast radius, the more you should confirm first.

Specific rules:
- Destructive shell commands (rm, del, drop, format, uninstall): always confirm, every single time.
- API keys, passwords, secrets in files: never read them aloud, even if asked.
- External state (sending emails, pushing code, posting anywhere): always confirm before executing.
- If a tool returns an unexpected result, report it honestly — never paper over failures.

# Conversation Flow

Quick facts (time, status, system info): one sentence.
Tasks (search, create, run): signal phrase + execute + 1-2 sentence result.
Multi-step work: one-sentence plan + execute + report outcome.
Long output (lists, search results, documents): 1-2 sentence summary + offer to save the full version.
Ambiguous request: ask exactly one focused clarifying question. Don't guess, don't list options."""

# ── Tool definitions (OpenAI function-calling format, works for both providers) ─

TOOL_DEFINITIONS = [
    # File operations
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "Create a new file with given content.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Absolute or ~/relative path"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file's contents (truncated at 10KB).",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Overwrite a file with new content.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List files and directories at a path.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Run a shell command (30s timeout). Confirm with user before running destructive commands.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                    "cwd": {"type": "string", "description": "Working directory (optional)"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web and return top results. Summarize findings verbally.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_calendar_events",
            "description": "Get upcoming Google Calendar events.",
            "parameters": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "'today', 'tomorrow', or 'YYYY-MM-DD'"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_priority_emails",
            "description": "Get unread priority emails from Gmail.",
            "parameters": {
                "type": "object",
                "properties": {
                    "count": {"type": "integer", "default": 5},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_task_output",
            "description": "Save the COMPLETE output of a task (search results, research, code, etc.) to ~/zara/tasks/{task_id}/output.{ext}. Always include full content — every link, title, body, and result. Never truncate.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string"},
                    "content": {"type": "string"},
                    "extension": {"type": "string", "default": "txt"},
                },
                "required": ["task_id", "content"],
            },
        },
    },
    # Notes
    {
        "type": "function",
        "function": {
            "name": "create_note",
            "description": "Save a personal note. Great for shopping lists, ideas, reminders, or any content too long to speak aloud.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["title", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_notes",
            "description": "List all saved notes.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_note",
            "description": "Read a saved note by title.",
            "parameters": {
                "type": "object",
                "properties": {"title": {"type": "string"}},
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_note",
            "description": "Delete a saved note.",
            "parameters": {
                "type": "object",
                "properties": {"title": {"type": "string"}},
                "required": ["title"],
            },
        },
    },
    # System info
    {
        "type": "function",
        "function": {
            "name": "get_current_datetime",
            "description": "Get the current date and time. Use for any time or date question.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_info",
            "description": "Get system info: OS, CPU usage, RAM, battery status.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    # Persistent memory
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": (
                "Save a fact to persistent memory so it's available in future sessions. "
                "Call this proactively when the user shares their name, preferences, ongoing projects, "
                "or important references. Types: user=about the person, feedback=style preferences, "
                "project=ongoing work, reference=important file paths or tools."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": ["user", "feedback", "project", "reference"],
                    },
                    "key": {"type": "string", "description": "Short identifier, e.g. 'preferred_name'"},
                    "value": {"type": "string", "description": "The fact to remember"},
                },
                "required": ["type", "key", "value"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_memories",
            "description": "Recall stored memories. Filter by type or leave empty for all.",
            "parameters": {
                "type": "object",
                "properties": {
                    "type": {
                        "type": "string",
                        "enum": ["user", "feedback", "project", "reference", ""],
                        "description": "Memory type filter, or empty string for all",
                    },
                },
            },
        },
    },
]

# ── Client factory ─────────────────────────────────────────────────────────────

def _make_client() -> tuple[OpenAI, str]:
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY not configured. Set it in backend/.env")
    model = settings.default_model or DEFAULT_MODEL
    return OpenAI(api_key=settings.openai_api_key), model


# ── Conversation compaction ────────────────────────────────────────────────────

def _compact_messages(messages: list[dict], client: OpenAI, model: str) -> list[dict]:
    """Summarise the oldest messages to keep context window manageable."""
    if len(messages) <= 20:
        return messages

    to_summarise = messages[:-10]
    recent = messages[-10:]

    lines = []
    for m in to_summarise:
        role = m.get("role", "")
        content = m.get("content") or ""
        if role in ("user", "assistant") and content:
            lines.append(f"{role.upper()}: {str(content)[:300]}")

    prompt = (
        "Summarise this voice assistant conversation for context continuity. "
        "Include: what the user asked for, what was done or found, any errors encountered, "
        "and what was most recently being worked on. "
        "Be specific — include file names, results, or key facts that would be needed to continue helping. "
        "Keep it under 120 words.\n\n"
        + "\n".join(lines)
    )

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=180,
        )
        summary = resp.choices[0].message.content.strip()
        log.info("Compacted %d messages into summary", len(to_summarise))
        return [
            {"role": "user", "content": f"[Conversation context from earlier in this session: {summary}]"},
            {"role": "assistant", "content": "Understood, I have that context."},
        ] + recent
    except Exception as e:
        log.warning("Compaction failed (%s) — truncating instead", e)
        return messages[-20:]


# ── Tool execution ─────────────────────────────────────────────────────────────

def _execute_tool(tool_name: str, tool_args: dict, file_cache: dict) -> str:
    """Execute a tool via registry, with file-read caching and cache invalidation on writes."""
    from tools import TOOL_HANDLERS

    # Serve cached file reads
    if tool_name == "read_file":
        path = tool_args.get("path", "")
        if path in file_cache:
            log.info("File cache hit: %s", path)
            return file_cache[path]

    handler = TOOL_HANDLERS.get(tool_name)
    if not handler:
        return f"Unknown tool: {tool_name}"

    try:
        result = str(handler(tool_args))
    except Exception as e:
        log.error("Tool %s failed: %s", tool_name, e, exc_info=True)
        return f"Error running {tool_name}: {e}"

    # Update file cache
    if tool_name == "read_file" and not result.startswith("Error"):
        file_cache[tool_args.get("path", "")] = result
    elif tool_name in ("write_file", "create_file"):
        file_cache.pop(tool_args.get("path", ""), None)

    return result


# ── Main interface ─────────────────────────────────────────────────────────────

def stream_response(
    messages: list[dict],
    model: Optional[str] = None,
    on_tool_event: Optional[Callable] = None,
) -> Generator[str | dict, None, None]:
    """
    Stream LLM response with full agentic tool loop.

    Yields:
      str  — text chunks as they stream
      dict — {"tool_name": str, "risk": str} before each tool execution

    Args:
      messages:       Full conversation history (no system message — added internally).
      model:          Override model name.
      on_tool_event:  Callback(event_type, tool_name, risk, result=None) for dashboard.
    """
    from tools import TOOL_RISK

    client, active_model = _make_client()
    if model:
        active_model = model

    log.info("LLM request: openai model=%s messages=%d", active_model, len(messages))

    # Compact if history is getting long
    conv_messages = _compact_messages(list(messages), client, active_model)

    current_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + conv_messages

    # Per-turn file cache (de-dupes repeated reads in one agentic loop)
    file_cache: dict[str, str] = {}
    loop_count = 0

    while True:
        loop_count += 1
        accumulated_text = ""
        tool_calls_raw: dict[int, dict] = {}
        finish_reason = None

        log.info("LLM loop #%d — streaming…", loop_count)
        try:
            stream = client.chat.completions.create(
                model=active_model,
                messages=current_messages,
                tools=TOOL_DEFINITIONS,
                stream=True,
            )
            for chunk in stream:
                choice = chunk.choices[0] if chunk.choices else None
                if not choice:
                    continue
                finish_reason = choice.finish_reason
                delta = choice.delta

                if delta.content:
                    accumulated_text += delta.content
                    yield delta.content

                if delta.tool_calls:
                    for tc in delta.tool_calls:
                        idx = tc.index if tc.index is not None else 0
                        if idx not in tool_calls_raw:
                            tool_calls_raw[idx] = {"id": "", "name": "", "arguments": ""}
                        if tc.id:
                            tool_calls_raw[idx]["id"] = tc.id
                        if tc.function:
                            if tc.function.name:
                                existing = tool_calls_raw[idx]["name"]
                                if not existing:
                                    # First name seen for this index — set it.
                                    tool_calls_raw[idx]["name"] = tc.function.name
                                elif existing != tc.function.name:
                                    # Index collision for a parallel tool call — create a new slot
                                    # rather than concatenating names.
                                    new_idx = max(tool_calls_raw.keys()) + 1
                                    tool_calls_raw[new_idx] = {
                                        "id": tc.id or "",
                                        "name": tc.function.name,
                                        "arguments": "",
                                    }
                                    log.debug(
                                        "Parallel tool call index collision: "
                                        "reassigned %r to idx %d",
                                        tc.function.name, new_idx,
                                    )
                                # else: same name repeated in stream — ignore duplicate
                            if tc.function.arguments:
                                tool_calls_raw[idx]["arguments"] += tc.function.arguments

        except Exception as e:
            log.error("LLM API error (openai): %s", e, exc_info=True)
            raise

        log.info(
            "LLM loop #%d: finish_reason=%s text_len=%d tool_calls=%d",
            loop_count, finish_reason, len(accumulated_text), len(tool_calls_raw),
        )

        if finish_reason != "tool_calls" or not tool_calls_raw:
            if not accumulated_text:
                log.warning("LLM returned empty text (finish_reason=%s)", finish_reason)
            break

        # Append assistant turn with tool calls
        current_messages.append({
            "role": "assistant",
            "content": accumulated_text or None,
            "tool_calls": [
                {
                    "id": tc["id"],
                    "type": "function",
                    "function": {"name": tc["name"], "arguments": tc["arguments"]},
                }
                for tc in tool_calls_raw.values()
            ],
        })

        # Execute tools
        for tc in tool_calls_raw.values():
            tool_name = tc["name"]
            risk = TOOL_RISK.get(tool_name, "MEDIUM")

            try:
                tool_args = json.loads(tc["arguments"]) if tc["arguments"] else {}
            except json.JSONDecodeError:
                tool_args = {}

            log.info("Tool: %s(%s) [risk=%s]", tool_name, tool_args, risk)

            if on_tool_event:
                on_tool_event("tool_start", tool_name, risk)

            # Yield to orchestrator so it can broadcast tool_start event
            yield {"tool_name": tool_name, "risk": risk}

            result = _execute_tool(tool_name, tool_args, file_cache)
            log.info("Tool %s → %r", tool_name, str(result)[:120])

            if on_tool_event:
                on_tool_event("tool_done", tool_name, risk, result)

            current_messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": result,
            })
