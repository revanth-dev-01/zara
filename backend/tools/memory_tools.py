"""Explicit memory management — let the LLM save and recall persistent facts."""
import logging

log = logging.getLogger("zara.tools.memory")

_VALID_TYPES = ("user", "feedback", "project", "reference")


def save_memory(type: str, key: str, value: str) -> str:
    """Save a fact to persistent memory across sessions."""
    if type not in _VALID_TYPES:
        return f"Invalid memory type '{type}'. Use one of: {', '.join(_VALID_TYPES)}"
    from core.memory import get_global_store
    get_global_store().save_memory(type, key, value)
    log.info("Memory saved [%s] %s", type, key)
    return f"Remembered: [{type}] {key} = {value}"


def recall_memories(type: str = "") -> str:
    """Recall stored memories, optionally filtered by type."""
    from core.memory import get_global_store
    memories = get_global_store().get_memories(type or None)
    if not memories:
        return "No memories found."
    return "\n".join(f"[{m['type']}] {m['key']}: {m['value']}" for m in memories)


def forget_memory(key: str) -> str:
    """Delete a specific memory by key."""
    from core.memory import get_global_store
    get_global_store().delete_memory(key)
    log.info("Memory deleted: %s", key)
    return f"Forgotten: {key}"
