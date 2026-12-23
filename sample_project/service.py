"""Business logic for managing tasks."""

from pathlib import Path

from sample_project.models import Task
from sample_project.storage import DEFAULT_DB_PATH, load_tasks, save_tasks


def add_task(title: str, db_path: Path = DEFAULT_DB_PATH) -> Task:
    """Add a new task and persist it."""
    tasks = load_tasks(db_path)
    next_id = max((t.id for t in tasks), default=0) + 1
    task = Task(id=next_id, title=title)
    tasks.append(task)
    save_tasks(tasks, db_path)
    return task


def list_tasks(db_path: Path = DEFAULT_DB_PATH) -> list[Task]:
    """Return all saved tasks."""
    return load_tasks(db_path)


def complete_task(task_id: int, db_path: Path = DEFAULT_DB_PATH) -> Task | None:
    """Mark a task as done by ID and return it, or None if not found."""
    tasks = load_tasks(db_path)
    for task in tasks:
        if task.id == task_id:
            task.done = True
            save_tasks(tasks, db_path)
            return task
    return None
