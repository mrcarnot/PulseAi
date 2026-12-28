# Rubric 14: little languages

## Rubric

-

## What we did

Built PulseRules, a small external language for triaging PulseAI events, and used it in the web app.

```
rule sensor_extreme priority 100:
    when origin == "SENSOR_ALERT" and reading_value >= 500
    then escalate("CRITICAL"), notify("responders"), request("damage_analysis");
```

- **Little language, not Python code:** someone can change triage policy by editing `pulse.rules`, and the language
  can only do what we allow (no loops, no I/O).
- **Representation:** immutable AST (`nodes.py`), built by a regex lexer and a recursive-descent parser.
- **Separate phases:** parse, then static check (unknown action, wrong arity, bad regex), then evaluate.
- **Semantics:** every matching rule contributes actions by priority, the highest level wins, and repeated
  `dispatch` of one resource keeps the largest count.
- **Failure policy:** triage is advice. A bad rules file or row never breaks a web page.

## Where (files)

- `PulseRules/` (language, `rules/pulse.rules`, `grammar.ebnf`, tests, `report/report.tex`)
- `WebApp/PulseAI/pulseaiapp/triage.py`, `views.py`, `WebApp/PulseAI/Dockerfile`, `WebApp/cloudbuild.yaml`

## Before

Alerts and cases were shown as text. Deciding what was urgent was left to the reader.

## After

13 rules give each alert and case a level and suggested actions. 102 tests pass: 78 PulseRules and 24 web app.

## Verification

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -t .` in `PulseRules/` | 78 pass |
| `python -m unittest pulseaiapp.tests` in `WebApp/PulseAI/` | 24 pass |
| Files arranged as the Dockerfile copies them, then triage run | rules found, sensor alert rated CRITICAL, `collectstatic` succeeds |
| `docker build` | **not run**: not enough free disk on the development machine |
| Live BigQuery | **not run**: needs credentials |

`report/report.pdf` is not committed: it is built from `report.tex`.

## Demo website

- **Before:** the rules could only be shown in a terminal, because the website needs BigQuery to start.
- **After:** the website runs with sample rows in place of BigQuery, on a laptop or at https://pulseai-demo.vercel.app.
  The levels and actions on its pages are computed by PulseRules on each load. Guide: `WebApp/DEMO.md`.
- 8 tests in `pulseaiapp/test_demo.py`. Web app tests: 39 -> 47.

## Known limits

- `tweet_unverified_guard` does not stop other rules: an unverified tweet with emergency words is still given a
  level and dispatch actions. The live Flink job only forwards verified tweets. Left for the debugging work (rubric 6).
- The web app's case rows have no `injured` or `trapped` counts, so `case_mass_casualty` cannot fire there.

## Evidence (PRs/commits)

- https://github.com/mrcarnot/PulseAi/pull/3
