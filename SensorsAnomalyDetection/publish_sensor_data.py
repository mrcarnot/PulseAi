# pip install confluent-kafka
import os
import sys
import time
from pathlib import Path
from random import randrange  # noqa: F401 (used by the commented-out random data below)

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

TOPIC = "iot-sensors"

# --- JSON Schema string (should match the registered schema in SR) ---
json_schema_str = """
{
  "additionalProperties": false,
  "properties": {
    "event_location": {
      "connect.index": 2,
      "oneOf": [
        {
          "type": "null"
        },
        {
          "type": "string"
        }
      ]
    },
    "reading_value": {
      "connect.index": 0,
      "oneOf": [
        {
          "type": "null"
        },
        {
          "connect.type": "float64",
          "type": "number"
        }
      ]
    },
    "sensor_id": {
      "connect.index": 1,
      "oneOf": [
        {
          "type": "null"
        },
        {
          "type": "string"
        }
      ]
    },
    "summed_ts": {
      "connect.index": 3,
      "connect.type": "int64",
      "flink.type": "timestamp",
      "flink.version": "1",
      "type": "number"
    }
  },
  "required": [
    "summed_ts"
  ],
  "title": "Record",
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
# for i in range(11):
#   sensor_id = "sensor_" + str(23 + randrange(23,43))
#   payload = {
#       "event_location": "guatemala",
#       "reading_value": 123.8 + randrange(-2,3),
#       "sensor_id": sensor_id,
#       "summed_ts": int(time.time())
#   }

#   producer.produce(topic=TOPIC, key=sensor_id, value=payload)
#   producer.flush()
#   print("Produced:", payload)
#   time.sleep(2)

payload = {
      "event_location": "guatemala",
      "reading_value": 548.7,
      "sensor_id": "sensor_48",
      "summed_ts": int(time.time()),
  }

producer.produce(topic=TOPIC, key="sensor_48", value=payload)
producer.flush()
print("Produced:", payload)
