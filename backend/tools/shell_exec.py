"""Shell command execution tool for Claude."""
import subprocess
from pathlib import Path
from typing import Optional

MAX_OUTPUT_BYTES = 10 * 1024  # 10KB


def run_command(command: str, cwd: Optional[str] = None) -> str:
    work_dir = Path(cwd).expanduser() if cwd else None

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            timeout=30,
            cwd=work_dir,
        )
    except subprocess.TimeoutExpired:
        return "Error: command timed out after 30 seconds"

    stdout = result.stdout[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")
    stderr = result.stderr[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")

    parts = [f"Exit code: {result.returncode}"]
    if stdout:
        parts.append(f"stdout:\n{stdout}")
    if stderr:
        parts.append(f"stderr:\n{stderr}")

    return "\n".join(parts)
