import argparse
from google.cloud import run_v2
import uuid

# --- Configuration Constants ---
# Replace these with your actual values
PROJECT_ID = "pulseai-482310"
REGION = "us-central1"
DOCKER_IMAGE_NAME = "us-central1-docker.pkg.dev/pulseai-482310/damagedetection/pulseai_damagedetection_pipeline:latest"
JOB_NAME_PREFIX = "pulseai-damagedetection-job-"
OUTPUT_PREFIX = "Output/" + str(uuid.uuid4()) + "/"

def submit_cloud_run_job(pre_gcs_url, post_gcs_url, rndir_path, loc_weights_path, class_weights_path):
    """Submits a Cloud Run Job and waits for completion."""
    client = run_v2.JobsClient()
    job_id = JOB_NAME_PREFIX + datetime.now().strftime("%Y%m%d-%H%M%S")
    parent = f"projects/{PROJECT_ID}/locations/{REGION}"
    job_name = f"{parent}/jobs/{job_id}"

    # 1. Define Command Arguments (GCS URLs and other paths)
    container_args = [
        "--rndir", rndir_path,
        "--input", pre_gcs_url,
        "--input_post", post_gcs_url,
        "--localization_weights", loc_weights_path,
        "--classification_weights", class_weights_path,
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
                        ),
                    )
                ]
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
    execution_result = execution_operation.result() # Wait for job execution to finish

    print(f"Job completed.")
    return "Done"

def main():
    parser = argparse.ArgumentParser(description="Submits xView2 inference job to Google Cloud Run.")
    parser.add_argument('--pre_image', help="Local path to the pre-disaster image.")
    parser.add_argument('--post_image', help="Local path to the post-disaster image.")
    parser.add_argument('--rndir_path', help="Base path to xview2_baseline inside the Docker image (e.g., /app/xView2_baseline).")
    parser.add_argument('--loc_weights_path', help="Localization weights path inside the Docker image.")
    parser.add_argument('--class_weights_path', help="Classification weights path inside the Docker image.")
    args = parser.parse_args()

    # 2. Submit Cloud Run Job
    submit_cloud_run_job(
        args.pre_image, 
        args.post_image, 
        args.rndir_path,
        args.loc_weights_path,
        args.class_weights_path
    )
    
    
    print(f"\nInference complete! Final overlay image available at: https://storage.googleapis.com/disaster-damage-identification/{OUTPUT_PREFIX}overlay_final.png")

if __name__ == "__main__":
    from datetime import datetime
    main()