"""The one place that knows how PulseAI connects a JSON producer to Confluent Cloud.

Used by the citizen case agent and by the two publisher scripts. It lives inside the
agent package so that it is deployed with the agents, and it imports nothing from ADK
so that the scripts can use it on their own.
"""

from confluent_kafka import SerializingProducer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.json_schema import JSONSerializer
from confluent_kafka.serialization import StringSerializer


def to_dict(obj: dict, ctx: object) -> dict:
    """JSONSerializer needs a converter; the payloads are dicts already."""
    return obj


def create_producer(
    schema: str,
    *,
    bootstrap_servers: str | None,
    api_key: str | None,
    api_secret: str | None,
    sr_url: str | None,
    sr_api_key: str | None,
    sr_api_secret: str | None,
) -> SerializingProducer:
    """A producer with string keys and JSON values that follow `schema`."""
    registry = SchemaRegistryClient({"url": sr_url, "basic.auth.user.info": f"{sr_api_key}:{sr_api_secret}"})
    return SerializingProducer({
        "bootstrap.servers": bootstrap_servers,
        "key.serializer": StringSerializer("utf_8"),
        "value.serializer": JSONSerializer(schema, registry, to_dict=to_dict),
        "security.protocol": "SASL_SSL",
        "sasl.mechanisms": "PLAIN",
        "sasl.username": api_key,
        "sasl.password": api_secret,
    })
