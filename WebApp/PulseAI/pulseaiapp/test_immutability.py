"""Records that are shared between parts of the program cannot be changed."""

import dataclasses
import unittest

from pulseaiapp import triage


class TriageImmutabilityTests(unittest.TestCase):
    RESULT = triage.Triage(level="HIGH", actions=("a()",), tags=(), fired=("r",), ignored=False, errors=())

    def test_fields_cannot_be_reassigned(self):
        with self.assertRaises(dataclasses.FrozenInstanceError):
            self.RESULT.level = "LOW"  # type: ignore[misc]  # the point of the test

    def test_collections_are_tuples(self):
        for name in ["actions", "tags", "fired", "errors"]:
            with self.subTest(name=name):
                self.assertIsInstance(getattr(self.RESULT, name), tuple)


if __name__ == "__main__":
    unittest.main()
