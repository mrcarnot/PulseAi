import io
import os
import uuid

from google.adk.tools import ToolContext
from google.cloud import storage
from PIL import Image


def upload_to_gcs(tool_context: ToolContext):
    image_obj = None
    file_bytes = None

    for part in tool_context.user_content.parts:
        if hasattr(part, "inline_data") and part.inline_data:
            blob = part.inline_data
            file_bytes = blob.data
            try:
                image_obj = Image.open(io.BytesIO(file_bytes))
            except Exception:
                image_obj = None

    if not image_obj and not file_bytes:
        return None

    gcs_path = "CaseImages/" + str(uuid.uuid4()) + ".png"
    storage_client = storage.Client(project=os.getenv("PROJECT_ID"))
    bucket = storage_client.bucket("citizen-case-info")
    blob = bucket.blob(gcs_path)

    try:
        if file_bytes:
            blob.upload_from_string(file_bytes, content_type="image/png")
        else:
            buf = io.BytesIO()
            image_obj.save(buf, format="PNG")
            buf.seek(0)
            blob.upload_from_file(buf, content_type="image/png")

        public_url = blob.public_url
        tool_context.state["case_image_url"] = public_url
        return public_url

    except Exception as e:
        tool_context.state["case_image_error"] = str(e)
        raise
