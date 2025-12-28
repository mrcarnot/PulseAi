from fastmcp import FastMCP
from google.cloud import run_v2
from datetime import datetime
import uuid
import asyncio
import logging
import os

mcp = FastMCP("cloudrun-job-trigger")

logger = logging.getLogger(__name__)
logging.basicConfig(format="[%(levelname)s]: %(message)s", level=logging.INFO)


PROJECT_ID = "pulseai-482310"
REGION = "us-central1"
DOCKER_IMAGE = "us-central1-docker.pkg.dev/pulseai-482310/damagedetection/pulseai_damagedetection_pipeline:latest"

@mcp.tool()
def trigger_damage_detection(pre_image: str, post_image: str) -> dict:
    """
    Triggers a Cloud Run Job for damage detection.
    Fire-and-forget. Does not wait for completion.
    """

    logger.info(f"Got details: {pre_image} and {post_image}")

    client = run_v2.JobsClient()

    job_id = (
        f"pulseai-damage-"
        f"{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-"
        f"{uuid.uuid4().hex[:6]}"
    )

    logger.info(f"Job Id: {job_id}")

    parent = f"projects/{PROJECT_ID}/locations/{REGION}"

    job = run_v2.Job(
        template=run_v2.ExecutionTemplate(
            template=run_v2.TaskTemplate(
                containers=[
                    run_v2.Container(
                        image=DOCKER_IMAGE,
                        args=[
                            "--input", pre_image,
                            "--input_post", post_image
                        ],
                        resources=run_v2.ResourceRequirements(
                            limits={"cpu": "4", "memory": "16Gi"}
                        )
                    )
                ]
            ),
            task_count=1
        )
    )

    # Create & run job
    client.create_job(parent=parent, job=job, job_id=job_id).result()
    client.run_job(name=f"{parent}/jobs/{job_id}")

    logger.info({
        "status": "submitted",
        "job_id": job_id
    })

    return {
        "status": "submitted",
        "job_id": job_id
    }

if __name__ == "__main__":
    logger.info(f"🚀 MCP server started on port {os.getenv('PORT', 8080)}")
    # Could also use 'sse' transport, host="0.0.0.0" required for Cloud Run.
    asyncio.run(
        mcp.run_async(
            transport="streamable-http",
            host="0.0.0.0",
            port=os.getenv("PORT", 8080),
        )
    )
