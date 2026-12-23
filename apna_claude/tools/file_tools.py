"""Atomic file and search tool functions for apna_claude."""

from pathlib import Path

IGNORED_DIRS = {".git", "__pycache__", ".venv", "node_modules", ".mypy_cache", ".pytest_cache"}
MAX_LIST_ENTRIES = 200
MAX_SEARCH_MATCHES = 50


def _resolve_path(path: str) -> Path:
    """Resolve a relative or absolute path."""
    return Path(path).expanduser().resolve()


def read_file(path: str, start_line: int | None = None, end_line: int | None = None) -> str:
    """Read a text file, optionally restricted to a 1-indexed inclusive line range."""
    file_path = _resolve_path(path)
    if not file_path.exists():
        return f"Error: File not found: {path}"
    if not file_path.is_file():
        return f"Error: Path is not a file: {path}"

    lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
    total = len(lines)
    start = max(1, start_line or 1)
    end = min(total, end_line or total)

    if start > end and total > 0:
        return f"Error: Invalid line range {start}-{end} for file with {total} lines."

    selected = [f"{idx}: {lines[idx - 1]}" for idx in range(start, end + 1)]
    header = f"File: {path} (lines {start}-{end} of {total})"
    return f"{header}\n" + "\n".join(selected)


def write_file(path: str, content: str) -> str:
    """Create or overwrite a text file with the given content."""
    file_path = _resolve_path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    line_count = len(content.splitlines())
    return f"Successfully wrote {line_count} lines to {path}."


def edit_file(path: str, target: str, replacement: str) -> str:
    """Replace a unique target text block in a file with replacement text."""
    file_path = _resolve_path(path)
    if not file_path.exists():
        return f"Error: File not found: {path}"
    if not file_path.is_file():
        return f"Error: Path is not a file: {path}"

    content = file_path.read_text(encoding="utf-8")
    occurrences = content.count(target)
    if occurrences == 0:
        return f"Error: Target text not found in {path}."
    if occurrences > 1:
        return (
            f"Error: Target text matched {occurrences} times in {path}. "
            "Provide more surrounding context so the match is unique."
        )

    updated = content.replace(target, replacement, 1)
    file_path.write_text(updated, encoding="utf-8")
    return f"Successfully edited {path}."


def list_files(directory: str = ".", pattern: str = "*") -> str:
    """List files in a directory matching a glob pattern."""
    dir_path = _resolve_path(directory)
    if not dir_path.exists():
        return f"Error: Directory not found: {directory}"
    if not dir_path.is_dir():
        return f"Error: Path is not a directory: {directory}"

    matches: list[str] = []
    for item in sorted(dir_path.rglob(pattern)):
        if any(part in IGNORED_DIRS for part in item.parts):
            continue
        rel = item.relative_to(dir_path)
        suffix = "/" if item.is_dir() else ""
        matches.append(f"{rel}{suffix}")
        if len(matches) >= MAX_LIST_ENTRIES:
            matches.append(f"... (truncated at {MAX_LIST_ENTRIES} entries)")
            break

    return "\n".join(matches) if matches else f"No entries matching '{pattern}' in {directory}."


def search_code(query: str, path: str = ".") -> str:
    """Search for a text query across files under the given path."""
    root = _resolve_path(path)
    if not root.exists():
        return f"Error: Path not found: {path}"

    candidates = [root] if root.is_file() else sorted(root.rglob("*"))
    results: list[str] = []

    for file_path in candidates:
        if not file_path.is_file() or any(part in IGNORED_DIRS for part in file_path.parts):
            continue
        try:
            text = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue

        rel = file_path.name if root.is_file() else file_path.relative_to(root)
        for line_no, line in enumerate(text.splitlines(), start=1):
            if query in line:
                results.append(f"{rel}:{line_no}: {line.strip()}")
                if len(results) >= MAX_SEARCH_MATCHES:
                    results.append(f"... (truncated at {MAX_SEARCH_MATCHES} matches)")
                    return "\n".join(results)

    return "\n".join(results) if results else f"No matches found for '{query}' in {path}."
