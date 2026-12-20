"""What the agent tools do, with the cloud libraries replaced by stand-ins.

Written before the static checking cleanup, to show that it changed no behaviour.
Run from ADK_Agent: python -m unittest discover -s tests -t .
"""

import sys
import unittest
from unittest import mock

LIBRARIES = [
    "google", "google.adk", "google.adk.agents", "google.adk.agents.llm_agent", "google.adk.tools",
    "google.cloud", "google.cloud.bigquery", "google.cloud.storage", "google.cloud.vision",
    "google.cloud.run_v2", "PIL", "requests", "confluent_kafka", "confluent_kafka.serialization",
    "confluent_kafka.schema_registry", "confluent_kafka.schema_registry.json_schema",
]
FAKES = {name: mock.MagicMock() for name in LIBRARIES}

with mock.patch.dict(sys.modules, FAKES):
    from pulseai_agent.agents.citizen_case_register_agent.sub_agents.case_summarizer_agent import tools as case
    from pulseai_agent.agents.citizen_case_register_agent.sub_agents.info_collector_agent import tools as info
    from pulseai_agent.agents.satellite_damage_detection_agent.sub_agents.damage_detection_agent import tools as job
    from pulseai_agent.agents.satellite_damage_detection_agent.sub_agents.damage_summarizer_agent import tools as save


def context(*datas):
    parts = [mock.Mock(inline_data=mock.Mock(data=data)) for data in datas]
    return mock.Mock(state={}, user_content=mock.Mock(parts=parts))


@mock.patch("builtins.print")
class ToolTests(unittest.TestCase):
    def test_case_image_is_uploaded_and_remembered(self, _):
        ctx = context(b"image-bytes")
        blob = info.storage.Client.return_value.bucket.return_value.blob.return_value
        blob.public_url = "https://example/case.png"
        self.assertEqual(info.upload_to_gcs(ctx), "https://example/case.png")
        self.assertEqual(ctx.state["case_image_url"], "https://example/case.png")
        blob.upload_from_string.assert_called_with(b"image-bytes", content_type="image/png")

    def test_no_image_means_nothing_is_uploaded(self, _):
        FAKES["PIL"].Image.open.side_effect = OSError("empty")
        try:
            for ctx in (context(), context(b""), context(None)):
                self.assertIsNone(info.upload_to_gcs(ctx))
        finally:
            FAKES["PIL"].Image.open.side_effect = None

    def test_damage_job_returns_the_result_links(self, _):
        result = job.submit_cloud_run_job("gs://pre", "gs://post")
        self.assertEqual(
            sorted(result), ["Inference Data", "Overlay Image", "Post Image Url", "Pre Image Url"])
        self.assertTrue(result["Overlay Image"].endswith("overlay_final.png"))
        client = job.run_v2.JobsClient.return_value
        client.run_job.return_value.result.assert_called()

    def test_damage_summary_waits_for_the_insert(self, _):
        self.assertEqual(save.save_data_bigquery("s", "o", "a", "b"), {"Success": "Saved"})
        save.bigquery.Client.return_value.query.return_value.result.assert_called()  # type: ignore[attr-defined]

    def test_case_is_reported_back_when_publishing_fails(self, _):
        ctx = context()
        ctx.state["case_image_url"] = "u"
        producer = FAKES["confluent_kafka"].SerializingProducer.return_value
        producer.produce.side_effect = RuntimeError("broker down")
        try:
            self.assertEqual(case.register_case(ctx, "summary"), "Encountered Exception: broker down")
        finally:
            producer.produce.side_effect = None


if __name__ == "__main__":
    unittest.main()
