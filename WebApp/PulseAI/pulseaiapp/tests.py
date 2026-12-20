"""Tests for the PulseRules wiring (pulseaiapp/triage.py).

They use plain unittest classes and need neither BigQuery nor a database, so
they run with `python -m unittest pulseaiapp.tests` from WebApp/PulseAI as
well as with `python manage.py test`.
"""
# In a test, using a result that turned out to be None should simply fail the test.
# mypy: disable-error-code="union-attr"

import json
import unittest

from pulseaiapp import triage
from pulseaiapp.triage import (
    annotate_alert,
    annotate_case,
    find_rules_dir,
    format_alert_text,
    get_engine,
    triage_case_row,
    triage_trigger_row,
)


def sensor_row(value, location="guatemala"):
    info = {"reading_value": value}
    if location is not None:
        info["event_location"] = location
    return {"alert_origin": "SENSOR_ALERT", "alert_info_json": json.dumps(info)}


def tweet_row(analysis, text, key="tweet_content"):
    info = {"ai_analysis": analysis, key: text}
    return {"alert_origin": "TWEET_INC_ALERT", "alert_info_json": json.dumps(info)}


class EngineLoadingTest(unittest.TestCase):
    def test_rules_folder_is_found(self):
        self.assertIsNotNone(find_rules_dir())

    def test_explicit_wrong_folder_is_not_found(self):
        self.assertIsNone(find_rules_dir("/no/such/folder"))

    def test_engine_loads_all_rules(self):
        engine = get_engine()
        self.assertIsNotNone(engine)
        self.assertGreaterEqual(len(engine.rule_names), 10)

    def test_missing_rules_disable_triage_without_error(self):
        get_engine.cache_clear()
        try:
            self.assertIsNone(get_engine("/no/such/folder"))
        finally:
            get_engine.cache_clear()


class SensorTriageTest(unittest.TestCase):
    def test_extreme_reading_is_critical(self):
        t = triage_trigger_row(sensor_row(548.7))
        self.assertEqual(t.level, "CRITICAL")
        self.assertIn("request('damage_analysis')", t.actions)
        self.assertIn("sensor_extreme", t.fired)

    def test_elevated_reading_is_high(self):
        self.assertEqual(triage_trigger_row(sensor_row(260.2)).level, "HIGH")

    def test_normal_reading_has_no_level(self):
        t = triage_trigger_row(sensor_row(124))
        self.assertIsNone(t.level)
        self.assertEqual(t.fired, ())

    def test_boundaries(self):
        self.assertEqual(triage_trigger_row(sensor_row(500)).level, "CRITICAL")
        self.assertEqual(triage_trigger_row(sensor_row(499.99)).level, "HIGH")
        self.assertEqual(triage_trigger_row(sensor_row(200)).level, "HIGH")
        self.assertIsNone(triage_trigger_row(sensor_row(199.99)).level)

    def test_missing_location_adds_a_tag(self):
        t = triage_trigger_row(sensor_row(260, location=None))
        self.assertIn("needs_location_review", t.tags)


class TweetTriageTest(unittest.TestCase):
    def test_verified_collapse_dispatches_help(self):
        t = triage_trigger_row(
            tweet_row("VERIFIED collapse", "Building collapsed, people trapped"))
        self.assertEqual(t.level, "HIGH")
        self.assertIn("dispatch('ambulances', 2)", t.actions)
        self.assertIn("ai_verified", t.tags)

    def test_unverified_tweet_is_ignored(self):
        t = triage_trigger_row(tweet_row("IGNORE", "traffic is a disaster"))
        self.assertTrue(t.ignored)
        self.assertIsNone(t.level)

    def test_flood_is_medium(self):
        t = triage_trigger_row(tweet_row("VERIFIED flood", "streets are flooded"))
        self.assertEqual(t.level, "MEDIUM")


class MalformedRowTest(unittest.TestCase):
    def test_bad_json_gives_none_not_an_exception(self):
        row = {"alert_origin": "SENSOR_ALERT", "alert_info_json": "{not json"}
        self.assertIsNone(triage_trigger_row(row))

    def test_missing_json_column_is_an_empty_event(self):
        # No payload means no location: the rules flag it for review.
        t = triage_trigger_row({"alert_origin": "SENSOR_ALERT"})
        self.assertIn("needs_location_review", t.tags)

    def test_wrong_type_in_one_rule_is_reported_not_raised(self):
        t = triage_trigger_row(sensor_row("a lot"))
        self.assertIsNotNone(t)
        self.assertTrue(t.errors)


class CaseTriageTest(unittest.TestCase):
    def test_life_threat_is_critical(self):
        t = triage_case_row({
            "case_id": "c1", "case_image_uri": None,
            "case_summary": "Man unconscious and not breathing."})
        self.assertEqual(t.level, "CRITICAL")

    def test_photo_requests_human_detection(self):
        t = triage_case_row({
            "case_id": "c2", "case_image_uri": "https://x/y.png",
            "case_summary": "Flooded street."})
        self.assertIn("request('human_detection')", t.actions)

    def test_plain_case_fires_nothing(self):
        t = triage_case_row({"case_id": "c3", "case_image_uri": None,
                             "case_summary": "Power cut in my street."})
        self.assertEqual(t.fired, ())


class AnnotationTest(unittest.TestCase):
    def test_alert_text_keeps_original_format_and_adds_triage(self):
        out = annotate_alert(sensor_row(548.7))
        self.assertIn("Sensor Location: guatemala", out["alert_info_json"])
        self.assertIn("PulseRules triage: CRITICAL", out["alert_info_json"])
        self.assertEqual(out["triage"].level, "CRITICAL")

    def test_input_row_is_not_modified(self):
        row = sensor_row(548.7)
        before = dict(row)
        annotate_alert(row)
        self.assertEqual(row, before)

    def test_tweet_text_accepts_both_key_names(self):
        for key in ("tweet_content", "original_tweet"):
            text = format_alert_text(tweet_row("VERIFIED fire", "Smoke!", key))
            self.assertIn("Origin Tweet: Smoke!", text)

    def test_unparsable_alert_still_displays(self):
        row = {"alert_origin": "SENSOR_ALERT", "alert_info_json": "oops"}
        out = annotate_alert(row)
        self.assertIn("oops", out["alert_info_json"])
        self.assertIsNone(out["triage"])

    def test_case_annotation(self):
        out = annotate_case({"case_id": "c", "case_image_uri": None,
                             "case_summary": "not breathing"})
        self.assertEqual(out["triage"].level, "CRITICAL")


class SummaryTest(unittest.TestCase):
    def test_summary_text(self):
        t = triage.Triage("HIGH", ("notify('operators')",), (), ("r",), False, ())
        self.assertEqual(t.summary(), "HIGH | notify('operators')")
        ignored = triage.Triage(None, (), (), ("r",), True, ())
        self.assertTrue(ignored.summary().startswith("IGNORED"))


if __name__ == "__main__":
    unittest.main()
