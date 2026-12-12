"""Command line: python -m pulserules RULES_FILE [EVENTS_JSON]

Without EVENTS_JSON the rules are only parsed and checked.
EVENTS_JSON is a JSON list of event objects; each is run through the rules.
"""

from __future__ import annotations

import argparse
import json
import sys

from .errors import PulseRulesError
from .evaluator import RuleEngine


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="pulserules", description=__doc__.splitlines()[0])
    ap.add_argument("rules", help="path to a .rules file")
    ap.add_argument("events", nargs="?", help="path to a JSON file with a list of events")
    args = ap.parse_args(argv)

    try:
        engine = RuleEngine.from_file(args.rules)
    except PulseRulesError as exc:
        print(f"{args.rules}: {exc}", file=sys.stderr)
        return 1
    print(f"{args.rules}: OK, {len(engine.rule_names)} rules")

    if not args.events:
        return 0
    with open(args.events, encoding="utf-8") as handle:
        events = json.load(handle)
    for i, event in enumerate(events, start=1):
        label = event.get("id", f"event {i}")
        print(f"\n== {label} ({event.get('origin')})")
        print(engine.decide(event).explain())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
