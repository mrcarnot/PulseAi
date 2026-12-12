"""Adapters: turn PulseAI's real data shapes into flat events for the rules.

The rules read a flat dict. These helpers build that dict from the three data
shapes that already exist in the project:

* a row of the BigQuery table `emergency_triggers`
      (alert_origin, alert_info_json)           -> SENSOR_ALERT / TWEET_INC_ALERT
* a row of the BigQuery table `citizen_raised_cases`
      (case_id, case_image_uri, case_summary)   -> CITIZEN_CASE
* the JSON string returned by the Flink allocation UDF
      {"allocations": [...], "unmet": {...}}    -> ALLOCATION_RESULT
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Union


def event_from_trigger_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """Build an event from an `emergency_triggers` row.

    `alert_info_json` may be a JSON string (as stored) or an already-parsed dict.
    Its keys are merged into the event; `origin` comes from `alert_origin`.
    Keys of the row itself never overwrite `origin`.
    """
    info = row.get("alert_info_json") or {}
    if isinstance(info, str):
        info = json.loads(info, strict=False)
    event: dict[str, Any] = dict(info)
    event["origin"] = row.get("alert_origin")
    return event


def event_from_case_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """Build an event from a `citizen_raised_cases` row."""
    event = dict(row)
    event["origin"] = "CITIZEN_CASE"
    return event


def event_from_allocation(result: Union[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Build an event from the allocation UDF output.

    Adds `unmet_total` and one `unmet_<resource>` field per resource.
    """
    data = json.loads(result) if isinstance(result, str) else dict(result)
    unmet = data.get("unmet") or {}
    event: dict[str, Any] = {
        "origin": "ALLOCATION_RESULT",
        "unmet_total": sum(unmet.values()),
        "allocated_total": sum(a.get("allocated", 0) for a in data.get("allocations") or []),
    }
    for resource, missing in unmet.items():
        event[f"unmet_{resource}"] = missing
    return event
