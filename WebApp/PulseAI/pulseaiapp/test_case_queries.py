"""The Cases page looks up each case's analysis by that case's id."""

import os
import unittest
from unittest import mock

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "PulseAI.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
django.setup()

with mock.patch("google.cloud.bigquery.Client"):
    from pulseaiapp import views


def database_holding(case_id):
    """A stand-in that finds the analysis only if it is asked about `case_id`."""
    def query(sql, job_config=None):
        asked = sql + "".join(str(p.value) for p in (job_config.query_parameters if job_config else []))
        rows = [{"case_analysis": "send help"}] if case_id in asked else []
        return mock.Mock(**{"result.return_value": rows})
    return mock.Mock(query=mock.Mock(side_effect=query))


class CaseQueryTests(unittest.TestCase):
    def test_the_analysis_of_this_case_is_found(self):
        with mock.patch.object(views, "bigquery_client", database_holding("case-123")):
            case = views._with_analysis({"case_id": "case-123", "case_summary": "s"})
        self.assertEqual(case["analysis"], "send help")

    def test_a_hostile_case_id_never_becomes_part_of_the_sql(self):
        hostile = 'x" OR "1"="1'
        client = database_holding(hostile)
        with mock.patch.object(views, "bigquery_client", client):
            views._with_analysis({"case_id": hostile, "case_summary": "s"})
        self.assertNotIn(hostile, client.query.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
