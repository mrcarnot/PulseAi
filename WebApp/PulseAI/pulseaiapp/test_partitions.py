"""Partition tests for triage.py, derived from docs/specs/webapp.md."""

import json
import unittest

from pulseaiapp import triage
from pulseaiapp.triage import Triage, annotate_alert, annotate_case, format_alert_text


def row(info, origin="SENSOR_ALERT"):
    """An emergency_triggers row; `info` is used as is when it is already text."""
    text = info if isinstance(info, str) else json.dumps(info)
    return {"alert_origin": origin, "alert_info_json": text}


class FormatAlertTextPartitions(unittest.TestCase):
    def test_sensor_row(self):
        text = format_alert_text(row({"event_location": "quetta", "reading_value": 5}))
        self.assertIn("Sensor Location: quetta", text)
        self.assertIn("Reading: 5", text)

    def test_tweet_row_with_either_text_field(self):
        for field in ["tweet_content", "original_tweet"]:
            with self.subTest(field=field):
                text = format_alert_text(row({"ai_analysis": "VERIFIED", field: "help"}, "TWEET_INC_ALERT"))
                self.assertIn("Origin Tweet: help", text)

    def test_missing_fields_are_left_blank(self):
        self.assertRegex(format_alert_text(row({})), r"Sensor Location:\s+\n")

    def test_text_that_is_not_json_is_returned_unchanged(self):
        self.assertEqual(format_alert_text(row("broken {")), "broken {")

    def test_absent_value_gives_empty_text(self):
        self.assertEqual(format_alert_text({"alert_origin": "SENSOR_ALERT"}), "")


class SummaryPartitions(unittest.TestCase):
    @staticmethod
    def triage_with(level=None, actions=(), ignored=False):
        return Triage(level=level, actions=actions, tags=(), fired=(), ignored=ignored, errors=())

    def test_each_kind_of_result(self):
        for result, expected in [
            (self.triage_with(ignored=True), "IGNORED | no response needed"),
            (self.triage_with(), "NO LEVEL"),
            (self.triage_with("HIGH"), "HIGH"),
            (self.triage_with("HIGH", ("a()", "b()")), "HIGH | a(); b()"),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(result.summary(), expected)


class AnnotatePartitions(unittest.TestCase):
    def test_input_rows_are_not_changed(self):
        alert, case = row({"reading_value": 900}), {"case_summary": "trapped"}
        before = (dict(alert), dict(case))
        annotate_alert(alert)
        annotate_case(case)
        self.assertEqual((alert, case), before)

    def test_no_engine_means_no_triage(self):
        self.assertIsNone(triage.triage_event({}, engine=BrokenEngine()))


class BrokenEngine:
    def decide(self, event):
        raise RuntimeError("cannot decide")


if __name__ == "__main__":
    unittest.main()
