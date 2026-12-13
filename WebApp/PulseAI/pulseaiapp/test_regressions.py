"""Regression: alert data that is valid JSON but not an object must not break the feed."""

import unittest

from pulseaiapp.triage import annotate_alert, format_alert_text


class NonObjectAlertTests(unittest.TestCase):
    def test_the_stored_text_is_shown_as_it_is(self):
        for text in ["[1]", "5", '"hello"', "null"]:
            with self.subTest(text=text):
                row = {"alert_origin": "SENSOR_ALERT", "alert_info_json": text}
                self.assertEqual(format_alert_text(row), text)
                self.assertTrue(annotate_alert(row)["alert_info_json"].startswith(text))


if __name__ == "__main__":
    unittest.main()
