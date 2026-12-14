import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import service, store


class TaskSearchTests(unittest.TestCase):
    def test_search_and_status_combinations(self):
        tasks = [
            {"id": 1, "title": "Launch Plan", "description": "Prepare briefing", "status": "open"},
            {"id": 2, "title": "Fix login", "description": "LAUNCH follow-up", "status": "done"},
            {"id": 3, "title": "Archive report", "description": "", "status": "open"},
        ]
        original = copy.deepcopy(tasks)
        cases = [
            ({}, [1, 2, 3]),
            ({"status": "open"}, [1, 3]),
            ({"status": "done"}, [2]),
            ({"q": "LAuNcH"}, [1, 2]),
            ({"q": "lan"}, [1]),
            ({"q": "aun"}, [1, 2]),
            ({"q": "BRIEFING"}, [1]),
            ({"q": "no-match"}, []),
            ({"status": "open", "q": "launch"}, [1]),
            ({"status": "done", "q": "launch"}, [2]),
            ({"status": "done", "q": "report"}, []),
        ]
        with patch.object(service, "load_tasks", return_value=tasks):
            for params, expected in cases:
                with self.subTest(params=params):
                    actual = service.list_tasks(**params)
                    self.assertEqual([task["id"] for task in actual], expected)
        self.assertEqual(tasks, original)

    def test_empty_store(self):
        with patch.object(service, "load_tasks", return_value=[]):
            self.assertEqual(service.list_tasks(q="launch", status="open"), [])

    def test_create_search_complete_and_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(store, "DATA_FILE", Path(directory) / "tasks.json"):
                created = service.create_task({
                    "title": "Readiness review",
                    "description": "Partner LAUNCH checklist",
                    "priority": "high",
                })
                other = service.create_task({
                    "title": "Unrelated task", "description": "", "priority": "low",
                })
                self.assertEqual(service.get_task(created["id"]), created)
                self.assertEqual(service.list_tasks(q="launch", status="open"), [created])
                completed = service.complete_task(created["id"])
                self.assertEqual(service.get_task(created["id"]), completed)
                self.assertIsNotNone(completed["completed_at"])
                self.assertEqual(service.list_tasks(q="launch", status="open"), [])
                self.assertEqual(service.list_tasks(q="launch", status="done"), [completed])
                self.assertEqual(service.get_task(other["id"]), other)


if __name__ == "__main__":
    unittest.main()
