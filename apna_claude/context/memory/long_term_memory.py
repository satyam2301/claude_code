"""Long-term persistent project memory stored in .apna_claude/memory.json."""

import json
from pathlib import Path

DEFAULT_MEMORY_PATH = Path(".apna_claude") / "memory.json"


class LongTermMemory:
    """Persists project-specific facts and preferences across sessions."""

    def __init__(self, memory_path: Path | str | None = None) -> None:
        self.path = Path(memory_path) if memory_path else (Path.cwd() / DEFAULT_MEMORY_PATH)

    def list_all(self) -> list[str]:
        """Return all stored memory facts."""
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        return [str(item) for item in data.get("facts", [])]

    def add(self, fact: str) -> str:
        """Save a new fact if not already stored."""
        cleaned = fact.strip()
        if not cleaned:
            return "Error: Cannot store an empty memory fact."

        facts = self.list_all()
        if cleaned in facts:
            return f"Already remembered: {cleaned}"

        facts.append(cleaned)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"facts": facts}, indent=2), encoding="utf-8")
        return f"Remembered: {cleaned}"

    def clear(self) -> str:
        """Clear all stored facts."""
        if self.path.exists():
            self.path.unlink()
        return "Cleared all long-term memory facts."

    def format_for_prompt(self) -> str:
        """Format stored facts as a system-prompt section."""
        facts = self.list_all()
        if not facts:
            return ""
        bullets = "\n".join(f"- {fact}" for fact in facts)
        return f"\n\nProject Memory (persisted across sessions):\n{bullets}"
