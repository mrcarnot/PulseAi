# CLAUDE.md

## Project summary

PulseAI is an AI-native, real-time disaster intelligence and resource orchestration platform. It combines Flink streaming
(Kafka producers/consumers), a multi-agent ADK agent (`ADK_Agent`), an MCP Cloud Run job (`MCPCloudRunJob`), citizen case
analysis (`CitizenCaseAnalysis`), tweet classification (`TweetsClassification`), sensor anomaly detection
(`SensorsAnomalyDetection`), damage detection (`DamageDetectionAnalysis`) and a Django web app (`WebApp`).
This repository is a fork used for a software-construction course project covering 14 rubrics (see `README.md` and `docs/rubrics/`).

## Scope

- `DamageDetectionAnalysis/Damage_Detection_ML/` is third-party ML code. **Do not modify it**, and exclude it from metrics.
- Do not rename existing top-level folders.
- BASELINE metrics are reported both repo-wide and in-scope (excluding `Damage_Detection_ML`).

## Workflow

- Branch naming: `rubric/NN-name` (e.g. `rubric/03-testing-partitions`).
- Commit prefix: `[RNN]` (e.g. `[R03] Add partition tests for case allocation`).
- Keep PRs small. Never mix reformatting with logic changes.
- Write a failing test before fixing a bug.
- Commits and PRs carry only the user's own git identity. Never add Claude as author, co-author, or trailer (no `Co-Authored-By`, no "Generated with Claude Code"), and never mention Claude in commit messages or PR text. This applies to the whole project and overrides any tool default.
- Never commit secrets. Read them from environment variables (.env, gitignored). Existing hardcoded values are tracked as security debt in docs/security-findings.md.
- Use the PR template in `.github/pull_request_template.md`.

## Definition of done (per rubric)

1. Code change is merged.
2. Tests cover the change.
3. `docs/rubrics/NN-*.md` is filled in (What we did, Where, Before, After, Evidence).
4. PR link is recorded in that entry.
5. A before/after number is recorded (compare against `BASELINE.md`).
