# Requirements-to-test traceability

Forward and reverse mappings use the references in [test cases](test-cases.md). The cases are designed acceptance scenarios; a mapping does not imply the case was executed. See [functional requirements](functional-requirements.md) for source evidence.

FR-01 defines no failure-state behavior; H-02 is an adjacent method check. FR-02 and FR-11 include an empty or missing-store boundary, not an error. FR-10 defines successful response fields, not a negative response contract. FR-05 has a valid no-intersection boundary in L-14.

## Forward traceability: requirements to test cases

Each successful create case also checks the seven response fields, timestamps, status, and persistence as specified in the test setup.

### FR-01

`GET /health` returns HTTP 200 and `{"status":"ok"}`.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| H-01 | Positive | GET /health | 200, exactly `{"status":"ok"}`. |
| H-02 | Adjacent method check | POST /health | 405 Method Not Allowed; the request does not return the health success response. |

### FR-02

`GET /tasks` returns all persisted tasks as an array when filters are omitted; an empty store returns `[]`.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| L-01 | Positive | GET /tasks, seed A/B/C | 200, IDs 1,2,3; each has all Task fields. |
| L-02 | Empty / missing boundary | GET /tasks with empty list, then missing file | 200 `[]` in each setup. |

### FR-03

Optional `status=open` or `status=done` returns only matching tasks; other values are rejected with HTTP 422.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| L-03 | Positive | status=open | 200 IDs 1,3. |
| L-04 | Positive | status=done | 200 ID 2. |
| L-05 | Negative / boundary | status=OPEN, pending, or empty (separate requests) | Each 422. |
| L-15 | Negative / boundary | status=bad and q=launch; status=open and q= (separate requests) | Each 422. |
| D-06 | Positive | Create `Launch readiness` high, complete it, then list status=done&q=launch | List returns exactly IDs 2 and 4; ID 4 is done with a non-null completion timestamp. |

### FR-04

Optional nonempty `q` matches a substring of title or description case-insensitively. Omission preserves unfiltered behavior; an empty string is rejected with HTTP 422.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| L-01 | Positive | GET /tasks, seed A/B/C | 200, IDs 1,2,3; each has all Task fields. |
| L-06 | Positive | q=launch | 200 IDs 1,2 (title and description). |
| L-07 | Positive | q=LAuNcH | 200 IDs 1,2; case insensitive. |
| L-08 | Positive | q=lan | 200 ID 1; substring matching in Plan. |
| L-09 | Positive | q=briefing | 200 ID 1; description match. |
| L-10 | Negative / boundary | q=nomatch | 200 `[]`. |
| L-11 | Negative / boundary | q= (empty) | 422. |
| L-15 | Negative / boundary | status=bad and q=launch; status=open and q= (separate requests) | Each 422. |

### FR-05

When both filters are supplied, return the intersection of status and text matches.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| L-12 | Positive | status=open and q=launch | 200 ID 1. |
| L-13 | Positive | status=done and q=launch | 200 ID 2. |
| L-14 | Negative / boundary | status=done and q=report | 200 `[]`. |
| D-06 | Positive | Create `Launch readiness` high, complete it, then list status=done&q=launch | List returns exactly IDs 2 and 4; ID 4 is done with a non-null completion timestamp. |

### FR-06

`GET /tasks/{task_id}` returns the matching task and HTTP 200, or HTTP 404 with `Task not found` if absent; a non-integer path produces HTTP 422.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| G-01 | Positive | GET /tasks/1 | 200 A with all response fields. |
| G-02 | Negative / boundary | GET /tasks/999, /tasks/0, /tasks/-1 (separate requests; IDs absent) | Each 404, detail `Task not found`. |
| G-03 | Negative / boundary | GET /tasks/abc or /tasks/1.5 | Each 422. |
| G-04 | Negative / boundary | GET /tasks/999 for an absent ID | 404 error object with detail `Task not found`; no task-shaped success response. |

### FR-07

`POST /tasks` accepts a required title of 3–80 characters, optional description of at most 200 characters (default empty), and priority `low`, `medium`, or `high` (default `medium`); validation failures return 422.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| C-01 | Positive | `{"title":"New"}` | ID 4; empty description, medium priority. |
| C-02 | Positive | 80-character title, 200-character description, priority high | Accepted at both upper boundaries. |
| C-03 | Positive | title length 3, description empty, priority low | Accepted at lower boundaries. |
| C-04 | Positive | valid title, description provided, priority medium | Accepted with supplied values. |
| C-07 | Negative / boundary | `{}` or missing title with other valid fields | 422; no record added. |
| C-08 | Negative / boundary | title `""` or `"ab"`, valid other fields | Each 422; no record added. |
| C-09 | Negative / boundary | title length 81, valid other fields | 422; no record added. |
| C-10 | Negative / boundary | valid title, description length 201 | 422; no record added. |
| C-11 | Negative / boundary | valid title, priority `urgent`, `HIGH`, or null | Each 422; no record added. |
| C-12 | Negative / boundary | title null; or description null; or JSON array instead of object | Each 422; no record added. |
| C-13 | Negative / boundary | title length 2 and priority invalid together | 422; no record added. |
| C-14 | Negative / boundary | malformed JSON body | 422; no record added. |
| C-16 | Negative / boundary | Submit an invalid title, then create a valid task on the seed | Invalid request returns 422 and creates no record; valid request receives ID 4 and persists. |

### FR-08

A valid creation returns HTTP 201 with a task, a numeric ID one greater than the maximum existing ID (1 for an empty store), status `open`, a UTC creation timestamp, and null completion timestamp; it persists for subsequent reads.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| C-01 | Positive | `{"title":"New"}` | ID 4; empty description, medium priority. |
| C-02 | Positive | 80-character title, 200-character description, priority high | Accepted at both upper boundaries. |
| C-03 | Positive | title length 3, description empty, priority low | Accepted at lower boundaries. |
| C-04 | Positive | valid title, description provided, priority medium | Accepted with supplied values. |
| C-05 | Positive | valid body, empty store | ID 1; persisted. |
| C-06 | Positive | valid body, existing IDs 1 and 8 | ID 9; persisted. |
| C-15 | Positive | create two valid tasks sequentially on seed | IDs 4 then 5; both remain retrievable. |
| C-16 | Negative / boundary | Submit an invalid title, then create a valid task on the seed | Invalid request returns 422 and creates no record; valid request receives ID 4 and persists. |
| C-17 | Positive | Create a valid task with seeded A/B/C, then reload the JSON file | The saved array contains unchanged A/B/C and the new task exactly once. |
| D-06 | Positive | Create `Launch readiness` high, complete it, then list status=done&q=launch | List returns exactly IDs 2 and 4; ID 4 is done with a non-null completion timestamp. |

### FR-09

`POST /tasks/{task_id}/complete` returns HTTP 200 with status `done` and a completion timestamp, and persists that state for future reads; missing IDs return HTTP 404, malformed IDs HTTP 422.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| D-01 | Positive | POST /tasks/1/complete, then GET /tasks/1 and reload store | Response is 200 with all seven Task fields; both reads show done and non-null UTC completion time, matching returned task; other fields unchanged. |
| D-02 | Positive | POST /tasks/2/complete on already-done B | 200 and done with a non-null completion timestamp; persistence expected. Timestamp retention vs refresh is unspecified. |
| D-03 | Negative / boundary | POST /tasks/999/complete | 404 `Task not found`; store unchanged. |
| D-04 | Negative / boundary | POST /tasks/0/complete and /tasks/-1/complete when absent | Each 404; store unchanged. |
| D-05 | Negative / boundary | POST /tasks/abc/complete and /tasks/1.5/complete | Each 422; store unchanged. |
| D-06 | Positive | Create `Launch readiness` high, complete it, then list status=done&q=launch | List returns exactly IDs 2 and 4; ID 4 is done with a non-null completion timestamp. |
| D-07 | Positive | Complete A, then GET B and C | B and C remain unchanged, and A's change persists. |

### FR-10

Task responses contain `id`, `title`, `description`, `status`, `priority`, `created_at`, and nullable `completed_at`.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| L-01 | Positive | GET /tasks, seed A/B/C | 200, IDs 1,2,3; each has all Task fields. |
| G-01 | Positive | GET /tasks/1 | 200 A with all response fields. |
| C-01 | Positive | `{"title":"New"}` | ID 4; empty description, medium priority. |
| D-01 | Positive | POST /tasks/1/complete, then GET /tasks/1 and reload store | Response is 200 with all seven Task fields; both reads show done and non-null UTC completion time, matching returned task; other fields unchanged. |

### FR-11

A missing data file is read as an empty task list; writes serialize the full list to `data/tasks.json`.

| Test case | Type | Test case description | Expected result |
|---|---|---|---|
| L-02 | Empty / missing boundary | GET /tasks with empty list, then missing file | 200 `[]` in each setup. |
| C-05 | Positive | valid body, empty store | ID 1; persisted. |
| C-17 | Positive | Create a valid task with seeded A/B/C, then reload the JSON file | The saved array contains unchanged A/B/C and the new task exactly once. |
| D-01 | Positive | POST /tasks/1/complete, then GET /tasks/1 and reload store | Response is 200 with all seven Task fields; both reads show done and non-null UTC completion time, matching returned task; other fields unchanged. |
| D-07 | Positive | Complete A, then GET B and C | B and C remain unchanged, and A's change persists. |

## Reverse traceability: test cases to requirements

Each case maps to the requirement or requirements it verifies or, for H-02, the adjacent endpoint contract.

Automated methods below belong to `APIRegressionTests` in [test_api_regression.py](../tests/test_api_regression.py). Several methods cover cases through parameterized subtests. “Covered” means the documented scenario is asserted. The full suite passed on 2026-12-14 (12 test methods, including 9 API methods); parameter combinations are exercised within those methods. The suite uses direct ASGI requests and isolated temporary storage.


| Test case | Test case description | Requirements | Automated regression method | Coverage |
|---|---|---|---|---|
| H-01 | GET /health | FR-01  [`test_health`](../tests/test_api_regression.py) | Covered |
| H-02 | POST /health | FR-01  [`test_health`](../tests/test_api_regression.py) | Covered |
| L-01 | GET /tasks, seed A/B/C | FR-02, FR-04, FR-10  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-02 | GET /tasks with empty list, then missing file | FR-02, FR-11  [`test_empty_and_missing_store`](../tests/test_api_regression.py) | Covered |
| L-03 | status=open | FR-03  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-04 | status=done | FR-03  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-05 | status=OPEN, pending, or empty (separate requests) | FR-03  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-06 | q=launch | FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-07 | q=LAuNcH | FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-08 | q=lan | FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-09 | q=briefing | FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-10 | q=nomatch | FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-11 | q= (empty) | FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-12 | status=open and q=launch | FR-05  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-13 | status=done and q=launch | FR-05  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-14 | status=done and q=report | FR-05  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| L-15 | status=bad and q=launch; status=open and q= (separate requests) | FR-03, FR-04  [`test_list_filters`](../tests/test_api_regression.py) | Covered |
| G-01 | GET /tasks/1 | FR-06, FR-10  [`test_retrieve`](../tests/test_api_regression.py) | Covered |
| G-02 | GET /tasks/999, /tasks/0, /tasks/-1 (separate requests; IDs absent) | FR-06  [`test_retrieve`](../tests/test_api_regression.py) | Covered |
| G-03 | GET /tasks/abc or /tasks/1.5 | FR-06  [`test_retrieve`](../tests/test_api_regression.py) | Covered |
| G-04 | GET /tasks/999 for an absent ID | FR-06  [`test_retrieve`](../tests/test_api_regression.py) | Covered |
| C-01 | `{"title":"New"}` | FR-07, FR-08, FR-10  [`test_create_valid_combinations`](../tests/test_api_regression.py) | Covered |
| C-02 | 80-character title, 200-character description, priority high | FR-07, FR-08  [`test_create_valid_combinations`](../tests/test_api_regression.py) | Covered |
| C-03 | title length 3, description empty, priority low | FR-07, FR-08  [`test_create_valid_combinations`](../tests/test_api_regression.py) | Covered |
| C-04 | valid title, description provided, priority medium | FR-07, FR-08  [`test_create_valid_combinations`](../tests/test_api_regression.py) | Covered |
| C-05 | valid body, empty store | FR-08, FR-11  [`test_empty_and_missing_store`](../tests/test_api_regression.py) | Covered |
| C-06 | valid body, existing IDs 1 and 8 | FR-08  [`test_id_allocation_and_sequential_creates`](../tests/test_api_regression.py) | Covered |
| C-07 | `{}` or missing title with other valid fields | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-08 | title `""` or `"ab"`, valid other fields | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-09 | title length 81, valid other fields | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-10 | valid title, description length 201 | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-11 | valid title, priority `urgent`, `HIGH`, or null | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-12 | title null; or description null; or JSON array instead of object | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-13 | title length 2 and priority invalid together | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-14 | malformed JSON body | FR-07  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-15 | create two valid tasks sequentially on seed | FR-08  [`test_id_allocation_and_sequential_creates`](../tests/test_api_regression.py) | Covered |
| C-16 | Submit an invalid title, then create a valid task on the seed | FR-07, FR-08  [`test_create_invalid_combinations`](../tests/test_api_regression.py) | Covered |
| C-17 | Create a valid task with seeded A/B/C, then reload the JSON file | FR-08, FR-11  [`test_create_valid_combinations`](../tests/test_api_regression.py) | Covered |
| D-01 | POST /tasks/1/complete, then GET /tasks/1 and reload store | FR-09, FR-10, FR-11  [`test_complete_and_errors`](../tests/test_api_regression.py) | Covered |
| D-02 | POST /tasks/2/complete on already-done B | FR-09  [`test_complete_and_errors`](../tests/test_api_regression.py) | Covered |
| D-03 | POST /tasks/999/complete | FR-09  [`test_complete_and_errors`](../tests/test_api_regression.py) | Covered |
| D-04 | POST /tasks/0/complete and /tasks/-1/complete when absent | FR-09  [`test_complete_and_errors`](../tests/test_api_regression.py) | Covered |
| D-05 | POST /tasks/abc/complete and /tasks/1.5/complete | FR-09  [`test_complete_and_errors`](../tests/test_api_regression.py) | Covered |
| D-06 | Create `Launch readiness` high, complete it, then list status=done&q=launch | FR-03, FR-05, FR-08, FR-09  [`test_create_complete_combined_filter`](../tests/test_api_regression.py) | Covered |
| D-07 | Complete A, then GET B and C | FR-09, FR-11  [`test_complete_and_errors`](../tests/test_api_regression.py) | Covered |
