"""to_dict tests. Kafka is replaced by stand-ins, so nothing is sent anywhere.

The script publishes a message as soon as it runs, so the tests run it with the
stand-ins installed. Run from SensorsAnomalyDetection/:  python -m unittest discover -s tests -t .
"""

import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "publish_sensor_data.py"
FAKED = [
    "confluent_kafka", "confluent_kafka.serialization", "confluent_kafka.schema_registry",
    "confluent_kafka.schema_registry.json_schema", "dotenv",
]


def run_script():
    """Run the script with fake modules. Returns its globals and the fake modules."""
    fakes = {name: mock.MagicMock() for name in FAKED}
    with mock.patch.dict(sys.modules, fakes), mock.patch("builtins.print"):
        return runpy.run_path(str(SCRIPT)), fakes


class ToDictTests(unittest.TestCase):
    def setUp(self):
        self.script, self.fakes = run_script()

    def test_returns_the_same_object_unchanged(self):
        to_dict = self.script["to_dict"]
        for payload in [{}, {"a": None}, {"a": "text", "b": 1.5}]:
            with self.subTest(payload=payload):
                before = dict(payload)
                self.assertIs(to_dict(payload, None), payload)
                self.assertEqual(payload, before)

    def test_one_message_is_published_to_the_topic(self):
        producer = self.fakes["confluent_kafka"].SerializingProducer.return_value
        producer.produce.assert_called_once()
        self.assertEqual(producer.produce.call_args.kwargs["topic"], self.script["TOPIC"])
        producer.flush.assert_called_once()


if __name__ == "__main__":
    unittest.main()
