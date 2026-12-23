"""JSON persistence helpers for tasks."""

import json
from pathlib import Path

from sample_project.models import Task

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "tasks.json"


def load_tasks(db_path: Path = DEFAULT_DB_PATH) -> list[Task]:
    """Load tasks from a JSON file, returning an empty list if missing."""
    if not db_path.exists():
        return []
    raw = json.loads(db_path.read_text(encoding="utf-8"))
    return [Task.from_dict(item) for item in raw]


def save_tasks(tasks: list[Task], db_path: Path = DEFAULT_DB_PATH) -> None:
    """Save tasks to a JSON file."""
    payload = [task.to_dict() for task in tasks]
    db_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
