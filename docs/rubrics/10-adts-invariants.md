# Rubric 10: ADTs and invariants

## Rubric

-

## What we did

Replaced loose maps with two immutable abstract data types, `Allocation` and `AllocationPlan`, each with an
abstraction function, a rep invariant and a `checkRep` run by the constructor. The algorithm that was written twice
now lives once, in `Allocator`; each Flink function only supplies its names.

Representation independence: callers use the accessor methods, and `AllocationPlan` copies its arguments and returns
unmodifiable views, so no caller can change the rep.

The abstraction functions and invariants are listed in `docs/specs/allocation-udfs.md`.

## Where (files)

- `CitizenCaseAnalysis/UDF_Utility/pulseaiudf/`: `Allocation`, `AllocationPlan`, `Allocator`, the two functions
- `CitizenCaseAnalysis/UDF_Utility/tests/AllocationPlanTest.java`

## Before

The allocation loop was duplicated in both functions; results were untyped maps with no checked invariant.

## After

One implementation (duplicated loops: 2 -> 1). 19 Java tests pass, including the rubric 3 tests unchanged.
One new rule: a negative forecast is rejected (the spec already required 0 or more).

Not verified: running the packaged jar inside Flink.

## Evidence (PRs/commits)

- Branch `rubric/10-adts`
