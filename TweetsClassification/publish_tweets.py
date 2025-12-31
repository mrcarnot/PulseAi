# pip install confluent-kafka
import os
from confluent_kafka import SerializingProducer
from confluent_kafka.serialization import StringSerializer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.json_schema import JSONSerializer
from dotenv import load_dotenv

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
payload = {
    "tweet_content": "Did anyone else just feel that massive jolt? I’m standing outside the Westview Apartment in Guatemala and a portion of the brick facade has completely collapsed onto the sidewalk. I can hear people yelling inside the lobby but the front entrance is blocked by debris. Looks like need a rescue crew here immediately."
}

producer.produce(topic=TOPIC, key="tweet_76", value=payload)
producer.flush()
print("Produced:", payload)