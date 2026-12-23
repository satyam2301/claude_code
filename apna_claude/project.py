"""Project workspace setup (CLAUDE.md and .apna_claude/ initialization)."""

from pathlib import Path
from typing import Any

CLAUDE_MD_FILENAME = "CLAUDE.md"
STATE_DIR_NAME = ".apna_claude"

_STACK_HINTS = {
    "pyproject.toml": "Python (pyproject.toml)",
    "requirements.txt": "Python (requirements.txt)",
    "package.json": "Node.js / JavaScript / TypeScript (package.json)",
    "Cargo.toml": "Rust (Cargo.toml)",
    "go.mod": "Go (go.mod)",
    "pom.xml": "Java / Maven (pom.xml)",
    "Gemfile": "Ruby (Gemfile)",
}


def _detect_stack(workspace: Path) -> list[str]:
    return [label for fname, label in _STACK_HINTS.items() if (workspace / fname).is_file()]


def _top_level_entries(workspace: Path, limit: int = 25) -> list[str]:
    entries: list[str] = []
    for item in sorted(workspace.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        if item.name.startswith(".") and item.name not in {".env.example"}:
            continue
        entries.append(f"{item.name}/" if item.is_dir() else item.name)
        if len(entries) >= limit:
            break
    return entries


def _build_starter_claude_md(workspace: Path) -> str:
    stacks = _detect_stack(workspace)
    stack_text = ", ".join(stacks) if stacks else "General"
    entries = _top_level_entries(workspace)
    tree_lines = "\n".join(f"- `{entry}`" for entry in entries) or "- *(empty directory)*"

    return (
        f"# {workspace.name}\n\n"
        "Project instructions for `apna_claude`.\n\n"
        f"## Detected Stack\n- {stack_text}\n\n"
        "## Top-Level Structure\n"
        f"{tree_lines}\n\n"
        "## Working Conventions\n"
        "- Inspect relevant files before making changes.\n"
        "- Run tests or linters after editing code.\n"
    )


def init_project(workspace: Path | None = None) -> dict[str, Any]:
    """Initialize .apna_claude/ and a starter CLAUDE.md in the target workspace."""
    root = (workspace or Path.cwd()).resolve()
    state_dir = root / STATE_DIR_NAME
    state_dir_created = not state_dir.exists()
    state_dir.mkdir(parents=True, exist_ok=True)

    claude_md = root / CLAUDE_MD_FILENAME
    claude_md_created = not claude_md.exists()
    if claude_md_created:
        claude_md.write_text(_build_starter_claude_md(root), encoding="utf-8")

    return {
        "workspace": str(root),
        "state_dir": str(state_dir),
        "state_dir_created": state_dir_created,
        "claude_md": str(claude_md),
        "claude_md_created": claude_md_created,
    }


def load_claude_md(workspace: Path | None = None) -> str:
    """Read CLAUDE.md from the active workspace if present."""
    root = (workspace or Path.cwd()).resolve()
    claude_md = root / CLAUDE_MD_FILENAME
    if not claude_md.is_file():
        return ""
    text = claude_md.read_text(encoding="utf-8", errors="replace").strip()
    if not text:
        return ""
    return f"\n\nProject Instructions (CLAUDE.md):\n{text}"
