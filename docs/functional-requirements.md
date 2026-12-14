# Functional requirements and use cases

Source: repository snapshot (`app/main.py`, `app/schemas.py`, `app/service.py`, `app/store.py`, `data/tasks.json`) and README lab tasks. This document describes the implemented API behavior and the lab requirements after the status, completion persistence, and search fixes.

## Requirements

| ID | Requirement | Evidence / current state |
|---|---|---|
| FR-01 | `GET /health` returns HTTP 200 and `{"status":"ok"}`. | main.py; implemented |
| FR-02 | `GET /tasks` returns all persisted tasks as an array when filters are omitted; an empty store returns `[]`. | main.py, service.py, store.py; implemented |
| FR-03 | Optional `status=open` or `status=done` returns only matching tasks; other values are rejected with HTTP 422. | README, TaskStatus; implemented: compares each task status with the requested value |
| FR-04 | Optional nonempty `q` matches a substring of title or description case-insensitively. Omission preserves unfiltered behavior; an empty string is rejected with HTTP 422. | README and main.py; implemented: case-insensitive substring matching across both fields |
| FR-05 | When both filters are supplied, return the intersection of status and text matches. | README; implemented: both filters must match |
| FR-06 | `GET /tasks/{task_id}` returns the matching task and HTTP 200, or HTTP 404 with `Task not found` if absent; a non-integer path produces HTTP 422. | main.py; implemented |
| FR-07 | `POST /tasks` accepts a required title of 3–80 characters, optional description of at most 200 characters (default empty), and priority `low`, `medium`, or `high` (default `medium`); validation failures return 422. | schemas.py, main.py; implemented |
| FR-08 | A valid creation returns HTTP 201 with a task, a numeric ID one greater than the maximum existing ID (1 for an empty store), status `open`, a UTC creation timestamp, and null completion timestamp; it persists for subsequent reads. | service.py, store.py; implemented |
| FR-09 | `POST /tasks/{task_id}/complete` returns HTTP 200 with status `done` and a completion timestamp, and persists that state for future reads; missing IDs return HTTP 404, malformed IDs HTTP 422. | README, main.py, service.py; implemented: saves the updated task list before returning |
| FR-10 | Task responses contain `id`, `title`, `description`, `status`, `priority`, `created_at`, and nullable `completed_at`. | schemas.py; implemented |
| FR-11 | A missing data file is read as an empty task list; writes serialize the full list to `data/tasks.json`. | store.py; implemented, assuming parent directory exists and is writable |

## Use cases

| ID | Actor / precondition | Action | Expected outcome | Requirements |
|---|---|---|---|---|
| UC-01 | API client; service running | Check health | Service returns ok. | FR-01 |
| UC-02 | API client; task store readable | List, optionally specifying status, text, or both | Matching tasks are returned; invalid parameters are rejected. | FR-02–05, FR-10 |
| UC-03 | API client; task may exist | Retrieve a task by ID | Task returned or not-found response. | FR-06, FR-10 |
| UC-04 | API client; store writable | Submit a valid task | Open task created and retrievable; invalid input rejected. | FR-07–08, FR-10–11 |
| UC-05 | API client; store writable | Complete an existing task | Completed state and timestamp survive subsequent reads; missing ID returns 404. | FR-09–11 |

## Decisions and boundaries

The repository does not specify authentication, authorization, deletion, editing, pagination, sorting, duplicate-title rules, whitespace normalization, concurrency guarantees, or recovery from malformed JSON. Repeated completion currently generates and persists a new timestamp; whether a completed task should retain its original timestamp is unspecified. Search preserves whitespace and uses Python casefold() for case-insensitive comparison. Tests must not claim a policy for these unresolved decisions. The API does not expose priority filtering. Pydantic's behavior for extra fields and coercion depends on its configuration and installed version; no stricter policy is assumed.
