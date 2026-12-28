"""Demo mode: sample rows in place of BigQuery. Everything after the query is the real code.

The rows have the shape the Flink jobs and agents write, so views.py, triage.py and PulseRules run
unchanged. The triage levels on the pages are computed by the rules, not stored here. The analysis
and damage reports are sample text: in the live system AI agents write them.
"""

from __future__ import annotations

import json
import time
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.urls import reverse

_HOUR_MS = 3_600_000
_IMAGES = "/static/pulseaiapp/demo/"
_SAMPLE = "> Sample report for the demo. In the live system an AI agent writes this.\n\n"

# (hours ago, origin, payload), newest first
_ALERTS: list[tuple[int, str, dict[str, Any]]] = [
    (1, "SENSOR_ALERT", {"reading_value": 548.7, "event_location": "guatemala"}),
    (2, "TWEET_INC_ALERT", {
        "ai_analysis": "VERIFIED apartment facade collapsed, people trapped inside the lobby",
        "tweet_content": "Part of the Westview Apartment facade has collapsed onto the sidewalk and people are "
                         "trapped in the lobby. Need a rescue crew now."}),
    (5, "TWEET_INC_ALERT", {
        "ai_analysis": "VERIFIED fire at central market, several people injured",
        "tweet_content": "Smoke everywhere at the central market, the fire is spreading and people are injured."}),
    (9, "SENSOR_ALERT", {"reading_value": 260.2, "event_location": None}),
    (26, "TWEET_INC_ALERT", {
        "ai_analysis": "VERIFIED river flooding residential streets",
        "tweet_content": "Streets near the river are submerged and the water level is still rising."}),
    (30, "SENSOR_ALERT", {"reading_value": 310.0, "event_location": "antigua"}),
]

_CASES: list[dict[str, Any]] = [
    {"case_id": "case-demo-001", "case_image_uri": _IMAGES + "case.svg",
     "case_summary": "Guatemala City: ceiling fell in an apartment. One person is unconscious and two are trapped. "
                     "No fire."},
    {"case_id": "case-demo-002", "case_image_uri": _IMAGES + "case.svg",
     "case_summary": "Antigua: street is flooded and cars are stuck. Nobody is hurt."},
    {"case_id": "case-demo-003", "case_image_uri": None,
     "case_summary": "Mixco: power cut in the whole street since the morning."},
]

_ANALYSES = {
    "case-demo-001": _SAMPLE + """## Situation
Building collapse in Guatemala City. 1 person unconscious, 2 trapped, no fire.

## Ground Intelligence
- Tweet alert: "VERIFIED apartment facade collapsed, people trapped inside the lobby"
- Sensor reading (Disaster Severity Index): 548.7

## Allocation (nearest first)
| Resource | Needed | Sent | From | Distance | Still missing |
|---|---|---|---|---|---|
| Ambulances | 3 | 2 | Station A | 1.2 km | |
| | | 1 | Station B | 4.0 km | 0 |
| Doctors | 2 | 1 | Clinic C | 2.1 km | 1 |
""",
}

_DAMAGE: list[dict[str, Any]] = [
    {"pre_image_uri": _IMAGES + "before.svg", "post_image_uri": _IMAGES + "after.svg",
     "overlay_image_uri": _IMAGES + "overlay.svg",
     "summary": _SAMPLE + """## Damage summary
| Level | Buildings | Colour |
|---|---|---|
| No damage | 2 | Green |
| Minor damage | 1 | Blue |
| Major damage | 1 | Orange |
| Destroyed | 2 | Red |
"""},
]


class _Job:
    """Stands in for a BigQuery query job."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows

    def result(self) -> list[dict[str, Any]]:
        return self._rows


class DemoClient:
    """Stands in for bigquery.Client. Answers only the queries that views.py makes."""

    def query(self, sql: str, job_config: Any = None) -> _Job:
        """Effects: returns fresh rows for the table named in `sql`. Raises ValueError for any other table."""
        if "emergency_triggers" in sql:
            now = int(time.time() * 1000)
            return _Job([
                {"alert_origin": origin, "alert_info_json": json.dumps(info), "summed_ts": now - hours * _HOUR_MS}
                for hours, origin, info in _ALERTS
            ])
        if "citizen_raised_cases" in sql:
            return _Job([dict(case) for case in _CASES])
        if "final_case_analysis_data" in sql:
            analysis = _ANALYSES.get(job_config.query_parameters[0].value)
            return _Job([{"case_analysis": analysis}] if analysis else [])
        if "damage_anlaysis" in sql:  # spelled like the real table
            return _Job([dict(row) for row in _DAMAGE])
        raise ValueError(f"the demo has no data for this query: {sql.strip()}")


_BANNER = (
    '<div style="position:fixed;bottom:0;left:0;right:0;z-index:9999;padding:8px;text-align:center;'
    'background:#7a1f1f;color:#fff;font:14px sans-serif">DEMO: sample data, not real events. '
    "Triage levels are computed live by PulseRules. Log in with demo / demo-pass.</div></body>"
)


# A public demo must not collect visitors' names, emails or passwords.
_CLOSED_WHEN_PUBLIC = ("/signup", "/admin")


class DemoMiddleware:
    """Labels every page as a demo, and keeps users away from the chat, which needs the cloud agents."""

    def __init__(self, get_response: Any) -> None:
        self.get_response = get_response

    def __call__(self, request: Any) -> Any:
        if request.path == reverse("chat") and request.user.is_authenticated:
            messages.warning(request, "The AI chat needs the cloud agents, so it is switched off in this demo.")
            return HttpResponseRedirect(reverse("mainpage"))
        if getattr(settings, "DEMO_HOSTED", False) and request.path.startswith(_CLOSED_WHEN_PUBLIC):
            messages.warning(request, "This is a public demo: use the demo account shown below.")
            return HttpResponseRedirect(reverse("login"))
        response = self.get_response(request)
        if response.get("Content-Type", "").startswith("text/html") and not response.streaming:
            head, end, tail = response.content.rpartition(b"</body>")
            if end:
                response.content = head + _BANNER.encode() + tail
        return response
