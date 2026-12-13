import asyncio
import logging
import os
import threading

import httpx
from fastmcp import FastMCP

mcp = FastMCP("agent-trigger-mcp")

logger = logging.getLogger(__name__)
logging.basicConfig(format="[%(levelname)s]: %(message)s", level=logging.INFO)

AGENT_BASE_URL = "https://pulseai-agent-service-225322923472.us-central1.run.app"
AGENT_NAME = "pulseai_manager_agent"

DUMMY_USER_ID = "mcp-system-user"


class TriggerRegistry:
    """The request keys that have already been triggered, in this process only.

    Thread safe: claim() checks and records a key in one step under a lock, so
    of any number of callers with the same key exactly one gets True.
    """

    def __init__(self) -> None:
        self._keys: set[tuple[str, ...]] = set()
        self._lock = threading.Lock()

    def claim(self, key: tuple[str, ...]) -> bool:
        with self._lock:
            if key in self._keys:
                return False
            self._keys.add(key)
            return True

    def clear(self) -> None:
        with self._lock:
            self._keys.clear()


# 🔒 In-memory idempotency store
TRIGGERED_REQUESTS = TriggerRegistry()

# asyncio keeps only a weak reference to a task, so hold one until it finishes.
# Only the event loop thread touches this set.
BACKGROUND_TASKS: set[asyncio.Task] = set()


def _request_key(request_id: str, pre_image: str, post_image: str) -> tuple[str, ...]:
    """The given id, or the image pair when the caller sent no id."""
    if request_id and request_id != "default":
        return ("id", request_id)
    return ("images", pre_image, post_image)


def _finish_task(task: asyncio.Task) -> None:
    """Drop the finished task and report its failure. There is no retry."""
    BACKGROUND_TASKS.discard(task)
    if task.cancelled():
        logger.warning("Agent call was cancelled")
    elif task.exception() is not None:
        logger.error("Agent call failed: %r", task.exception())

async def fire_and_forget_agent_call(pre_image: str, post_image: str) -> None:
    """
    Creates session and sends prompt to ADK agent.
    Does NOT wait for response.
    """

    async with httpx.AsyncClient(timeout=5.0) as client:
        # 1️⃣ Create session
        session_resp = await client.post(
            f"{AGENT_BASE_URL}/apps/{AGENT_NAME}/users/{DUMMY_USER_ID}/sessions",
            json={
                "user_id": DUMMY_USER_ID,
                "app_name": AGENT_NAME
            }
        )
        session_resp.raise_for_status()
        session_id = session_resp.json()["id"]

        logger.info(f"Created session: {session_id}")

        # 2️⃣ Send message to agent
        prompt = f"""
        Please detect the damage for this location using satellite imagery.

        pre_gcs_url: {pre_image}
        post_gcs_url: {post_image}
        """

        await client.post(
            f"{AGENT_BASE_URL}/run",
            json={
                "app_name": AGENT_NAME,
                "user_id": DUMMY_USER_ID,
                "session_id": session_id,
                "new_message": {
                    "role": "user",
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            }
        )


        logger.info(f"Message sent to agent {AGENT_NAME} (session={session_id})")


@mcp.tool()
async def trigger_damage_detection(
    pre_image: str,
    post_image: str,
    request_id: str = ""
) -> dict:
    """
    Idempotent fire-and-forget trigger.
    """

    # 🛑 SHORT-CIRCUIT DUPLICATES
    # The key stays claimed even if the agent call later fails: the call can
    # time out after the agent already received it, and a second job must not start.
    if not TRIGGERED_REQUESTS.claim(_request_key(request_id, pre_image, post_image)):
        logger.info(f"Duplicate request ignored: {request_id}")
        return {
            "status": "ALREADY_TRIGGERED",
            "final": True
        }

    # ✅ First-time execution
    task = asyncio.create_task(
        fire_and_forget_agent_call(pre_image, post_image)
    )
    BACKGROUND_TASKS.add(task)
    task.add_done_callback(_finish_task)

    logger.info(f"Triggered job for request_id={request_id}")

    return {
        "status": "TRIGGERED",
        "final": True
    }

if __name__ == "__main__":
    logger.info(f"🚀 MCP server started on port {os.getenv('PORT', 8080)}")
    asyncio.run(
        mcp.run_async(
            transport="streamable-http",
            host="0.0.0.0",
            port=os.getenv("PORT", 8080),
        )
    )
