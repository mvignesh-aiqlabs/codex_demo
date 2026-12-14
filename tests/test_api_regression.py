"""API regression cases from docs/test-cases.md; run with unittest discover."""
import asyncio
import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from app.main import app
from app import store

FIELDS = {"id", "title", "description", "status", "priority", "created_at", "completed_at"}
SEED = [
    {"id": 1, "title": "Launch Plan", "description": "Prepare briefing", "status": "open", "priority": "high", "created_at": "2026-01-01T00:00:00+00:00", "completed_at": None},
    {"id": 2, "title": "Fix Login", "description": "LAUNCH follow-up", "status": "done", "priority": "medium", "created_at": "2026-01-01T00:00:00+00:00", "completed_at": "2026-01-02T00:00:00+00:00"},
    {"id": 3, "title": "Archive report", "description": "Annual summary", "status": "open", "priority": "low", "created_at": "2026-01-01T00:00:00+00:00", "completed_at": None},
]


def request(method, path, *, params=None, body=None, raw=None):
    """Exercise the FastAPI ASGI app without a network server or external client."""
    payload = raw if raw is not None else (json.dumps(body).encode() if body is not None else b"")
    messages = []
    sent = False

    async def receive():
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": payload, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        messages.append(message)

    scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
             "http_version": "1.1", "method": method, "scheme": "http", "path": path,
             "raw_path": path.encode(), "query_string": urlencode(params or {}).encode(),
             "root_path": "", "headers": [(b"content-type", b"application/json")],
             "client": ("test", 1234), "server": ("test", 80)}
    asyncio.run(app(scope, receive, send))
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    data = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, json.loads(data) if data else None


class APIRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "tasks.json"
        patcher = patch.object(store, "DATA_FILE", self.path)
        patcher.start()
        self.addCleanup(patcher.stop)
        store.save_tasks(copy.deepcopy(SEED))

    def assert_task(self, task, *, status=None):
        self.assertEqual(set(task), FIELDS)
        self.assertIsInstance(task["id"], int)
        self.assertEqual(datetime.fromisoformat(task["created_at"]).utcoffset(), timedelta(0))
        if status:
            self.assertEqual(task["status"], status)

    def assert_record_equal(self, actual, expected):
        actual, expected = dict(actual), dict(expected)
        for key in ("created_at", "completed_at"):
            for record in (actual, expected):
                if record.get(key) is not None:
                    record[key] = datetime.fromisoformat(record[key])
        self.assertEqual(actual, expected)

    def assert_created(self, status, task, expected_id, title):
        self.assertEqual(status, 201)
        self.assert_task(task, status="open")
        self.assertEqual((task["id"], task["title"], task["description"], task["priority"], task["completed_at"]),
                         (expected_id, title, "", "medium", None))
        self.assertEqual(request("GET", f"/tasks/{expected_id}"), (200, task))
        saved = next(record for record in store.load_tasks() if record["id"] == expected_id)
        self.assert_record_equal(saved, task)

    def test_health(self):
        self.assertEqual(request("GET", "/health"), (200, {"status": "ok"}))  # H-01
        self.assertEqual(request("POST", "/health")[0], 405)  # H-02

    def test_list_filters(self):
        # L-01, L-03/04, L-06–10, L-12–14
        cases = [({}, {1, 2, 3}), ({"status": "open"}, {1, 3}), ({"status": "done"}, {2}),
                 ({"q": "launch"}, {1, 2}), ({"q": "LAuNcH"}, {1, 2}), ({"q": "lan"}, {1}),
                 ({"q": "briefing"}, {1}), ({"q": "nomatch"}, set()),
                 ({"status": "open", "q": "launch"}, {1}),
                 ({"status": "done", "q": "launch"}, {2}),
                 ({"status": "done", "q": "report"}, set())]
        for params, ids in cases:
            with self.subTest(params=params):
                status, tasks = request("GET", "/tasks", params=params)
                self.assertEqual(status, 200)
                self.assertEqual({t["id"] for t in tasks}, ids)
                for task in tasks:
                    self.assert_task(task)
        # L-05, L-11, L-15
        for params in ({"status": "OPEN"}, {"status": "pending"}, {"status": ""},
                       {"q": ""}, {"status": "bad", "q": "launch"}, {"status": "open", "q": ""}):
            with self.subTest(invalid=params):
                self.assertEqual(request("GET", "/tasks", params=params)[0], 422)

    def test_empty_and_missing_store(self):
        store.save_tasks([])
        self.assertEqual(request("GET", "/tasks"), (200, []))
        self.path.unlink()
        self.assertEqual(request("GET", "/tasks"), (200, []))  # L-02
        status, task = request("POST", "/tasks", body={"title": "New"})
        self.assert_created(status, task, 1, "New")  # C-05
        self.assertEqual(len(store.load_tasks()), 1)

    def test_retrieve(self):
        status, task = request("GET", "/tasks/1")
        self.assertEqual(status, 200)
        self.assert_task(task, status="open")
        self.assert_record_equal(task, SEED[0])  # G-01
        for value in ("999", "0", "-1"):
            with self.subTest(value=value):
                self.assertEqual(request("GET", "/tasks/" + value), (404, {"detail": "Task not found"}))
        for value in ("abc", "1.5"):
            self.assertEqual(request("GET", "/tasks/" + value)[0], 422)  # G-02–04

    def test_create_valid_combinations(self):
        # C-01–04, C-17: independent fixtures and persistence assertions
        cases = [({"title": "New"}, "", "medium"),
                 ({"title": "x" * 80, "description": "d" * 200, "priority": "high"}, "d" * 200, "high"),
                 ({"title": "abc", "description": "", "priority": "low"}, "", "low"),
                 ({"title": "Example", "description": "details", "priority": "medium"}, "details", "medium")]
        for body, description, priority in cases:
            with self.subTest(body=body):
                store.save_tasks(copy.deepcopy(SEED))
                status, task = request("POST", "/tasks", body=body)
                self.assertEqual(status, 201)
                self.assert_task(task, status="open")
                self.assertEqual((task["id"], task["title"], task["description"], task["priority"], task["completed_at"]),
                                 (4, body["title"], description, priority, None))
                self.assertEqual(request("GET", "/tasks/4"), (200, task))
                saved = store.load_tasks()
                self.assertEqual(saved[:3], SEED)
                self.assertEqual(len(saved), 4)
                self.assert_record_equal(saved[3], task)

    def test_create_invalid_combinations(self):
        # C-07–14, C-16
        invalid = [{}, {"description": "x"}, {"title": ""}, {"title": "ab"}, {"title": "x" * 81},
                   {"title": "Valid", "description": "x" * 201},
                   *[{"title": "Valid", "priority": v} for v in ("urgent", "HIGH", None)],
                   {"title": None}, {"title": "Valid", "description": None}, [],
                   {"title": "ab", "priority": "urgent"}]
        for body in invalid:
            with self.subTest(body=body):
                self.assertEqual(request("POST", "/tasks", body=body)[0], 422)
                self.assertEqual(store.load_tasks(), SEED)
        self.assertEqual(request("POST", "/tasks", raw=b'{"title":')[0], 422)
        self.assertEqual(store.load_tasks(), SEED)
        status, task = request("POST", "/tasks", body={"title": "Valid"})
        self.assert_created(status, task, 4, "Valid")  # C-16

    def test_id_allocation_and_sequential_creates(self):
        # C-06, C-15
        seed = copy.deepcopy(SEED[:2]); seed[1]["id"] = 8
        store.save_tasks(seed)
        status, task = request("POST", "/tasks", body={"title": "First"})
        self.assert_created(status, task, 9, "First")  # C-06
        store.save_tasks(copy.deepcopy(SEED))
        created = []
        for expected in (4, 5):
            status, task = request("POST", "/tasks", body={"title": "Another"})
            self.assert_created(status, task, expected, "Another")
            created.append(task)
        for task in created:  # C-15: both remain retrievable after the second write
            self.assertEqual(request("GET", f"/tasks/{task['id']}"), (200, task))

    def test_complete_and_errors(self):
        # D-01–05, D-07
        status, task = request("POST", "/tasks/1/complete")
        self.assertEqual(status, 200)
        self.assert_task(task, status="done")
        self.assertEqual(datetime.fromisoformat(task["completed_at"]).utcoffset(), timedelta(0))
        self.assert_record_equal({**task, "status": "open", "completed_at": None}, SEED[0])
        self.assertEqual(request("GET", "/tasks/1"), (200, task))
        saved = store.load_tasks()
        self.assert_record_equal(saved[0], task)
        self.assertEqual(saved[1:], SEED[1:])
        for expected in SEED[1:]:  # D-07: verify unchanged through the API
            status, actual = request("GET", f"/tasks/{expected['id']}")
            self.assertEqual(status, 200)
            self.assert_record_equal(actual, expected)
        status, done = request("POST", "/tasks/2/complete")
        self.assertEqual(status, 200)
        self.assertEqual(done["status"], "done")
        self.assertIsNotNone(done["completed_at"])
        self.assertEqual(request("GET", "/tasks/2"), (200, done))
        before = store.load_tasks()
        for value in ("999", "0", "-1"):
            self.assertEqual(request("POST", f"/tasks/{value}/complete"), (404, {"detail": "Task not found"}))
        for value in ("abc", "1.5"):
            self.assertEqual(request("POST", f"/tasks/{value}/complete")[0], 422)
        self.assertEqual(store.load_tasks(), before)

    def test_create_complete_combined_filter(self):
        # D-06
        status, created = request("POST", "/tasks", body={"title": "Launch readiness", "priority": "high"})
        self.assertEqual(status, 201)
        status, completed = request("POST", f"/tasks/{created['id']}/complete")
        self.assertEqual(status, 200)
        status, tasks = request("GET", "/tasks", params={"status": "done", "q": "launch"})
        self.assertEqual(status, 200)
        self.assertEqual({t["id"] for t in tasks}, {2, 4})
        self.assertEqual(next(t for t in tasks if t["id"] == 4), completed)
        self.assertIsNotNone(completed["completed_at"])


if __name__ == "__main__":
    unittest.main()
