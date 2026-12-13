import io
import os
import uuid
from typing import Dict, List

from google.adk.tools import ToolContext
from google.cloud import storage, vision  # type: ignore[attr-defined]
from PIL import Image, ImageDraw

# --- 1. GCS UPLOAD FUNCTION (Unchanged) ---
# This function is used by the main tool.

def upload_to_gcs(image_bytes: bytes, filename: str) -> str:
    """Uploads a file to a GCS bucket."""

    # Get configuration from environment variables
    PROJECT_ID = os.getenv("PROJECT_ID")

    gcs_path = "HumanDetectionOutput/" + filename
    storage_client = storage.Client(project=PROJECT_ID)
    bucket = storage_client.bucket("detect-people-in-images")
    blob = bucket.blob(gcs_path)

    try:
        blob.upload_from_string(image_bytes, content_type="image/png")
        print(f"Successfully uploaded to GCS at {blob.public_url}")
        return blob.public_url
    except Exception as e:
        print(f"Error uploading to GCS: {e}")
        raise


# --- 2. NEW: GOOGLE CLOUD VISION HELPER ---
# This function calls the pre-trained Vision API for object detection.

def run_google_vision_detection(image_bytes: bytes, image_width: int, image_height: int) -> List[Dict[str, int]]:
    """
    Calls the Google Cloud Vision API for object localization.

    Args:
        image_bytes: Raw bytes of the image.
        image_width: Original image width for un-normalizing boxes.
        image_height: Original image height for un-normalizing boxes.

    Returns:
        A list of bounding box dictionaries for "Person" objects.
    """

    # Initialize the Vision client
    client = vision.ImageAnnotatorClient()

    # Prepare the image
    image = vision.Image(content=image_bytes)

    # --- Make the prediction ---
    print("Calling Google Cloud Vision for object detection...")
    response = client.object_localization(image=image)
    objects = response.localized_object_annotations

    # --- Parse the prediction ---
    parsed_boxes = []

    # Confidence threshold: only accept detections > 50%
    CONFIDENCE_THRESHOLD = 0.2

    for obj in objects:
        # We only care about 'Person'
        if obj.name == 'Person' and obj.score >= CONFIDENCE_THRESHOLD:

            # The Vision API returns normalized vertices (0.0 to 1.0)
            # We can use the first (top-left) and third (bottom-right)
            # to get the bounding box.

            # Top-left vertex
            xmin_norm = obj.bounding_poly.normalized_vertices[0].x
            ymin_norm = obj.bounding_poly.normalized_vertices[0].y

            # Bottom-right vertex
            xmax_norm = obj.bounding_poly.normalized_vertices[2].x
            ymax_norm = obj.bounding_poly.normalized_vertices[2].y

            # Un-normalize the coordinates to get pixel values
            x_min = int(xmin_norm * image_width)
            y_min = int(ymin_norm * image_height)
            x_max = int(xmax_norm * image_width)
            y_max = int(ymax_norm * image_height)

            parsed_boxes.append({
                "x_min": x_min,
                "y_min": y_min,
                "x_max": x_max,
                "y_max": y_max
            })

    print(f"Cloud Vision API found {len(parsed_boxes)} humans.")
    return parsed_boxes


# --- 3. THE ALL-IN-ONE TOOL (Slightly Updated) ---
# This is the *only* tool the agent will call.

def detect_and_draw_humans(tool_context: ToolContext) -> dict:
    """
    Detects humans in the input image using the Google Cloud Vision API,
    draws bounding boxes, uploads the result to GCS, and returns a summary.

    Args:
        tool_context: The context of the tool call, including the input image.
    """

    # 1️⃣ Extract the uploaded image
    print("Tool 'detect_and_draw_humans' triggered.")
    image_bytes = None
    for part in tool_context.user_content.parts:
        if hasattr(part, "inline_data") and part.inline_data:
            image_bytes = part.inline_data.data
            break

    if not image_bytes:
        return {"error": "No image found in the provided context."}

    # 2️⃣ Get image dimensions (needed for un-normalizing)
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        width, height = image.size
    except Exception as e:  # noqa: BLE001 (tool boundary: the error is reported to the agent)
        return {"error": f"Failed to read image: {e}"}

    # 3️⃣ Run Google Vision Detection to get boxes
    try:
        # --- THIS IS THE ONLY LINE THAT CHANGED IN THIS FUNCTION ---
        boxes = run_google_vision_detection(image_bytes, width, height)
    except Exception as e:  # noqa: BLE001 (tool boundary: the error is reported to the agent)
        return {"error": f"Error during Google Vision detection: {e}"}

    if not boxes:
        return {
            "public_url": None,
            "people_count": 0,
            "summary": "No humans were detected in the image."
        }

    # 4️⃣ Draw boxes on the *original* image (Unchanged)
    draw = ImageDraw.Draw(image)
    for box in boxes:
        x_min, y_min = box["x_min"], box["y_min"]
        x_max, y_max = box["x_max"], box["y_max"]
        draw.rectangle([(x_min, y_min), (x_max, y_max)], outline="red", width=5)

    # 5️⃣ Convert annotated image to bytes for upload (Unchanged)
    img_buffer = io.BytesIO()
    image.save(img_buffer, format="PNG")
    img_buffer.seek(0)

    # 6️⃣ Upload to GCS (Unchanged)
    try:
        filename = f"annotated_vision_api_{uuid.uuid4().hex}.png"
        public_url = upload_to_gcs(img_buffer.getvalue(), filename)
    except Exception as e:  # noqa: BLE001 (tool boundary: the error is reported to the agent)
        return {"error": f"Failed to upload annotated image: {e}"}

    # 7️⃣ Return structured output to the agent (Unchanged)
    return {
        "public_url": public_url,
        "people_count": len(boxes),
        "summary": f"Successfully detected {len(boxes)} humans. Annotated image is available at the link."
    }
