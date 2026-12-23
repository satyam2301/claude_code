"""Entry point for the sample task manager."""

from sample_project.service import add_task, complete_task, list_tasks


def main() -> None:
    """Demonstrate basic task operations."""
    task = add_task("Explore apna_claude tools")
    complete_task(task.id)
    for item in list_tasks():
        status = "done" if item.done else "open"
        print(f"[{status}] #{item.id}: {item.title}")


if __name__ == "__main__":
    main()
