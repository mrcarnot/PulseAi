# PulseRules - a little language for PulseAI

SE314 Software Construction, Assignment 2.

PulseRules is a small **external domain-specific language** for one job in
PulseAI: deciding what to do about an incoming disaster signal (a sensor alert,
a verified tweet, a citizen case, or a resource-allocation result). Operators
write short declarative rules instead of editing Python code.

```
rule sensor_extreme priority 100:
    when origin == "SENSOR_ALERT" and reading_value >= 500
    then escalate("CRITICAL"), notify("responders"), request("damage_analysis");
```

Read it as: *when the event is a sensor alert and the reading is at least 500,
then escalate to CRITICAL, notify the responders and ask for a damage analysis.*
`rules/pulse.rules` contains **13 rules** (the assignment asks for at least 10).

## Why a little language here

PulseAI repeats the same kind of decision in several places (the Flink SQL
for tweets and sensors, the agent prompts, the allocation UDF). Those decisions
are written as scattered thresholds, `LIKE` filters and prompt text. The rules
are repeated domain logic that changes often and should be readable by
non-programmers, which is the case where a declarative language pays off.

## The three core components

| Component | What it is here | File |
|---|---|---|
| Syntax and grammar | Tokens (regex-based lexer) and an EBNF grammar with a recursive-descent parser | `pulserules/lexer.py`, `pulserules/parser.py`, `grammar.ebnf` |
| Representation (AST) | Immutable dataclasses. `Expr` is a recursive data type (a `Binary` holds two `Expr`s) | `pulserules/nodes.py` |
| Semantics and evaluation | A recursive evaluator, a static checker, and an engine that runs all rules on one event and returns an immutable `Decision` | `pulserules/evaluator.py`, `pulserules/checker.py` |

Three different traversals of the same tree: `evaluate` (meaning),
`unparse` (back to text; `parse(unparse(t)) == t` is tested) and `fields_used`
(which event fields a rule reads).

## The language at a glance

* **Rule:** `rule NAME [priority N]: when CONDITION then ACTION, ACTION, ...;`
* **Conditions:** `and`, `or`, `not`, `== != < <= > >=`, `in [..]`, `contains`,
  `starts_with`, `matches "regex"`, arithmetic `+ - * /`, brackets, and the
  functions `lower len abs ceil min max`. Literals: numbers, strings, `true`,
  `false`, `null`, lists. Comments start with `#`.
* **Actions:** `escalate(LEVEL)`, `notify(group)`, `dispatch(resource, count)`,
  `request(task)`, `tag(label)`, `ignore()`.
* **Fields** are read from a flat event. A missing field is `null`.

### Meaning (semantics)

* All rules whose condition is true fire, highest `priority` first, then file order.
* A missing field is `null`: comparisons with it are false, arithmetic with it
  gives `null`, and `x == null` tests for it. `and`/`or` short-circuit.
* Identical actions appear once. Several `dispatch` of the same resource are
  merged by taking the **largest** count (they describe the same need).
* `Decision.level` is the highest `escalate`. `Decision.ignored` is true when
  `ignore()` fired and nothing actionable fired.
* If one rule fails on an event (type mismatch, divide by zero, bad dispatch
  count) it does not fire, the error is recorded in `Decision.errors`, and the
  other rules still run.

### Static checking (before any event is processed)

`pulserules/checker.py` reports all problems at once: duplicate rule names,
unknown actions or functions, wrong argument counts, an escalation level,
resource or task that is not allowed, and a `matches` pattern that is not a
valid regular expression. The allowed resources are the same names the Flink
allocation UDF uses (`ambulances, fire_trucks, doctors, nurses, beds`).

## The 13 rules

| # | Rule | Fires when | Main actions |
|---|---|---|---|
| 1 | `sensor_extreme` | sensor reading >= 500 | CRITICAL, notify, request damage analysis |
| 2 | `sensor_elevated` | reading from 200 up to 500 | HIGH, notify operators |
| 3 | `sensor_missing_location` | sensor alert without location | tag, notify |
| 4 | `tweet_building_collapse` | tweet mentions collapse / rubble / trapped / rescue | HIGH, dispatch ambulances + fire trucks, damage analysis |
| 5 | `tweet_fire` | tweet mentions fire / burning / smoke | HIGH, dispatch fire trucks |
| 6 | `tweet_medical` | tweet mentions injury / bleeding / unconscious | HIGH, dispatch ambulances |
| 7 | `tweet_flood` | tweet mentions flood / submerged | MEDIUM, notify |
| 8 | `tweet_verified_tag` | AI analysis starts with `VERIFIED` | tag |
| 9 | `tweet_unverified_guard` | AI analysis is not `VERIFIED` | ignore |
| 10 | `case_life_threat` | case text mentions not breathing / unconscious ... | CRITICAL, ambulance + doctor |
| 11 | `case_has_photo` | case has an image | request human detection |
| 12 | `case_mass_casualty` | injured + trapped >= 5 | CRITICAL, counts computed with `ceil` |
| 13 | `allocation_shortfall` | allocation left needs unmet | HIGH, notify neighbouring districts |

## Connection to the real PulseAI data

`pulserules/adapters.py` builds events from shapes that already exist in the
project: a row of the BigQuery table `emergency_triggers`, a row of
`citizen_raised_cases`, and the JSON returned by the allocation UDF. So the
rules can be applied to the Django activity feed or to agent tools without
changing the rules.

Assumptions to be aware of (state them in your report):

* The thresholds (200, 500) are demonstration values. The project's sample
  sensor publisher sends about 124 as a normal reading and 548.7 as an anomaly.
* `injured` and `trapped` are not stored today. `case_mass_casualty` assumes
  the case-collection agent extracts them.
* Tweet text arrives under the key `tweet_content` (that is what the Flink SQL
  writes). Note that `WebApp/.../views.py` and two agent SQL files read
  `original_tweet`, which does not match.

## Run it

Needs Python 3.10 or newer and no packages.

```
python -m pulserules rules/pulse.rules                       # parse + check only
python -m pulserules rules/pulse.rules examples/events.json  # run 8 sample events
python -m unittest discover -s tests -t .                    # 78 tests
```

```python
from pulserules import RuleEngine, event_from_trigger_row
engine = RuleEngine.from_file("rules/pulse.rules")
decision = engine.decide(event_from_trigger_row(bigquery_row))
decision.level, decision.actions
```

## Benefits and trade-offs (for this project)

| Benefits | Trade-offs |
|---|---|
| Rules read like the policy they implement | Upfront cost: lexer, parser, checker, evaluator (about 1,100 lines including comments) |
| Changing a threshold needs no Python change and is checked before running | New people must learn the syntax |
| Every action is a literal in the file, so decisions are auditable | Risk of language creep (more operators, loops...). The language is deliberately not Turing complete |
| Immutable AST, no global state: safe to share between threads | `matches` patterns come from the rules author, so they must be trusted (a hostile regex could be slow) |

**When to build one:** repeated domain rules that change often (this case).
**When not to:** one-off logic, or anything a standard library or plain
configuration file already handles.

## Possible next steps

* A second implementation of the same grammar with ANTLR, to compare it with
  the hand-written parser.
* Use the engine to filter alerts in the Django activity feed.
* A visitor-based pretty printer and a rule linter (unused fields, overlapping rules).
