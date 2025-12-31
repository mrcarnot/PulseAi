# pip install confluent-kafka
import time
import os
from confluent_kafka import SerializingProducer
from confluent_kafka.serialization import StringSerializer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.json_schema import JSONSerializer
from random import randrange
from dotenv import load_dotenv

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

# --- Schema Registry client config ---
sr_conf = {
    "url": SR_URL,
    "basic.auth.user.info": f"{SR_API_KEY}:{SR_API_SECRET}"
}
schema_registry_client = SchemaRegistryClient(sr_conf)

# --- JSONSerializer requires a to_dict callable that converts your object into dict ---
def to_dict(obj, ctx):
    # obj should already be a dict; you can add transformations/validation here
    return obj

json_serializer = JSONSerializer(json_schema_str, schema_registry_client, to_dict=to_dict)

# --- Producer config with serializers ---
producer_conf = {
    'bootstrap.servers': BOOTSTRAP_SERVERS,
    'key.serializer': StringSerializer('utf_8'),
    'value.serializer': json_serializer,
    'security.protocol': 'SASL_SSL',
    'sasl.mechanisms': 'PLAIN',
    'sasl.username': API_KEY,
    'sasl.password': API_SECRET
}

producer = SerializingProducer(producer_conf)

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