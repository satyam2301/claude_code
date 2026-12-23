"""Data models for the sample task manager."""

from dataclasses import asdict, dataclass


@dataclass
class Task:
    """Represents a single to-do item."""

    id: int
    title: str
    done: bool = False

    def to_dict(self) -> dict:
        """Serialize the task to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Deserialize a task from a dictionary."""
        return cls(
            id=int(data["id"]),
            title=str(data["title"]),
            done=bool(data.get("done", False)),
        )
