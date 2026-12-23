"""Shell execution tool for apna_claude."""

import subprocess

MAX_OUTPUT_CHARS = 8000


def _truncate(text: str) -> str:
    """Truncate long command output to keep context bounded."""
    if len(text) <= MAX_OUTPUT_CHARS:
        return text
    return text[:MAX_OUTPUT_CHARS] + f"\n... (truncated, {len(text)} total chars)"


def run_command(command: str, timeout: int = 30) -> str:
    """Run a shell command in the current working directory and return its output."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return f"Error: Command timed out after {timeout}s: {command}"
    except OSError as exc:
        return f"Error running command: {exc}"

    parts = [f"Exit code: {result.returncode}"]
    if result.stdout.strip():
        parts.append(f"Stdout:\n{_truncate(result.stdout.rstrip())}")
    if result.stderr.strip():
        parts.append(f"Stderr:\n{_truncate(result.stderr.rstrip())}")
    return "\n".join(parts)
