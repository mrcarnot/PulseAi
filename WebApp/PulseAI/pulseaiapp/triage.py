"""Glue between the Django views and the PulseRules little language.

The views fetch rows from BigQuery. This module turns a row into a PulseRules
event, runs the rule engine and returns a small immutable `Triage` result that
the templates can show. It imports nothing from Django, so it can be tested
without a database or BigQuery.

Failure policy: triage is advice shown next to the data, never a reason to
break a page. If the rules file is missing or invalid, or one row cannot be
evaluated, the row gets `triage = None` and the problem is logged.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Optional

logger = logging.getLogger(__name__)

_HERE = Path(__file__).resolve()
# Candidate locations of the PulseRules project folder: next to WebApp in the
# repository (development) or inside the container image (see Dockerfile). Every
# ancestor folder is tried, nearest first.
_CANDIDATES = tuple(parent / "PulseRules" for parent in _HERE.parents[1:])


@dataclass(frozen=True)
class Triage:
    """What the rules decided for one row."""

    level: Optional[str]
    actions: tuple[str, ...]
    tags: tuple[str, ...]
    fired: tuple[str, ...]
    ignored: bool
    errors: tuple[str, ...]

    def summary(self) -> str:
        """One short line for display, e.g. `HIGH | dispatch(ambulances, 2); ...`."""
        if self.ignored:
            return "IGNORED | no response needed"
        head = self.level or "NO LEVEL"
        return head + (" | " + "; ".join(self.actions) if self.actions else "")


def find_rules_dir(explicit: Optional[str] = None) -> Optional[Path]:
    """Return the PulseRules folder (contains pulserules/ and rules/), if any."""
    configured = explicit or os.environ.get("PULSERULES_DIR")
    candidates = [Path(configured)] if configured else list(_CANDIDATES)
    for path in candidates:
        if (path / "pulserules").is_dir() and (path / "rules" / "pulse.rules").is_file():
            return path
    return None


@lru_cache(maxsize=1)
def get_engine(rules_dir: Optional[str] = None) -> Any:
    """Build the rule engine once. Returns None when it cannot be built."""
    root = find_rules_dir(rules_dir)
    if root is None:
        logger.warning("PulseRules folder not found; triage is disabled")
        return None
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from pulserules import RuleEngine
        return RuleEngine.from_file(root / "rules" / "pulse.rules")
    except Exception:  # noqa: BLE001 - any failure must disable triage, not the site
        logger.exception("could not load PulseRules; triage is disabled")
        return None


def _to_triage(decision: Any) -> Triage:
    actions = tuple(str(a) for a in decision.actions if a.name != "tag")
    tags = tuple(a.args[0] for a in decision.actions if a.name == "tag")
    return Triage(
        level=decision.level,
        actions=actions,
        tags=tags,
        fired=decision.fired,
        ignored=decision.ignored,
        errors=tuple(f"{rule}: {msg}" for rule, msg in decision.errors),
    )


def triage_event(event: Mapping[str, Any], engine: Any = None) -> Optional[Triage]:
    """Run the rules on a ready-made event dict."""
    engine = engine if engine is not None else get_engine()
    if engine is None:
        return None
    try:
        return _to_triage(engine.decide(event))
    except Exception:  # noqa: BLE001
        logger.exception("triage failed for one event")
        return None


def triage_trigger_row(row: Mapping[str, Any], engine: Any = None) -> Optional[Triage]:
    """Triage a row of `emergency_triggers` (sensor or tweet alert)."""
    engine = engine if engine is not None else get_engine()
    if engine is None:
        return None
    try:
        from pulserules import event_from_trigger_row
        return triage_event(event_from_trigger_row(row), engine)
    except Exception:  # noqa: BLE001 - e.g. malformed alert_info_json
        logger.exception("could not build an event from a trigger row")
        return None


def triage_case_row(row: Mapping[str, Any], engine: Any = None) -> Optional[Triage]:
    """Triage a row of `citizen_raised_cases`."""
    engine = engine if engine is not None else get_engine()
    if engine is None:
        return None
    try:
        from pulserules import event_from_case_row
        return triage_event(event_from_case_row(row), engine)
    except Exception:  # noqa: BLE001
        logger.exception("could not build an event from a case row")
        return None


def format_alert_text(row: Mapping[str, Any]) -> str:
    """Human-readable text for an alert row (moved here from the view).

    Tweets are stored by the Flink job under `tweet_content`; older rows and
    the original view used `original_tweet`, so both are accepted.
    """
    try:
        info = json.loads(row["alert_info_json"], strict=False)
    except (TypeError, ValueError, KeyError):
        return str(row.get("alert_info_json", ""))
    if not isinstance(info, dict):  # e.g. "[1]" or "5"
        return str(row["alert_info_json"])
    if row.get("alert_origin") == "TWEET_INC_ALERT":
        tweet = info.get("original_tweet") or info.get("tweet_content") or ""
        return (
            f"AI Provided analysis: \n {info.get('ai_analysis', '')} \n\n"
            f" Origin Tweet: {tweet} \n"
        )
    return (
        f"Sensor Location: {info.get('event_location', '')} \n\n"
        f" Distaster Index Reading: {info.get('reading_value', '')} \n"
    )


def annotate_alert(row: Mapping[str, Any], engine: Any = None) -> dict[str, Any]:
    """Copy of an alert row with display text and its triage result."""
    out = dict(row)
    triage = triage_trigger_row(row, engine)
    text = format_alert_text(row)
    if triage is not None:
        text += f"\n PulseRules triage: {triage.summary()}\n"
    out["alert_info_json"] = text
    out["triage"] = triage
    return out


def annotate_case(row: Mapping[str, Any], engine: Any = None) -> dict[str, Any]:
    """Copy of a case row with its triage result."""
    out = dict(row)
    out["triage"] = triage_case_row(row, engine)
    return out
