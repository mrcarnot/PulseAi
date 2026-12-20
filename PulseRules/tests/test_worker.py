import json
import threading
import unittest
from collections import Counter
from pathlib import Path

from pulserules.worker import TriageBoard, run_stream

from pulserules import RuleEngine

ROOT = Path(__file__).resolve().parent.parent


class WorkerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = RuleEngine.from_file(str(ROOT / "rules" / "pulse.rules"))
        cls.events = json.loads((ROOT / "examples" / "events.json").read_text(encoding="utf-8"))

    def test_parallel_totals_equal_sequential_totals(self):
        events = self.events * 200
        expected = Counter(self.engine.decide(e).level or "NONE" for e in events)
        for workers in (1, 8):
            totals = run_stream(self.engine, events, workers).snapshot()
            self.assertEqual(totals["processed"], len(events))
            self.assertEqual(totals["levels"], dict(expected))

    def test_no_update_is_lost(self):
        board = TriageBoard()
        decision = self.engine.decide(self.events[0])
        threads = [threading.Thread(target=lambda: [board.record(decision) for _ in range(2000)]) for _ in range(16)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(board.snapshot()["processed"], 32000)

    def test_bad_event_does_not_stop_the_workers(self):
        totals = run_stream(self.engine, ["not an event", self.events[0]], workers=1).snapshot()
        self.assertEqual((totals["processed"], totals["failed"]), (1, 1))

    def test_workers_must_be_positive(self):
        with self.assertRaises(ValueError):
            run_stream(self.engine, [], workers=0)


if __name__ == "__main__":
    unittest.main()
