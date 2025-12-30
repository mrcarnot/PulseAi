from fastmcp import FastMCP
import asyncio
import logging
import os
import httpx

mcp = FastMCP("agent-trigger-mcp")

logger = logging.getLogger(__name__)
logging.basicConfig(format="[%(levelname)s]: %(message)s", level=logging.INFO)

AGENT_BASE_URL = "https://pulseai-agent-service-225322923472.us-central1.run.app"
AGENT_NAME = "pulseai_manager_agent"

DUMMY_USER_ID = "mcp-system-user"

# 🔒 In-memory idempotency store
TRIGGERED_REQUESTS = set()

async def fire_and_forget_agent_call(pre_image: str, post_image: str):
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
def trigger_damage_detection(
    pre_image: str,
    post_image: str,
    request_id: str = "default"
) -> dict:
    """
    Idempotent fire-and-forget trigger.
    """

    # 🛑 SHORT-CIRCUIT DUPLICATES
    if request_id in TRIGGERED_REQUESTS:
        logger.info(f"Duplicate request ignored: {request_id}")
        return {
            "status": "ALREADY_TRIGGERED",
            "final": True
        }

    # ✅ First-time execution
    TRIGGERED_REQUESTS.add(request_id)

    asyncio.create_task(
        fire_and_forget_agent_call(pre_image, post_image)
    )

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
