"""Tool registry — maps tool names to callables and risk levels."""
from tools.file_ops import create_file, read_file, write_file, list_directory, save_task_output
from tools.shell_exec import run_command
from tools.web_search import search_web
from tools.calendar import get_calendar_events
from tools.email_reader import get_priority_emails
from tools.notes import create_note, list_notes, read_note, delete_note
from tools.system_info import get_current_datetime, get_system_info
from tools.memory_tools import save_memory, recall_memories

# Maps tool name → callable(args_dict) → str
TOOL_HANDLERS: dict = {
    "create_file":          lambda a: create_file(**a),
    "read_file":            lambda a: read_file(**a),
    "write_file":           lambda a: write_file(**a),
    "list_directory":       lambda a: list_directory(**a),
    "run_command":          lambda a: run_command(**a),
    "search_web":           lambda a: search_web(**a),
    "get_calendar_events":  lambda a: get_calendar_events(**a),
    "get_priority_emails":  lambda a: get_priority_emails(**a),
    "save_task_output":     lambda a: save_task_output(**a),
    "create_note":          lambda a: create_note(**a),
    "list_notes":           lambda _: list_notes(),
    "read_note":            lambda a: read_note(**a),
    "delete_note":          lambda a: delete_note(**a),
    "get_current_datetime": lambda _: get_current_datetime(),
    "get_system_info":      lambda _: get_system_info(),
    "save_memory":          lambda a: save_memory(**a),
    "recall_memories":      lambda a: recall_memories(**a),
}

# Risk level per tool: LOW / MEDIUM / HIGH
TOOL_RISK: dict[str, str] = {
    "create_file":          "LOW",
    "read_file":            "LOW",
    "write_file":           "MEDIUM",
    "list_directory":       "LOW",
    "run_command":          "HIGH",
    "search_web":           "LOW",
    "get_calendar_events":  "LOW",
    "get_priority_emails":  "LOW",
    "save_task_output":     "LOW",
    "create_note":          "LOW",
    "list_notes":           "LOW",
    "read_note":            "LOW",
    "delete_note":          "MEDIUM",
    "get_current_datetime": "LOW",
    "get_system_info":      "LOW",
    "save_memory":          "LOW",
    "recall_memories":      "LOW",
}
