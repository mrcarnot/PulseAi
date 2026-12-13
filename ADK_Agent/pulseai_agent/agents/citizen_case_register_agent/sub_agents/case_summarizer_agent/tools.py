import os
import time
import uuid

from confluent_kafka import SerializingProducer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.json_schema import JSONSerializer
from confluent_kafka.serialization import StringSerializer
from google.adk.tools import ToolContext
from google.cloud import bigquery


def register_bigquery(case_id: str, case_image_uri: str, case_summary:str) -> str:
    bq_client = bigquery.Client(project=os.getenv("PROJECT_ID"))

    try:
        table_id = "ConfluentData.citizen_raised_cases"
        errors = bq_client.insert_rows_json(table_id, [{
            "case_id": case_id,
            "case_image_uri": case_image_uri,
            "case_summary": case_summary
        }])
        if errors:
            return f"BigQuery insertion errors: {str(errors)}"
        else:
            print("Successfully inserted!!")
            return case_id

    except Exception as e:  # noqa: BLE001 (tool boundary: the error is reported to the agent)
        return f"Encountered Exception while registering case!! {str(e)}"


def register_case(tool_context: ToolContext, summary: str) -> str:
    case_id = "case-" + str(uuid.uuid4())
    case_image_uri = tool_context.state["case_image_url"]
    case_summary = summary

    BOOTSTRAP_SERVERS= os.getenv("CONFLUENT_BOOTSTRAP_SERVERS",None)
    API_KEY= os.getenv("CONFLUENT_API_KEY",None)
    API_SECRET= os.getenv("CONFLUENT_API_SECRET",None)

    SR_URL= os.getenv("CONFLUENT_SR_URL",None)
    SR_API_KEY = os.getenv("CONFLUENT_SR_API_KEY",None)
    SR_API_SECRET= os.getenv("CONFLUENT_SR_API_SECRET",None)

    TOPIC = "citizen_raised_cases"

    # --- JSON Schema string (should match the registered schema in SR) ---
    json_schema_str = """
    {
        "additionalProperties": false,
        "properties": {
            "case_id": {
            "connect.index": 0,
            "oneOf": [
                {
                "type": "null"
                },
                {
                "type": "string"
                }
            ]
            },
            "case_image_uri": {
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
            "case_summary": {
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

    payload = {
      "case_id": case_id,
      "case_image_uri": case_image_uri,
      "case_summary": case_summary,
      "summed_ts": int(time.time()),
    }
    try:
        producer.produce(topic=TOPIC, key=case_id, value=payload)
        producer.flush()

        register_bigquery(case_id, case_image_uri, case_summary)
        print("Create the case!")
        return case_id
    except Exception as e:  # noqa: BLE001 (tool boundary: the error is reported to the agent)
        print("Exception is: ", e)
        return "Encountered Exception: " + str(e)
