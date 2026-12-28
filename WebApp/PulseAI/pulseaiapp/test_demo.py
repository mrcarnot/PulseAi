"""The local demo works, and the normal site never uses it."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from pulseaiapp.demo import DemoClient
from pulseaiapp.triage import annotate_alert, annotate_case

PROJECT = Path(__file__).resolve().parent.parent


class DemoDataTests(unittest.TestCase):
    def test_the_rules_give_the_sample_alerts_different_levels(self):
        rows = DemoClient().query("select * from emergency_triggers").result()
        levels = [annotate_alert(row)["triage"].level for row in rows]
        self.assertEqual(levels, ["CRITICAL", "HIGH", "HIGH", "HIGH", "MEDIUM", "HIGH"])

    def test_alerts_are_newest_first_and_have_no_rule_errors(self):
        rows = DemoClient().query("select * from emergency_triggers").result()
        times = [row["summed_ts"] for row in rows]
        self.assertEqual(times, sorted(times, reverse=True))
        self.assertTrue(all(annotate_alert(row)["triage"].errors == () for row in rows))
        self.assertTrue(all(isinstance(json.loads(row["alert_info_json"]), dict) for row in rows))

    def test_cases_cover_critical_and_no_level(self):
        rows = DemoClient().query("select * from citizen_raised_cases").result()
        self.assertEqual([annotate_case(row)["triage"].level for row in rows], ["CRITICAL", None, None])

    def test_changing_a_returned_row_does_not_change_the_sample(self):
        DemoClient().query("citizen_raised_cases").result()[0]["case_id"] = "changed"
        self.assertEqual(DemoClient().query("citizen_raised_cases").result()[0]["case_id"], "case-demo-001")

    def test_unknown_query_is_an_error(self):
        with self.assertRaises(ValueError):
            DemoClient().query("select * from somewhere_else")


class DemoSiteTests(unittest.TestCase):
    def test_every_page_loads_with_sample_data(self):
        result = subprocess.run([sys.executable, "run_demo.py", "--check"], cwd=PROJECT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_public_copy_stores_no_visitor_data(self):
        code = (
            "from run_demo import prepare; prepare()\n"
            "from django.contrib.auth.models import User\n"
            "from django.test import Client\n"
            "c = Client(headers={'host': 'x.vercel.app'})\n"
            "form = {'fullname': 'x', 'email': 'visitor@example.com', 'password': 'p'}\n"
            "assert c.post('/signup/', form, secure=True).status_code == 302\n"
            "assert not User.objects.filter(username='visitor').exists()\n"
            "assert c.get('/admin/', secure=True).url == '/login/'\n"
        )
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, "DJANGO_SETTINGS_MODULE": "PulseAI.settings_hosted", "DJANGO_SECRET_KEY": "test-only",
                   "TEMP": folder, "TMP": folder, "TMPDIR": folder}
            result = subprocess.run([sys.executable, "-c", code], cwd=PROJECT, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_normal_settings_do_not_turn_the_demo_on(self):
        text = (PROJECT / "PulseAI" / "settings.py").read_text(encoding="utf-8")
        self.assertNotIn("DEMO", text)


if __name__ == "__main__":
    unittest.main()
