# Baseline metrics

Measured on tag `baseline` (commit `e42729b`, branch `master`) **before** any cleanup.

**Scope:** `DamageDetectionAnalysis/Damage_Detection_ML/` (third-party ML code) is excluded from every metric
where noted, and is never modified by this project. Metrics 1 (tracked generated files) and 2 (total tracked files) are
repo-wide and *include* that folder, because they are raw `git ls-files` counts.

Commands are run from the repository root in Git Bash. Counts of patterns are approximate (line-based grep).

| # | Metric | Command | Baseline |
|---|--------|---------|----------|
| 1 | Tracked generated files (`__pycache__`, `.pyc`, `.class`, `.sqlite3`) | `git ls-files \| grep -E "__pycache__\|\.pyc$\|\.class$\|\.sqlite3$" \| wc -l` | 59 |
| 1b | Tracked generated files, in scope (excl. Damage_Detection_ML); the other 5 of the 59 are out of scope | `git ls-tree -r baseline --name-only \| grep -E "__pycache__\|\.pyc$\|\.class$\|\.sqlite3$" \| grep -v Damage_Detection_ML \| wc -l` | 54 |
| 2 | Total tracked files | `git ls-files \| wc -l` | 175 |
| 3 | Copy-pasted Kafka producer blocks (files) | `grep -rl "SerializingProducer(producer_conf)" --include=*.py . \| wc -l` | 3 |
| 4 | Broad `except` in Python (ADK_Agent, MCPCloudRunJob, WebApp, TweetsClassification, SensorsAnomalyDetection) | `grep -rnE "except\s*:\|except (Exception\|BaseException)" --include=*.py ADK_Agent MCPCloudRunJob WebApp TweetsClassification SensorsAnomalyDetection \| wc -l` | 8 |
| 5 | Empty catch blocks in Java (single-line `catch (...) {}` only; excl. Damage_Detection_ML) | `grep -rnE "catch\s*\([^)]*\)\s*\{\s*\}" --include=*.java . \| grep -v Damage_Detection_ML \| wc -l` | 2 |
| 6a | Python defs (ADK_Agent, MCPCloudRunJob, WebApp/PulseAI/pulseaiapp) | `grep -rhE "^\s*(async )?def " --include=*.py ADK_Agent MCPCloudRunJob WebApp/PulseAI/pulseaiapp \| wc -l` | 21 |
| 6b | ...of which with a `->` return annotation (single-line signatures only) | `grep -rhE "^\s*(async )?def .*\)\s*->" --include=*.py ADK_Agent MCPCloudRunJob WebApp/PulseAI/pulseaiapp \| wc -l` | 1 |
| 7 | Files containing real tests (`assert`, `@Test`, `unittest`, `pytest`), excl. Damage_Detection_ML | `grep -rlE "\bassert\b\|@Test\|unittest\|pytest" --include=*.py --include=*.java . \| grep -v Damage_Detection_ML \| wc -l` | 0 |
| 8 | Lines of own code (py, java, sql), excl. Damage_Detection_ML | `git ls-files '*.py' '*.java' '*.sql' \| grep -v Damage_Detection_ML \| xargs cat \| wc -l` | 2134 |
| 9 | Hardcoded secrets in tracked files (in scope), file:line only, values masked: `WebApp/PulseAI/PulseAI/settings.py:28` (Django SECRET_KEY); `CitizenCaseAnalysis/Agent_Creation.sql:5` (probable API key); `TweetsClassification/Flink_Queries.sql:5` (short value, needs manual check). See `docs/security-findings.md` | `git grep -nIiE "secret_key\|api-key" -- . ':!DamageDetectionAnalysis/Damage_Detection_ML'` plus manual review (values never printed) | 3 |
