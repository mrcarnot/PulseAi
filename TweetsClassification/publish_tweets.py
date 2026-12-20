# pip install confluent-kafka
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# the shared producer setup lives in the agent package (see its docstring)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ADK_Agent" / "pulseai_agent"))
from kafka_producer import create_producer, to_dict  # noqa: E402, F401

load_dotenv()


# --- Config (replace with your Confluent Cloud values) ---
BOOTSTRAP_SERVERS= os.getenv("BOOTSTRAP_SERVERS",None)
API_KEY= os.getenv("API_KEY",None)
API_SECRET= os.getenv("API_SECRET",None)

SR_URL= os.getenv("SR_URL",None)
SR_API_KEY = os.getenv("SR_API_KEY",None)
SR_API_SECRET= os.getenv("SR_API_SECRET",None)

TOPIC = "raw-tweets"

# --- JSON Schema string (should match the registered schema in SR) ---
json_schema_str = """
{
  "$id": "http://pulse.ai/rawtweets.schema.json",
  "$schema": "http://json-schema.org/draft-08/schema#",
  "additionalProperties": false,
  "description": "Schema for raw tweets.",
  "properties": {
    "tweet_content": {
      "description": "The raw tweet content",
      "type": "string"
    }
  },
  "title": "RawTweetRecord",
  "type": "object"
}
"""

producer = create_producer(
    json_schema_str,
    bootstrap_servers=BOOTSTRAP_SERVERS,
    api_key=API_KEY,
    api_secret=API_SECRET,
    sr_url=SR_URL,
    sr_api_key=SR_API_KEY,
    sr_api_secret=SR_API_SECRET,
)

# --- Produce a message (value is a Python dict) ---
payload = {
    "tweet_content": "Did anyone else just feel that massive jolt? I’m standing outside the Westview Apartment in Guatemala and a portion of the brick facade has completely collapsed onto the sidewalk. I can hear people yelling inside the lobby but the front entrance is blocked by debris. Looks like need a rescue crew here immediately."  # noqa: E501 (sample data)
}

producer.produce(topic=TOPIC, key="tweet_76", value=payload)
producer.flush()
print("Produced:", payload)
