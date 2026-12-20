"""Generate the Python parser from PulseRules.g4.

    pip install -r antlr/requirements.txt
    python antlr/generate.py

Needs Java 11 or newer. The ANTLR tool jar is downloaded once. The jar and the
generated code are build output, so neither is committed.
"""

from __future__ import annotations

import subprocess
import sys
import urllib.request
from pathlib import Path

VERSION = "4.13.2"  # must match antlr4-python3-runtime in requirements.txt
HERE = Path(__file__).resolve().parent
JAR = HERE / f"antlr-{VERSION}-complete.jar"
URL = f"https://www.antlr.org/download/{JAR.name}"


def main() -> int:
    if not JAR.is_file():
        print(f"downloading {URL}")
        urllib.request.urlretrieve(URL, JAR)
    command = [
        "java", "-jar", str(JAR),
        "-Dlanguage=Python3", "-visitor", "-no-listener",
        "-o", "generated", "PulseRules.g4",
    ]
    result = subprocess.run(command, cwd=HERE)
    if result.returncode == 0:
        (HERE / "generated" / "__init__.py").touch()
        print(f"parser generated in {HERE / 'generated'}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
