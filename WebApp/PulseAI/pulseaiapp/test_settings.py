"""The secret key comes from the environment, never from the code."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent


def load_settings(key):
    """Import the settings in a fresh process with DJANGO_SECRET_KEY set to `key`."""
    return subprocess.run(
        [sys.executable, "-c", "from PulseAI import settings; print(settings.SECRET_KEY)"],
        cwd=PROJECT, env={**os.environ, "DJANGO_SECRET_KEY": key}, capture_output=True, text=True,
    )


class SecretKeyTests(unittest.TestCase):
    def test_key_is_read_from_the_environment(self):
        result = load_settings("test-only-value")
        self.assertEqual(result.stdout.strip(), "test-only-value", result.stderr)

    def test_missing_key_stops_the_app_with_a_clear_message(self):
        result = load_settings("")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Set the DJANGO_SECRET_KEY", result.stderr)


if __name__ == "__main__":
    unittest.main()
