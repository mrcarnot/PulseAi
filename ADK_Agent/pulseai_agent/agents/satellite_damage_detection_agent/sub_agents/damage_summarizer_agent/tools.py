from google.adk.tools import ToolContext
import requests
from google.cloud import bigquery

def fetch_inference_data(tool_context: ToolContext, inference_uri: str):
    response = requests.get(inference_uri)
    return response.json()


def save_data_bigquery(summary: str, overlay_image_uri:str, pre_image_uri: str, post_image_uri: str):

    bigquery_client = bigquery.Client()
    bigquery_client.query(f'''
            INSERT INTO `pulseai-482310.PulseAIData.damage_anlaysis` (summary, overlay_image_uri, pre_image_uri, post_image_uri)
            VALUES ({summary},{overlay_image_uri},{pre_image_uri},{post_image_uri});
    ''')

    return {"Success":"Saved"}