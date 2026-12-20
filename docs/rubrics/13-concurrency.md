# Rubric 13: concurrency

## Rubric

-

## What we did

Reviewed how the MCP trigger server handles concurrent and repeated calls, and fixed what was wrong.

**What we checked first.** Under FastMCP 2.13.1 the tool runs on the event loop thread (same thread id as the loop).
With no `await` between the old "is it in the set?" and "add it", two calls could not interleave, so the suspected
race did **not** happen in practice. It was safe only because of that unstated assumption.

**Real problems found.**
1. Without a `request_id`, every call shared the key `"default"`, so only the first job ever started.
2. The `create_task` handle was dropped. asyncio keeps only a weak reference, so a task can be garbage collected.
3. A failed agent call was never handled or logged by the server.

## Safety argument

- `TriggerRegistry.claim` checks and adds under one lock, so exactly one caller per key gets `True`, on any thread.
- The tool is `async def`, so it runs on the event loop, where `create_task` is valid and `BACKGROUND_TASKS`
  is only used by one thread.
- Each task is held in `BACKGROUND_TASKS` until its done callback removes it and logs any failure.
- At most once: a key stays claimed after a failure. The HTTP client gives up after 5 seconds, possibly after the
  agent already received the request, so retrying could start a second job.

## Limits

- The registry is per process. Cloud Run can run several instances, each with its own set, and a restart empties it.
  A real guarantee needs shared storage (for example a database insert with a unique key).
- A failed job can only be started again with a different `request_id`.
- The same image pair without an id counts as the same request.
- Not verified against the deployed agent service.

## Where (files)

- `MCPCloudRunJob/mcp_server.py`
- `MCPCloudRunJob/tests/test_mcp_server.py`

## Before

No tests. 2 of the 4 new behaviour tests failed: a second request with different images was rejected, and a failed
call produced no error log.

## After

5 tests pass, including 50 concurrent duplicate calls and 32 threads racing for one key.
Run from `MCPCloudRunJob/`: `python -m unittest discover -s tests -t .`

## Evidence (PRs/commits)

- Branch `rubric/13-concurrency` (first commit: the failing tests)

## Concurrent rule workers

`PulseRules/pulserules/worker.py` runs the rules on a replayed event stream with several threads. The design and
the safety argument are in [`docs/CONCEPTS.md`](../CONCEPTS.md). Tests: `PulseRules/tests/test_worker.py`.
