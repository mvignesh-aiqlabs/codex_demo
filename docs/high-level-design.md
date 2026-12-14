# High-level design

## Purpose and scope

The task tracker provides a synchronous HTTP API to create, list, retrieve, and complete tasks in a local JSON file. This design records the current architecture and implemented lab behavior described in [functional requirements](functional-requirements.md).

```mermaid
flowchart LR
  Client[API client] --> API[FastAPI routes: main.py]
  API --> Models[Pydantic schemas and enums]
  API --> Service[Task operations: service.py]
  Service --> Store[JSON persistence: store.py]
  Store --> File[(data/tasks.json)]
```

## Components and responsibilities

| Component | Responsibility |
|---|---|
| API | Routes, query/path/body validation, response models, HTTP status codes and 404 mapping. |
| Schemas | Task response fields; create input constraints and defaults; status and priority enums. |
| Service | Filter, retrieve, construct and complete tasks; generate timestamps and orchestrate storage. |
| Store | Read and rewrite the JSON array and determine max existing ID plus one. |
| JSON file | Local persistent task records; missing file reads as empty. |

## Operation flows

1. **Health:** route returns a static status; it does not check storage availability.
2. **List:** validate optional status and q; load records; apply status and case-insensitive title/description substring filters together; serialize response.
3. **Retrieve:** parse integer ID, load records, find exact ID, return task or 404.
4. **Create:** validate input and defaults; load records; allocate max ID + 1; construct an open task with UTC creation time; append and save; return 201. Persistence requires an existing writable data directory.
5. **Complete:** parse ID, load records, locate task, set done and UTC completion timestamp, save updated list, return task; otherwise 404.

## Interface and data

| Endpoint | Input | Success | Errors |
|---|---|---|---|
| GET /health | None | 200 status object | — |
| GET /tasks | Optional status: open/done; optional q: at least one character | 200 task array | 422 invalid parameter |
| GET /tasks/{task_id} | Integer ID | 200 task | 404 absent; 422 non-integer |
| POST /tasks | JSON title, optional description and priority | 201 task | 422 invalid body |
| POST /tasks/{task_id}/complete | Integer ID | 200 task | 404 absent; 422 non-integer |

Task fields: integer `id`, string `title` and `description`, status `open` or `done`, priority `low`, `medium` or `high`, datetime `created_at`, and nullable datetime `completed_at`. Dates are generated with UTC offsets. JSON storage is rewritten as a whole; no database or external services are used.

## Constraints and risks

The implementation has no locking or atomic replacement, so concurrent writes can lose updates or allocate duplicate IDs; interruption during a write can corrupt the file. Malformed/unreadable JSON and write failures have no application-specific recovery. Health is a liveness response only. No authentication or authorization is implemented. These are observations, not additional promised requirements. Repeated completion semantics and search whitespace handling require a product decision. See [test cases](test-cases.md) for the acceptance scenarios and automated regression coverage.
