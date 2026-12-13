# Rubric 07: immutability and mutability

## Rubric

-

## What we did

Made shared data unchangeable and listed what stays mutable, with the reason.

**Immutable**
- Java: the resource-to-type table is a `private static final` `Map.of` (it was rebuilt on every call); the
  result's list and map are wrapped as unmodifiable before serialising.
- Python: `Triage` is a frozen dataclass holding tuples; PulseRules AST nodes, `Action` and `Decision` are frozen.
- The `cases` view builds new dictionaries instead of adding keys to the rows it fetched.

**Still mutable, on purpose**
| What | Why it is safe |
|---|---|
| Local lists and maps inside `eval` | created per call and never shared |
| `ObjectMapper M` | shared, but only used to read and write after creation; Jackson documents it as thread safe then |
| `views.bigquery_client` | one client reused across requests |
| regex cache in `evaluator.py`, engine cache in `triage.py` | caches only; same input gives same value |

`final` stops a variable being reassigned; it does not freeze the object it points to. That needs an immutable
collection or wrapper.

## Where (files)

- `AllocateFrom*Function.java`, `views.py`, `test_immutability.py`, `ImmutabilityTest.java`

## Before

A constant table rebuilt on each call; `cases` mutated fetched rows.

## After

As above. The JSON returned by both functions is unchanged: the rubric 3 tests pass without edits.

## Evidence (PRs/commits)

- Branch `rubric/07-immutability`
