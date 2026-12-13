import requests
from google.adk.tools import ToolContext
from google.cloud import bigquery


def fetch_inference_data(tool_context: ToolContext, inference_uri: str) -> dict:
    print("Fetching inference data for the uri: " + inference_uri)
    response = requests.get(inference_uri)
    print("Inference data fetch complete!")
    return response.json()


def save_data_bigquery(summary: str, overlay_image_uri:str, pre_image_uri: str, post_image_uri: str) -> dict[str, str]:
    print("Saving data to bigquery!")
    print("Data: " + summary + "\n\n" + overlay_image_uri + "\n" + pre_image_uri + "\n" + post_image_uri)

    bigquery_client = bigquery.Client()
    table_id = "pulseai-482310.PulseAIData.damage_anlaysis"

    sql = f"""
        INSERT INTO `{table_id}` (summary, overlay_image_uri, pre_image_uri, post_image_uri)
        VALUES (@summary, @overlay_image_uri, @pre_image_uri, @post_image_uri)
    """

    # 2. Define the parameters and their types
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("summary", "STRING", summary),
            bigquery.ScalarQueryParameter("overlay_image_uri", "STRING", overlay_image_uri),
            bigquery.ScalarQueryParameter("pre_image_uri", "STRING", pre_image_uri),
            bigquery.ScalarQueryParameter("post_image_uri", "STRING", post_image_uri),
        ]
    )

    # 3. Execute the query with the config
    bigquery_client.query(sql, job_config=job_config).result()

    print("Summary Saved to Bigquery!")

    return {"Success":"Saved"}
