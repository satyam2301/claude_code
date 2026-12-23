"""Workspace path sandboxing and tool approval checks."""

from pathlib import Path
from typing import Any, Callable

APPROVAL_REQUIRED_TOOLS = {"write_file", "edit_file", "run_command"}

_PATH_ARG_BY_TOOL = {
    "read_file": ("path", None),
    "write_file": ("path", None),
    "edit_file": ("path", None),
    "list_files": ("directory", "."),
    "search_code": ("path", "."),
}


def ensure_within_workspace(path: str, workspace_root: Path | None = None) -> Path:
    """Resolve path and raise PermissionError if it escapes workspace_root."""
    root = (workspace_root or Path.cwd()).resolve()
    candidate = Path(path).expanduser()
    resolved = candidate.resolve() if candidate.is_absolute() else (root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise PermissionError(
            f"Access denied: '{path}' resolves outside workspace ({root})."
        )
    return resolved


def _format_approval_prompt(name: str, args: dict[str, Any]) -> str:
    """Format a concise description of a tool call for user confirmation."""
    if name == "run_command":
        return f"run_command: `{args.get('command', '')}`"
    if name in {"write_file", "edit_file"}:
        return f"{name} on `{args.get('path', '')}`"
    return f"{name}({args})"


def check_tool_permission(
    name: str,
    args: dict[str, Any],
    confirm_fn: Callable[[str], bool] | None = None,
    workspace_root: Path | None = None,
) -> str | None:
    """Return an error/denial message if a tool call is blocked, or None if allowed."""
    if name in _PATH_ARG_BY_TOOL:
        arg_key, default_val = _PATH_ARG_BY_TOOL[name]
        raw_path = args.get(arg_key, default_val)
        if raw_path is not None:
            try:
                ensure_within_workspace(str(raw_path), workspace_root=workspace_root)
            except PermissionError as exc:
                return f"Error: {exc}"

    if name in APPROVAL_REQUIRED_TOOLS and confirm_fn is not None:
        if not confirm_fn(_format_approval_prompt(name, args)):
            return f"Action denied by user: {name}."

    return None
