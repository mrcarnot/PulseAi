# Rubric 06: debugging

## Rubric

-

## What we did

Reproduced four bugs with failing tests, found the cause of each and fixed it. Full report:
`docs/debugging/R06-four-bugs.md`.

## Where (files)

- `CitizenCaseAnalysis/UDF_Utility/pulseaiudf/*.java`, `PulseRules/rules/pulse.rules`, `WebApp/PulseAI/pulseaiapp/triage.py`

## Before

2 empty `catch` blocks in Java (BASELINE #5). The new regression tests failed.

## After

0 empty `catch` blocks. All regression tests pass.

## Evidence (PRs/commits)

- Branch `rubric/06-debugging`: the first commit holds the failing tests, the second the fixes.
