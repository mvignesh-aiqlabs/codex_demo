# API test cases and requirements traceability

## Execution setup and oracle

Run against an isolated copy of the app with a temporary `DATA_FILE`; never mutate the checked-in fixture. Reset the fixture before each independent case, except explicitly sequential cases. Seed tasks as follows: **A** ID 1, title `Launch Plan`, description `Prepare briefing`, status `open`, priority `high`; **B** ID 2, title `Fix Login`, description `LAUNCH follow-up`, status `done`, priority `medium`; **C** ID 3, title `Archive report`, description `Annual summary`, status `open`, priority `low`. Give each valid creation and completion timestamps consistent with its status. IDs in expected lists are sets; ordering is not a requirement. Send JSON with `Content-Type: application/json`. Assertions check status, response fields and persisted state as specified; compare timestamps as parsed datetimes rather than exact clock values. The tables below define acceptance scenarios. They are not a claim that every case has been automated or executed. Automated service regression coverage is in `tests/test_service.py`; run it with `python -m unittest discover -s tests -v`. It covers search/status combinations, empty storage, and creation followed by search, completion, and a fresh storage read. Live API search checks were also run separately.

## Health and list

| Case | Requirement | Input / setup | Expected result |
|---|---|---|---|
| H-01 | FR-01 | GET /health | 200, exactly `{"status":"ok"}`. |
| H-02 | FR-01 | POST /health | 405 Method Not Allowed; the request does not return the health success response. |
| L-01 | FR-02, FR-04, FR-10 | GET /tasks, seed A/B/C | 200, IDs 1,2,3; each has all Task fields. |
| L-02 | FR-02, FR-11 | GET /tasks with empty list, then missing file | 200 `[]` in each setup. |
| L-03 | FR-03 | status=open | 200 IDs 1,3. |
| L-04 | FR-03 | status=done | 200 ID 2. |
| L-05 | FR-03 | status=OPEN, pending, or empty (separate requests) | Each 422. |
| L-06 | FR-04 | q=launch | 200 IDs 1,2 (title and description). |
| L-07 | FR-04 | q=LAuNcH | 200 IDs 1,2; case insensitive. |
| L-08 | FR-04 | q=lan | 200 ID 1; substring matching in Plan. |
| L-09 | FR-04 | q=briefing | 200 ID 1; description match. |
| L-10 | FR-04 | q=nomatch | 200 `[]`. |
| L-11 | FR-04 | q= (empty) | 422. |
| L-12 | FR-05 | status=open and q=launch | 200 ID 1. |
| L-13 | FR-05 | status=done and q=launch | 200 ID 2. |
| L-14 | FR-05 | status=done and q=report | 200 `[]`. |
| L-15 | FR-03–04 | status=bad and q=launch; status=open and q= (separate requests) | Each 422. |

## Retrieve

| Case | Requirement | Input / setup | Expected result |
|---|---|---|---|
| G-01 | FR-06, FR-10 | GET /tasks/1 | 200 A with all response fields. |
| G-02 | FR-06 | GET /tasks/999, /tasks/0, /tasks/-1 (separate requests; IDs absent) | Each 404, detail `Task not found`. |
| G-03 | FR-06 | GET /tasks/abc or /tasks/1.5 | Each 422. |
| G-04 | FR-06 | GET /tasks/999 for an absent ID | 404 error object with detail `Task not found`; no task-shaped success response. |

## Create: parameter combinations and validation

For each successful case, verify response 201 includes all seven Task fields (`id`, `title`, `description`, `status`, `priority`, `created_at`, `completed_at`), input/default values, status open, null completed_at, valid UTC created_at, unique expected ID, and subsequent GET of that ID returns equivalent data. Reset seed between rows.

| Case | Requirement | JSON body / setup | Expected result |
|---|---|---|---|
| C-01 | FR-07–08, FR-10 | `{"title":"New"}` | ID 4; empty description, medium priority. |
| C-02 | FR-07–08 | 80-character title, 200-character description, priority high | Accepted at both upper boundaries. |
| C-03 | FR-07–08 | title length 3, description empty, priority low | Accepted at lower boundaries. |
| C-04 | FR-07–08 | valid title, description provided, priority medium | Accepted with supplied values. |
| C-05 | FR-08, FR-11 | valid body, empty store | ID 1; persisted. |
| C-06 | FR-08 | valid body, existing IDs 1 and 8 | ID 9; persisted. |
| C-07 | FR-07 | `{}` or missing title with other valid fields | 422; no record added. |
| C-08 | FR-07 | title `""` or `"ab"`, valid other fields | Each 422; no record added. |
| C-09 | FR-07 | title length 81, valid other fields | 422; no record added. |
| C-10 | FR-07 | valid title, description length 201 | 422; no record added. |
| C-11 | FR-07 | valid title, priority `urgent`, `HIGH`, or null | Each 422; no record added. |
| C-12 | FR-07 | title null; or description null; or JSON array instead of object | Each 422; no record added. |
| C-13 | FR-07 | title length 2 and priority invalid together | 422; no record added. |
| C-14 | FR-07 | malformed JSON body | 422; no record added. |
| C-15 | FR-08 | create two valid tasks sequentially on seed | IDs 4 then 5; both remain retrievable. |
| C-16 | FR-07–08 | Submit an invalid title, then create a valid task on the seed | Invalid request returns 422 and creates no record; valid request receives ID 4 and persists. |
| C-17 | FR-08, FR-11 | Create a valid task with seeded A/B/C, then reload the JSON file | The saved array contains unchanged A/B/C and the new task exactly once. |

## Completion and cross-operation flows

| Case | Requirement | Input / setup | Expected result |
|---|---|---|---|
| D-01 | FR-09–11 | POST /tasks/1/complete, then GET /tasks/1 and reload store | Response is 200 with all seven Task fields; both reads show done and non-null UTC completion time, matching returned task; other fields unchanged. |
| D-02 | FR-09 | POST /tasks/2/complete on already-done B | 200 and done with a non-null completion timestamp; persistence expected. Timestamp retention vs refresh is unspecified. |
| D-03 | FR-09 | POST /tasks/999/complete | 404 `Task not found`; store unchanged. |
| D-04 | FR-09 | POST /tasks/0/complete and /tasks/-1/complete when absent | Each 404; store unchanged. |
| D-05 | FR-09 | POST /tasks/abc/complete and /tasks/1.5/complete | Each 422; store unchanged. |
| D-06 | FR-03, FR-05, FR-08–09 | Create `Launch readiness` high, complete it, then list status=done&q=launch | List returns exactly IDs 2 and 4; ID 4 is done with a non-null completion timestamp. |
| D-07 | FR-09, FR-11 | Complete A, then GET B and C | B and C remain unchanged, and A's change persists. |

## Requirements traceability

See the separate [requirements-to-test traceability matrix](requirements-test-traceability.md).

H-02 checks an unsupported HTTP method adjacent to FR-01; it does not test a failure state specified by FR-01. For FR-02 and FR-11, an empty or missing store is a boundary, not an error. FR-10 specifies successful task responses and does not define a negative response-shape requirement; G-04 checks FR-06 instead. Storage errors, simultaneous writes, unexpected fields, whitespace-only input, Unicode matching, repeat completion timestamp policy, and sorting are outside the specified acceptance contract; investigate separately after product decisions rather than treating an arbitrary outcome as a failure.

