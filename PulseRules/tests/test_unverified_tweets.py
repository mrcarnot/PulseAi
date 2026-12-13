"""Regression: a tweet the classifier did not verify must not start a response."""

import unittest
from pathlib import Path

from pulserules import RuleEngine

ENGINE = RuleEngine.from_file(Path(__file__).resolve().parent.parent / "rules" / "pulse.rules")
ALARMING = "Building collapsed and on fire, people injured and bleeding, flood rising, send rescue"


class UnverifiedTweetTests(unittest.TestCase):
    def test_alarming_words_do_not_override_the_classifier(self):
        for event in [{"ai_analysis": "IGNORE"}, {}]:
            with self.subTest(event=event):
                decision = ENGINE.decide({"origin": "TWEET_INC_ALERT", "tweet_content": ALARMING, **event})
                self.assertTrue(decision.ignored)
                self.assertIsNone(decision.level)
                self.assertEqual([a.name for a in decision.actions], ["ignore"])

    def test_a_verified_tweet_still_gets_a_response(self):
        decision = ENGINE.decide(
            {"origin": "TWEET_INC_ALERT", "tweet_content": ALARMING, "ai_analysis": "VERIFIED fire"}
        )
        self.assertEqual(decision.level, "HIGH")
        self.assertFalse(decision.ignored)


if __name__ == "__main__":
    unittest.main()
