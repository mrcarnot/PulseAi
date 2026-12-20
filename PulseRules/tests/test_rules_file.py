"""Every rule in rules/pulse.rules must fire on an event meant for it and stay
silent on a close-but-different event. This is the proof that the 13 rules work.
"""

import json
import unittest
from pathlib import Path

from pulserules.adapters import (
    event_from_allocation,
    event_from_case_row,
    event_from_trigger_row,
)
from pulserules.evaluator import RuleEngine

ROOT = Path(__file__).resolve().parent.parent
ENGINE = RuleEngine.from_file(ROOT / "rules" / "pulse.rules")


def sensor(**kw):
    return {"origin": "SENSOR_ALERT", "event_location": "guatemala", **kw}


def tweet(text, analysis="VERIFIED real event"):
    return {"origin": "TWEET_INC_ALERT", "ai_analysis": analysis, "tweet_content": text}


def case(**kw):
    return {"origin": "CITIZEN_CASE", "case_summary": "help needed", **kw}


# rule name -> (event that must fire it, event that must not)
CASES = {
    "sensor_extreme": (sensor(reading_value=548.7), sensor(reading_value=499.9)),
    "sensor_elevated": (sensor(reading_value=250), sensor(reading_value=150)),
    "sensor_missing_location": (
        {"origin": "SENSOR_ALERT", "reading_value": 100},
        sensor(reading_value=100),
    ),
    "tweet_building_collapse": (
        tweet("The facade collapsed, send help"), tweet("Nice weather today")),
    "tweet_fire": (tweet("Smoke and flames downtown"), tweet("Nice weather today")),
    "tweet_medical": (tweet("Two people are bleeding"), tweet("Nice weather today")),
    "tweet_flood": (tweet("Streets are submerged"), tweet("Nice weather today")),
    "tweet_verified_tag": (tweet("x"), tweet("x", analysis="IGNORE")),
    "tweet_unverified_guard": (tweet("x", analysis="IGNORE"), tweet("x")),
    "case_life_threat": (
        case(case_summary="He is not breathing"), case(case_summary="Broken window")),
    "case_has_photo": (case(case_image_uri="gs://b/p.png"), case()),
    "case_mass_casualty": (case(injured=4, trapped=2), case(injured=2, trapped=2)),
    "allocation_shortfall": (
        {"origin": "ALLOCATION_RESULT", "unmet_total": 2},
        {"origin": "ALLOCATION_RESULT", "unmet_total": 0},
    ),
}


class RulesFileTests(unittest.TestCase):
    def test_there_are_at_least_ten_rules_and_each_has_a_test_case(self):
        self.assertGreaterEqual(len(ENGINE.rule_names), 10)
        self.assertEqual(set(ENGINE.rule_names), set(CASES))

    def test_each_rule_fires_on_its_event_and_not_on_the_near_miss(self):
        for name, (should_fire, should_not) in CASES.items():
            with self.subTest(rule=name):
                self.assertIn(name, ENGINE.decide(should_fire).fired)
                self.assertNotIn(name, ENGINE.decide(should_not).fired)

    def test_no_rule_reports_an_error_on_any_test_event(self):
        for name, (a, b) in CASES.items():
            for event in (a, b):
                self.assertEqual(ENGINE.decide(event).errors, (), msg=name)

    # --- whole-decision scenarios -------------------------------------
    def test_extreme_sensor_reading_is_critical(self):
        d = ENGINE.decide(sensor(reading_value=548.7))
        self.assertEqual(d.level, "CRITICAL")
        self.assertEqual(
            [str(a) for a in d.actions],
            ["escalate('CRITICAL')", "notify('responders')", "request('damage_analysis')"],
        )

    def test_unverified_tweet_is_ignored(self):
        d = ENGINE.decide(tweet("This traffic is a disaster", analysis="IGNORE"))
        self.assertTrue(d.ignored)
        self.assertIsNone(d.level)

    def test_collapse_and_fire_tweet_merges_fire_truck_dispatch(self):
        d = ENGINE.decide(tweet("Building collapsed and is on fire"))
        trucks = [a for a in d.actions if a.name == "dispatch" and a.args[0] == "fire_trucks"]
        self.assertEqual([a.args[1] for a in trucks], [2])  # max(1, 2), once

    def test_mass_casualty_uses_arithmetic_for_the_counts(self):
        d = ENGINE.decide(case(injured=7, trapped=3))
        dispatched = {a.args[0]: a.args[1] for a in d.actions if a.name == "dispatch"}
        self.assertEqual(dispatched, {"ambulances": 5, "doctors": 3})  # ceil(10/2), ceil(10/4)
        self.assertEqual(d.level, "CRITICAL")

    def test_example_events_file_runs_without_errors(self):
        events = json.loads((ROOT / "examples" / "events.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(events), 8)
        for event in events:
            self.assertEqual(ENGINE.decide(event).errors, (), msg=event["id"])


class AdapterTests(unittest.TestCase):
    def test_trigger_row_with_sensor_json_string(self):
        row = {
            "alert_origin": "SENSOR_ALERT",
            "alert_info_json": '{"reading_value": 548.7, "event_location": "guatemala"}',
        }
        event = event_from_trigger_row(row)
        self.assertEqual(event["origin"], "SENSOR_ALERT")
        self.assertEqual(ENGINE.decide(event).level, "CRITICAL")

    def test_trigger_row_with_tweet_json_dict(self):
        row = {
            "alert_origin": "TWEET_INC_ALERT",
            "alert_info_json": {"ai_analysis": "VERIFIED fire", "tweet_content": "Smoke and fire"},
        }
        self.assertIn("tweet_fire", ENGINE.decide(event_from_trigger_row(row)).fired)

    def test_case_row(self):
        row = {"case_id": "c1", "case_image_uri": "gs://b/p.png", "case_summary": "x"}
        self.assertIn("case_has_photo", ENGINE.decide(event_from_case_row(row)).fired)

    def test_allocation_output_from_the_udf(self):
        udf_output = json.dumps(
            {
                "allocations": [{"resource": "doctors", "allocated": 2}],
                "unmet": {"ambulances": 3, "nurses": 1},
            }
        )
        event = event_from_allocation(udf_output)
        self.assertEqual((event["unmet_total"], event["unmet_ambulances"]), (4, 3))
        self.assertIn("allocation_shortfall", ENGINE.decide(event).fired)

    def test_fully_allocated_result_is_quiet(self):
        event = event_from_allocation({"allocations": [], "unmet": {}})
        self.assertEqual(ENGINE.decide(event).fired, ())


if __name__ == "__main__":
    unittest.main()
