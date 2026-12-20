# Rubric 02: static checking

## Rubric

-

## What we did

Added static checkers, configured them in one place and recorded what they find before fixing anything.

- **ruff** (lint): pyflakes, pycodestyle, bugbear, blind `except`, import order.
- **mypy** (types): checks annotated code and the bodies of unannotated functions.
- **javac -Xlint:all** (Java).

Static checking finds mistakes without running the program. Python checks types at run time (dynamic), so mypy adds
a static pass before that. Java checks types at compile time already, and `-Xlint` adds warnings.

## Where (files)

- `pyproject.toml`, `requirements-dev.txt`

## Commands (from the repository root)

```
pip install -r requirements-dev.txt
ruff check .
mypy ADK_Agent
cd WebApp/PulseAI && mypy --config-file ../../pyproject.toml pulseaiapp PulseAI
cd PulseRules && mypy --config-file ../pyproject.toml pulserules
cd MCPCloudRunJob && mypy --config-file ../pyproject.toml mcp_server.py
javac --release 11 -Xlint:all -cp <flink and jackson jars> pulseaiudf/*.java
```

## Before

No checker configured. Findings on the first run (ruff 0.17.7, mypy 2.4.1, app dependencies installed):

| Folder | ruff | mypy | Owner of the sweep |
|---|---|---|---|
| WebApp | 29 | 37 | Saad |
| TweetsClassification | 3 | 0 | Saad |
| SensorsAnomalyDetection | 3 | 0 | Saad |
| ADK_Agent | 75 | 12 | Hashim |
| MCPCloudRunJob | 1 | 2 | Rohaan |
| PulseRules | 3 | 0 | Rohaan |
| Java UDFs (javac) | 2 warnings (`serialVersionUID`) | | Hashim |

`DamageDetectionAnalysis/Damage_Detection_ML/` is third-party and excluded.

## After

**Agents (`ADK_Agent`):** ruff 75 -> 0, mypy 12 -> 0, with these choices:

- Prompt text in `agent.py` files is left exactly as written, so line length and in-string spaces are not checked there.
- Five broad `except` blocks stay, each marked with the reason: they report errors back to the agent.
- Three imports from `google.cloud` are marked for mypy, which cannot resolve them.
- One branch in the image upload tool that could never run was removed.

Behaviour was checked with tests written before the cleanup (5 tests, same result before and after). The cloud
services themselves were not called.

## Evidence (PRs/commits)

- Branch `rubric/02-static-tooling`
