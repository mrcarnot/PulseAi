# Impact

PulseAI helps responders decide what to send where during a disaster, so the changes that matter most are the
ones where the old code could mislead them.

## What changed for the people relying on it

| Before | After |
|---|---|
| A tweet the AI had not verified could still trigger a dispatch of ambulances | Tweet rules require a verified analysis |
| A stock count that could not be read was silently skipped, so less was sent | The allocation fails visibly |
| A damage detection request without an id was discarded as a duplicate | Requests are told apart by their image pair, and failed calls are logged |
| One oddly shaped alert could break the activity feed | The row shows its stored text and the page still loads |
| Responders had to read each alert to judge urgency | Each alert and case shows a triage level and suggested actions |
| Two real keys were written in the code | Read from the environment (old values remain in git history) |

## In numbers

| Measure (see `BASELINE.md`) | Before | After |
|---|---|---|
| Automated tests | none | 185, in Python and Java (8 ANTLR tests skip until the parser is generated) |
| Files containing tests | 0 | 25 |
| Generated files tracked, excluding third-party code | 54 | 0 |
| Empty `catch` blocks in Java | 2 | 0 |
| Python functions with a return type | 1 of 21 | 25 of 37 |
| Copies of the nearest-first allocation algorithm | 2 | 1 |
| Copies of the Kafka producer setup | 3 | 1 |
| Checker findings in the agent code (ruff, mypy) | 75, 12 | 0, 0 |

## What did not improve

- Broad `except` blocks: 8 at baseline, 11 matching lines now. Triage added new ones on purpose, so that a bad row
  cannot break a page.

## What we have not verified

Nothing here was run against the live cloud services: Kafka, Flink, BigQuery, Gemini or a deployed container.
The tests use stand-ins for them.
