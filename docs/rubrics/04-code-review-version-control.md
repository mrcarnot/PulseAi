# Rubric 04: code review and version control

## Rubric

Team Git flow and peer code reviews: feature branches, small commits with clear messages, merged pull requests.

## What we did

- One branch per topic (`rubric/NN-name`), commit prefix `[RNN]`, merged by pull request with a merge commit so
  the history of each branch is kept.
- A pull request template with a checklist (rubric, spec, tests, before/after, reviewer is not the author).
- A plan that assigns each rubric to a member (`docs/PLAN.md`).

## Where (files)

- `CLAUDE.md`, `.github/`, `docs/PLAN.md`

## Before

The history inherited from the fork, with no pull request template or review record.

## After

All topic branches are merged into `master`. Some pull requests were approved by a teammate before merging; many of
the later ones were merged close to the deadline without a recorded review.

## Evidence (PRs/commits)

- https://github.com/mrcarnot/PulseAi/pulls?q=is%3Apr+is%3Amerged
