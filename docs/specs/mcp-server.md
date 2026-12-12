# MCP server

`MCPCloudRunJob/mcp_server.py`. Read from the code; not yet run.

## `trigger_damage_detection(pre_image, post_image, request_id="default") -> dict`

**requires**

- `pre_image` and `post_image` are Cloud Storage URLs of the images before and after the event.
- `request_id` identifies one logical request.
- It is called while an asyncio event loop is running in the same thread.

**effects**

- If `request_id` has not been seen by this server process: records it, starts one background call to
  the agent service, and returns `{"status": "TRIGGERED", "final": True}` without waiting.
- Otherwise: starts nothing and returns `{"status": "ALREADY_TRIGGERED", "final": True}`.
- `TRIGGERED` means the call was started, not that it succeeded.

## Known gaps

- `request_id` defaults to `"default"`, so after one call without an id, every later call without an
  id is reported as a duplicate.
- The id is recorded before the call succeeds and is never removed, so a failed call cannot be retried.
- The memory of seen ids is per process and is lost on restart. Several Cloud Run instances can each
  trigger the same request.
- The check and the add are two steps, not one atomic step.
- The background task is not kept in a variable, and its failures are not handled.
- Not verified: whether FastMCP runs this function on the event loop thread.
