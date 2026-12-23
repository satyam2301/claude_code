"""Unit tests for sample_project.service."""

from pathlib import Path
import tempfile
import unittest

from sample_project.service import add_task, complete_task, list_tasks


class TestTaskService(unittest.TestCase):
    """Verify add, list, and complete task operations."""

    def test_add_and_complete_task(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "tasks.json"
            task = add_task("Write tests", db_path=db_path)
            self.assertEqual(task.id, 1)
            self.assertFalse(task.done)

            updated = complete_task(task.id, db_path=db_path)
            self.assertIsNotNone(updated)
            assert updated is not None
            self.assertTrue(updated.done)

            tasks = list_tasks(db_path=db_path)
            self.assertEqual(len(tasks), 1)
            self.assertTrue(tasks[0].done)

    def test_complete_missing_task_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "tasks.json"
            self.assertIsNone(complete_task(999, db_path=db_path))


if __name__ == "__main__":
    unittest.main()
