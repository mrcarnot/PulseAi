# Rubric 03: testing and partitions

## Rubric

-

## What we did

Derived input partitions and boundaries from the specifications in `docs/specs/`, then wrote one test per partition.

### `AllocateFrom*Function.eval`

| Input dimension | Partitions (boundaries in bold) | Test |
|---|---|---|
| need against stock | **0**; below stock; **equal**; **one above**; no stock of that size | `needAgainstStock` |
| order of stock entries | farther listed first | `nearerStockIsUsedFirstEvenWhenListedLast` |
| stock list | **empty** | `noStockAtAllLeavesEverythingUnmet` |
| stock type | matching; not matching; none | `onlyStockOfTheMatchingTypeIsUsed` |
| resource name | supported; unsupported | `unsupportedResourcesAppearNowhere` |
| output | exact JSON shape | `outputFormatIsFixed` |
| inventory variant | several resources, one short | `inventoryTakesNearestFirstAndReportsTheRest` |

### `triage.py`

| Function | Partitions |
|---|---|
| `format_alert_text` | sensor; tweet with `tweet_content`; tweet with `original_tweet`; **missing fields**; not JSON; value absent |
| `Triage.summary` | ignored; no level; level only; level and actions |
| `annotate_alert`, `annotate_case` | input row unchanged |
| `triage_event` | engine that fails |

### Publisher `to_dict`

Empty dict, a null value, several values: the same object is returned unchanged. One message is published.

## Where (files)

- `CitizenCaseAnalysis/UDF_Utility/tests/AllocationTest.java`, `pom.xml`
- `WebApp/PulseAI/pulseaiapp/test_partitions.py`
- `SensorsAnomalyDetection/tests/`, `TweetsClassification/tests/`

The two `TestAllocateFrom*.java` programs only printed output; their cases are now assertions, so they are removed.

## Before

No automated test for the allocation functions or the publishers.

## After

11 Java tests, 8 more web tests, 2 tests for each publisher. All pass.
The known gaps listed in the specs are not tested here; each gets a failing test when it is fixed (rubric 6).

## Evidence (PRs/commits)

- Branch `rubric/03-testing` (contains `rubric/05-specifications`)
