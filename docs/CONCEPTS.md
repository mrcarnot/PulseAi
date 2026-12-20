# Course concepts and where they are in PulseAI

**Domain:** disaster response. PulseAI takes sensor readings, tweets, citizen reports and satellite images,
triages them with its own rule language (PulseRules) and allocates resources.

## Phase 1: design and verification

| Concept | Where | Why it is done this way |
|---|---|---|
| UML and architecture | [`docs/uml/`](uml/README.md) | Components show the four data flows; sequence diagrams show each one; class diagrams show the two cores (allocation and PulseRules). |
| Specifications, pre and postconditions | [`docs/specs/`](specs/README.md), Javadoc in `CitizenCaseAnalysis/UDF_Utility/pulseaiudf/` | Requires/effects clauses state what a caller may rely on, not how it is done. Gaps in old code are listed openly instead of being written into the spec. |
| Equivalence partitioning, boundaries | [rubric 3](rubrics/03-testing-partitions.md), `UDF_Utility/tests/`, `PulseRules/tests/` | One test per partition of each input, with the edges (0, equal, one above). |
| Immutability, defensive copying | [rubric 7](rubrics/07-immutability-mutability.md), `AllocationPlan.java`, `PulseRules/pulserules/nodes.py` | Shared data that cannot change needs no locks and cannot be corrupted by a caller. |
| Recursion | [rubric 8](rubrics/08-recursion.md), `parser.py`, `evaluator.py` | Expressions are trees, so parsing and evaluating follow the tree. Each step consumes a token or moves to a child, so it terminates. |
| Bug fixing and assertions | [four bugs](debugging/R06-four-bugs.md), [SQL injection](debugging/R06-sql-injection.md) | Each bug was reproduced by a failing test, localized, then fixed. |

## Phase 2: data abstraction and parsing

| Concept | Where | Why it is done this way |
|---|---|---|
| ADTs, abstraction function, rep invariant | `Allocation.java`, `AllocationPlan.java`, [rubric 10](rubrics/10-adts-invariants.md) | `checkRep` runs in the constructor and, through `assert`, in each public method. The objects are immutable, so the invariant is the same at the start and end of a method and one check per method is enough. |
| No rep exposure | `AllocationPlan.java`, `UDF_Utility/tests/ImmutabilityTest.java` | Arguments are copied in; only unmodifiable views go out. |
| Grammar (ANTLR) | `PulseRules/antlr/PulseRules.g4` | One grammar rule per precedence level. |
| AST, visitor, syntax errors | `PulseRules/antlr/ast_builder.py`, `frontend.py` | A visitor returns values, which suits building a tree. An error listener turns syntax errors into `ParseError`; the web app catches it, so a bad rules file does not break a page. |

## Phase 3: concurrency and integration

| Concept | Where | Why it is done this way |
|---|---|---|
| Message passing and shared memory | `PulseRules/pulserules/worker.py` | A thread-safe queue hands each event to one `ZoneAgentWorker`; the shared totals are guarded by one lock. |
| Thread safety and races | `worker.py`, `MCPCloudRunJob/mcp_server.py`, [rubric 13](rubrics/13-concurrency.md) | See the argument below. |
| DSL execution engine (code as data) | `PulseRules/pulserules/evaluator.py`, `rules/pulse.rules` | Rules are parsed into data and run against each event, so policy changes need no code change. |
| Static checking | `pyproject.toml`, [rubric 2](rubrics/02-static-checking.md) | ruff and mypy find mistakes without running the program. |
| Git flow and reviews | [rubric 4](rubrics/04-code-review-version-control.md) | One branch per topic, merged by pull request. |

## Why the workers are race free

1. **Events:** `queue.Queue` locks internally and `get` removes an item, so no event is handled twice.
2. **Rules:** the AST is made of frozen dataclasses and evaluation writes nothing, so sharing one engine is safe.
3. **Totals:** every access to `TriageBoard`'s fields holds its lock, so no update is lost and `snapshot` is consistent.
4. **Termination:** one stop marker is queued per worker after the last event.

Run it from `PulseRules/`:

```
python -m pulserules.worker rules/pulse.rules examples/events.json --workers 4 --repeat 100
```

## Limits

- The event stream in the demo is replayed from a file. Live Kafka, Flink, BigQuery, Gemini and a deployed
  container were not exercised; tests use stand-ins.
- Python threads share one interpreter lock, so the workers show safe concurrency, not a speed gain.
- Flink agents may run their own SQL, so text in a citizen report could try to steer them. A read-only database
  account would contain this.
