import os
import uuid
from datetime import datetime

from google.cloud import run_v2  # type: ignore[attr-defined]


def submit_cloud_run_job(pre_gcs_url:str, post_gcs_url:str) -> dict[str, str]:
    '''
    Args:

    pre_gcs_url: GCS Image URI for Image type of Pre disaster
    post_gcs_url: GCS Image URI for Image type of Post disaster

    '''

    # --- Configuration Constants ---
    PROJECT_ID = os.environ.get("PROJECT_ID")
    REGION = "us-central1"
    DOCKER_IMAGE_NAME = (
        f"us-central1-docker.pkg.dev/{PROJECT_ID}/damagedetection/pulseai_damagedetection_pipeline:latest")
    JOB_NAME_PREFIX = "pulseai-damagedetection-job-"
    OUTPUT_PREFIX = "Output/" + str(uuid.uuid4()) + "/"

    """Submits a Cloud Run Job and waits for completion."""
    client = run_v2.JobsClient()
    job_id = JOB_NAME_PREFIX + datetime.now().strftime("%Y%m%d-%H%M%S")
    parent = f"projects/{PROJECT_ID}/locations/{REGION}"
    job_name = f"{parent}/jobs/{job_id}"

    # 1. Define Command Arguments (GCS URLs and other paths)
    container_args = [
        "--rndir", "/app/PulseAI_DamageView",
        "--input", pre_gcs_url,
        "--input_post", post_gcs_url,
        "--localization_weights", "/app/PulseAI_DamageView/weights/localization.h5",
        "--classification_weights", "/app/PulseAI_DamageView/weights/classification.hdf5",
        "--output_prefix", OUTPUT_PREFIX
    ]

    # 2. Configure the Job
    job = run_v2.Job(
        template=run_v2.ExecutionTemplate(
            template=run_v2.TaskTemplate(
                containers=[
                    run_v2.Container(
                        image=DOCKER_IMAGE_NAME,
                        args=container_args,
                        resources=run_v2.ResourceRequirements(
                            cpu_idle=False,
                            limits={
                                "cpu": "4",
                                "memory": "16Gi"
                            }
                        )
                    )
                ],
            ),
            # Specify 1 task instance
            parallelism=1,
            task_count=1
        )
    )

    # 3. Create the Job
    print(f"\nCreating Cloud Run Job: {job_id}")
    operation = client.create_job(parent=parent, job=job, job_id=job_id)
    operation.result() # Wait for job creation to finish

    # 4. Execute the Job
    print("Starting Job execution...")
    execution_operation = client.run_job(name=job_name)
    execution_operation.result() # Wait for job execution to finish

    print("Job completed.")

    print({
        "Pre Image Url": pre_gcs_url,
        "Post Image Url": post_gcs_url,
        "Overlay Image": f"https://storage.googleapis.com/disaster-damage-identification/{OUTPUT_PREFIX}overlay_final.png",
        "Inference Data": f"https://storage.googleapis.com/disaster-damage-identification/{OUTPUT_PREFIX}inference.json"
    })

    return {
        "Pre Image Url": pre_gcs_url,
        "Post Image Url": post_gcs_url,
        "Overlay Image": f"https://storage.googleapis.com/disaster-damage-identification/{OUTPUT_PREFIX}overlay_final.png",
        "Inference Data": f"https://storage.googleapis.com/disaster-damage-identification/{OUTPUT_PREFIX}inference.json"
    }
