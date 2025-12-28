import argparse
import os
import shutil
import subprocess
import sys
import json
import uuid
from datetime import datetime
from google.cloud import storage

# --- Configuration ---
INFERENCE_BASE = "/tmp/inference"
IMAGES_BASE = "/tmp/pulseai_damage_detection/"
PROJECT_ID = "pulseai-482310"
GCS_BUCKET_NAME = "disaster-damage-identification"
PRE_IMAGE_PATH = IMAGES_BASE + "pre_disaster.png"
POST_IMAGE_PATH = IMAGES_BASE + "post_disaster.png"
MASK_OUTPUT_PATH = IMAGES_BASE + "mask_image.png"
OVERLAY_OUTPUT_PATH = IMAGES_BASE + "overlay_image.png"

storage_client = storage.Client(project=PROJECT_ID)
bucket = storage_client.bucket(GCS_BUCKET_NAME)


def setup_cleanup():
    """Sets up a trap to handle Ctrl-C or errors and clean up the temporary directory."""
    def trap_ctrlc(signum, frame):
        print(f"\nCtrl-C or Error caught (Signal {signum})...performing clean up.")
        cleanup()
        sys.exit(99)

    # Register the cleanup function for common termination signals
    # SIGINT (2), SIGHUP (1), SIGQUIT (3), SIGTERM (15 - standard termination)
    import signal
    for sig in (signal.SIGINT, signal.SIGHUP, signal.SIGQUIT, signal.SIGTERM):
        signal.signal(sig, trap_ctrlc)

def cleanup():
    """Deletes the temporary inference directory."""
    if os.path.isdir(INFERENCE_BASE):
        try:
            shutil.rmtree(INFERENCE_BASE)
        except OSError as e:
            print(f"Error removing temporary directory {INFERENCE_BASE}: {e}")
    if os.path.isdir(IMAGES_BASE):
        try:
            shutil.rmtree(IMAGES_BASE)
        except OSError as e:
            print(f"Error removing temporary directory {IMAGES_BASE}: {e}")
        
def extract_inference_info(inference_file_path):
    data_dict = {}

    with open(inference_file_path, "r") as f:
        data = json.load(f)


    for obj in data["features"]["xy"]:
        property_data = obj["properties"]
        if property_data["subtype"] not in data_dict:
            data_dict[property_data["subtype"]] = 1
        else:
            data_dict[property_data["subtype"]] += 1
    
    return data_dict


def download_from_gcs(pre_image_uri, post_image_uri):
    with open(PRE_IMAGE_PATH, "wb") as pre_img:
        storage_client.download_blob_to_file(pre_image_uri, pre_img)
    
    with open(POST_IMAGE_PATH, "wb") as post_img:
        storage_client.download_blob_to_file(post_image_uri, post_img)

    print("Downloaded the Pre and Post Disaster Images.")


def upload_to_gcs(gcs_base_name, inference_data):
    gcs_path = gcs_base_name + "overlay_final.png"
    inference_gcs_path = gcs_base_name + "inference.json"
    json_string = json.dumps(inference_data, indent=4)

    blob = bucket.blob(gcs_path)
    inference_blob = bucket.blob(inference_gcs_path)

    print(f"Uploading {OVERLAY_OUTPUT_PATH} to gs://{GCS_BUCKET_NAME}/{gcs_path}...")
    blob.upload_from_filename(OVERLAY_OUTPUT_PATH)

    print(f"Uploading Inference data to gs://{GCS_BUCKET_NAME}/{inference_gcs_path}...")
    inference_blob.upload_from_string(data=json_string, content_type="application/json")

    return blob.public_url


def run_command(command,cwd="."):
    """Executes a subprocess command and logs stdout/stderr."""
    print(f"Executing: {' '.join(command)}")
    try:
        # Use subprocess.run to execute the command
        result = subprocess.run(
            command,
            check=True,  # Raise CalledProcessError for non-zero exit codes
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=cwd
        )
        print(f"\n--- COMMAND: {' '.join(command)} ---\n")
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"\n--- ERROR COMMAND: {' '.join(command)} ---\n")
        print(f"Command failed with exit code {e.returncode}:\n")
        print(e.output)
        print("\n\nExecution Halted due to error.\n")
        cleanup()
        sys.exit(e.returncode)


def main():
    # 1. Setup Argument Parsing
    parser = argparse.ArgumentParser(
        description="Runs the xView2 polygonization and damage classification inference pipeline.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument('-x', '--rndir', required=True, help="Path to xview-2 repository base directory.")
    parser.add_argument('-i', '--input', required=True, help="/full/path/to/input/pre-disaster/image.png")
    parser.add_argument('-p', '--input_post', required=True, help="/full/path/to/input/post-disaster/image.png")
    parser.add_argument('-l', '--localization_weights', required=True, help="Path to localization_weights")
    parser.add_argument('-c', '--classification_weights', required=True, help="Path to classification_weights")
    parser.add_argument('-o', '--output_prefix', required=True, help="GS prefix path for overlay image")
    args = parser.parse_args()

    # --- Initial Setup ---
    setup_cleanup()
    
    # Resolve paths
    RNDIR = os.path.abspath(args.rndir)
    
    # Extract image filename and create temp paths
    input_image_name = os.path.basename(args.input)
    image_base_name = os.path.splitext(input_image_name)[0]
    label_temp = os.path.join(INFERENCE_BASE, image_base_name, "labels")
    output_polygons_dir = os.path.join(INFERENCE_BASE, "output_polygons")
    localization_output_json = os.path.join(label_temp, f"{image_base_name}.json")
    classification_inference_json = os.path.join(INFERENCE_BASE, "classification_inference.json")
    final_inference_json = os.path.join(INFERENCE_BASE, "inference.json")
    output_csv = os.path.join(INFERENCE_BASE, "output.csv")
    
    # Create necessary directories
    os.makedirs(label_temp, exist_ok=True)
    os.makedirs(output_polygons_dir, exist_ok=True)
    os.makedirs(IMAGES_BASE, exist_ok=True)
    
    print(f"==========\n{datetime.now().isoformat()}\n\n")
    
    download_from_gcs(args.input, args.input_post)

    # --- 2. Run Localization Inference (Outputs JSON with Polygons) ---
    print("\n--- Running localization (Building Detection) ---")
    localization_script_path = os.path.join(RNDIR, "pulseai", "inference", "inference.py")
    
    command_localize = [
        sys.executable,  # Use the current Python interpreter
        localization_script_path,
        "--input", PRE_IMAGE_PATH,
        "--weights", args.localization_weights,
        "--mean", os.path.join(RNDIR, "weights", "mean.npy"),
        "--output", localization_output_json
    ]
    run_command(command_localize,os.path.join(RNDIR, "pulseai", "inference"))

    # --- 3. Classification Pre-Processing (Extracts Polygons from Post-Disaster Image) ---
    print("\n--- Running classification data pre-processing ---")
    process_data_script_path = os.path.join(RNDIR, "model", "process_data_inference.py")
    
    command_process_data = [
        sys.executable,
        process_data_script_path,
        "--input_img", POST_IMAGE_PATH,
        "--label_path", localization_output_json,
        "--output_dir", output_polygons_dir,
        "--output_csv", output_csv
    ]
    run_command(command_process_data,os.path.join(RNDIR, "model"))

    # --- 4. Run Classification Inference (Outputs JSON with Damage Classes) ---
    print("\n--- Running damage classification inference ---")
    damage_inference_script_path = os.path.join(RNDIR, "model", "damage_inference.py")
    
    command_classify = [
        sys.executable,
        damage_inference_script_path,
        "--test_data", output_polygons_dir,
        "--test_csv", output_csv,
        "--model_weights", args.classification_weights,
        "--output_json", classification_inference_json
    ]
    run_command(command_classify,os.path.join(RNDIR, "model"))

    # --- 5. Combine Polygons and Classes (Final GeoJSON/xView-2 format) ---
    print("\n--- Formatting JSON and combining predictions ---")
    combine_jsons_script_path = os.path.join(RNDIR, "utils", "combine_jsons.py")
    
    command_combine = [
        sys.executable,
        combine_jsons_script_path,
        "--polys", localization_output_json,
        "--classes", classification_inference_json,
        "--output", final_inference_json
    ]
    run_command(command_combine,os.path.join(RNDIR, "model"))
    
    # --- 6. Generate Final Output Image (Segmentation Mask) ---
    print("\n--- Finalizing output image file ---")
    image_output_script_path = os.path.join(RNDIR, "utils", "inference_image_output.py")

    command_finalize = [
        sys.executable,
        image_output_script_path,
        "--input", final_inference_json,
        "--output", MASK_OUTPUT_PATH
    ]
    run_command(command_finalize,os.path.join(RNDIR, "model"))
    
    # --- 7. Generate Overlay Image (Added as final step) ---
    print("\n--- Generating final overlay image ---")
    overlay_script_path = os.path.join(RNDIR, "overlay_output_to_image", "submission_to_overlay_polys.py")

    command_overlay = [
        sys.executable,
        overlay_script_path,
        "--image", POST_IMAGE_PATH, # Post-disaster image
        "--damage", MASK_OUTPUT_PATH, # Final output image (damage mask)
        "--localization", MASK_OUTPUT_PATH, # Often uses the same damage mask for localization overlay
        "--output", OVERLAY_OUTPUT_PATH 
    ]
    run_command(command_overlay,os.path.join(RNDIR, "model"))

    inference_data = extract_inference_info(final_inference_json)
    print("\nInference Information:\n")
    print(str(inference_data))

    gcs_overlay_uri = upload_to_gcs(args.output_prefix, inference_data)

    print("\n==========\nDone!\n")

    print("\n##### OUTPUT #####\n")
    print({
        "overlay_image_path": gcs_overlay_uri,
        "inference_data": inference_data
    })
    print("\n##########\n")
    print("\n✅ Inference pipeline completed successfully!")

if __name__ == "__main__":
    main()