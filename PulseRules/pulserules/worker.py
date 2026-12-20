"""Concurrent rule execution on a stream of events.

    python -m pulserules.worker rules/pulse.rules examples/events.json --workers 4 --repeat 50

Design (message passing plus one lock):

* The producer puts events on a `queue.Queue`; each `ZoneAgentWorker` thread takes them off. The queue does its
  own locking, so an event is handled by exactly one worker.
* The workers share one `RuleEngine`. It is safe to share because the parsed rules are immutable and evaluating
  them changes nothing.
* The only mutable shared object is `TriageBoard`. Every read and write of its fields holds its lock.
"""

from __future__ import annotations

import argparse
import json
import queue
import threading
from collections import Counter
from typing import Any, Iterable, Mapping, Optional

from .errors import PulseRulesError
from .evaluator import Decision, RuleEngine

_STOP = None  # put on the queue once per worker to end it


class TriageBoard:
    """Thread-safe running totals of the decisions made so far."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._levels: Counter[str] = Counter()
        self._processed = 0
        self._failed = 0

    def record(self, decision: Decision) -> None:
        """Count one decision. Effects: processed grows by 1, as does the count for the decision's level."""
        with self._lock:
            self._processed += 1
            self._levels[decision.level or "NONE"] += 1

    def record_failure(self) -> None:
        """Count one event that could not be evaluated."""
        with self._lock:
            self._failed += 1

    def snapshot(self) -> dict[str, Any]:
        """A consistent copy of the totals; changing it does not change the board."""
        with self._lock:
            return {"processed": self._processed, "failed": self._failed, "levels": dict(self._levels)}


class ZoneAgentWorker(threading.Thread):
    """Takes events from `inbox`, runs the rules on each and records the result on `board`."""

    def __init__(self, engine: RuleEngine, inbox: "queue.Queue[Optional[Mapping[str, Any]]]",
                 board: TriageBoard) -> None:
        super().__init__(daemon=True)
        self._engine = engine
        self._inbox = inbox
        self._board = board

    def run(self) -> None:
        while (event := self._inbox.get()) is not _STOP:
            try:
                self._board.record(self._engine.decide(event))
            except (PulseRulesError, AttributeError, TypeError, ValueError, RecursionError):
                self._board.record_failure()  # one bad event must not stop the worker


def run_stream(engine: RuleEngine, events: Iterable[Mapping[str, Any]], workers: int = 4) -> TriageBoard:
    """Evaluate every event on `workers` threads and return the totals.

    Requires: workers >= 1; events are not None.
    Effects: returns after all events are handled and all threads have ended.
    Raises: ValueError if workers < 1.
    """
    if workers < 1:
        raise ValueError(f"workers must be at least 1, got {workers}")
    inbox: queue.Queue[Optional[Mapping[str, Any]]] = queue.Queue()
    board = TriageBoard()
    threads = [ZoneAgentWorker(engine, inbox, board) for _ in range(workers)]
    for thread in threads:
        thread.start()
    try:
        for event in events:
            inbox.put(event)
    finally:
        for _ in threads:
            inbox.put(_STOP)
        for thread in threads:
            thread.join()
    return board


def main(argv: Optional[list[str]] = None) -> int:
    """Replay a JSON list of events as a simulated stream and print the totals."""
    ap = argparse.ArgumentParser(prog="pulserules.worker", description="Run rules on a simulated event stream.")
    ap.add_argument("rules", help="path to a .rules file")
    ap.add_argument("events", help="path to a JSON file with a list of events")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--repeat", type=int, default=1, help="replay the file this many times")
    args = ap.parse_args(argv)

    engine = RuleEngine.from_file(args.rules)
    with open(args.events, encoding="utf-8") as handle:
        events = json.load(handle)
    board = run_stream(engine, (event for _ in range(args.repeat) for event in events), args.workers)
    print(json.dumps(board.snapshot(), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
