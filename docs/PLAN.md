# PulseAI: task distribution and build plan

Course project, 14 rubrics, 3 people. Assignment 2 (PulseRules) is finished and counts only as the head start on R14.
Interactive version of this page: [`plan.html`](plan.html) (open in a browser).

**Read this first**
- The rubric names come from the README tracker. The actual grading text is **not in the repo** (`docs/rubrics/*.md` have empty Rubric sections), so every 'done when' below is our reading of it. Paste the real criteria and we adjust.
- Effort points (1 small, 2 medium, 3 large) are my estimates, not measurements.
- The project deadline is not stated anywhere I can see. Slots T1-T7 are an order, not dates.

## 1. Where we are

| Done | Evidence | Not yet verified |
|---|---|---|
| R01 guidelines file | `9de38cf`, `9ea6b86` | - |
| R04 scaffolding, baseline metrics, security findings, tracker | `6e792ee` ... `2127be4` | - |
| R14 PulseRules language, wiring, Docker packaging, report | `21360a8` ... `8e670ee` | Docker build, Django and BigQuery paths, `docs/rubrics/14` empty |

Everything else is an empty template.

## 2. Who does what

Rubric ownership matches the README tracker. Sub-tasks marked * are small and independent, and were placed to balance load.

| Person | Rubrics | Tasks | Points |
|---|---|---|---|
| Muhammad Saad Bilal | R01-R05 | R05, R03, R01a, R02a, R02b-S, R01b, R04z | **11** |
| Muhammad Hashim Mughal | R06-R10 | R08, R09, R06, R07, R10, R02b-H | **10** |
| Rohaan Ahmad | R11-R14 | R11, R12, R13, R04a, R14c, R02b-R | **11** |

Total 32 points; largest gap between people is 1.
`R04a` and `R14c` sit with Rohaan; `R02b-*` is one sweep per person over their own folders.

## 3. Schedule

Same column = can run at the same time. An arrow in the next section means the later task has to wait.

| Slot | Saad | Hashim | Rohaan |
|---|---|---|---|
| T1 | R05 (2) | R08 (1) | R11 (3) |
| T2 | R03 (3) | R09 (1) | R12 (2) |
| T3 | R01a (1) + R02a (1) | R06 (2) | R13 (3) |
| T4 | slack | R07 (2) | R04a (1) + R14c (1) |
| T5 | slack | R10 (3) | slack |
| T6 | R02b-S (1) + R01b (2) | R02b-H (1) | R02b-R (1) |
| T7 | R04z (1) | slack | slack |

Slack is real: Saad is free at T4-T5 and Rohaan at T5. Use it to draft R01b diagrams and to review Hashim's critical-path PRs.

## 4. Parallel vs sequential

**Critical path (7 slots, cannot be shortened by adding people):**
`R05 -> R03 -> R06 -> R07 -> R10 -> R01b -> R04z`

Why each link exists:
- R05 -> R03: partitions are derived from the specs.
- R03 -> R06: a bug fix starts from a failing test, and the UDF tests come from R03.
- R06 -> R07 -> R10: all three edit the same Java UDF files. Not a logical dependency, but running them together means merge conflicts. R07 also needs R03 as a safety net, R10 needs R05 for its spec.
- R10 + R13 + R12 + R01a -> R01b: diagrams describe the final code.
- all sweeps + R01b -> R04z: the review and the 'after' metrics need everything merged.

**Fully independent (any slot, any order):** R08, R09, R11 (and R12 after it), R13, R02a, R04a, R14c.

**Chains that run alongside the critical path:** R11 -> R12 (Rohaan), R03 -> R01a (Saad).

**Parallel by construction:** T1 has three unrelated starts. T6 has three disjoint-folder sweeps.

**File ownership, to avoid conflicts**
| File or area | Rule |
|---|---|
| `CitizenCaseAnalysis/UDF_Utility/**` | Order: R03 -> R06 -> R07 -> R10. One PR at a time. |
| `MCPCloudRunJob/mcp_server.py` | Rohaan only (R13). R03 does not test it. |
| `WebApp/.../settings.py` | R04a (T4), then R02b-S. |
| `WebApp/.../triage.py` | R07, then R14c and R02b-S. |
| `README.md` tracker | Each person edits only their own rows. |
| `Damage_Detection_ML/` | Nobody. Third-party, never modified. |

## 5. Task detail

### Muhammad Saad Bilal

**R05 Specifications** (R05, slot T1, 2 pts, critical path)  
What: Write specs (preconditions, postconditions, invariants, exceptions) for every function we will test or refactor.  
Where: docs/specs/<module>.md for: triage.py + views.py, both UDF eval() methods, mcp_server.trigger_damage_detection, publisher to_dict, PulseRules parse/check/evaluate. Docstrings mirror the specs.  
Done when: One spec file per module (docs/specs rule). Every function that R03 tests has a spec to derive partitions from.  
Metric: docs/specs holds only a README today  
Waits for: -  
Parallelism: Starts at T1 beside R08 and R11. Everything else waits on it, so do it first.

**R03 Testing & partitions** (R03, slot T2, 3 pts, critical path)  
What: Partition tests: split each input domain into partitions plus boundaries, record the table, then test one case per partition.  
Where: UDFs (JUnit through the existing pom.xml; fold in TestAllocateFrom*.java), WebApp tests.py (extend), publisher to_dict. MCP server excluded: R13 owns its tests.  
Done when: Partition table in docs/rubrics/03. All tests green. UDF tests lock the JSON output (R06/R07/R10 rely on this).  
Metric: BASELINE #7 (was 0). R14 added tests, so re-measure the 'before' first.  
Waits for: R05  
Parallelism: Run the UDF tests first: they unblock Hashim's R06/R07/R10.

**R01a DRY Kafka producers** (R01, slot T3, 1 pt)  
What: Extract the copy-pasted SerializingProducer setup into one shared helper. Behaviour must not change.  
Where: TweetsClassification/publish_tweets.py, SensorsAnomalyDetection/publish_sensor_data.py, plus the third file the metric-3 grep lists.  
Done when: One producer-setup block instead of three. to_dict tests from R03 still pass.  
Metric: BASELINE #3: 3 files -> 1  
Waits for: R03  
Parallelism: Independent of the Hashim and Rohaan lanes.

**R02a Static-check tooling** (R02, slot T3, 1 pt)  
What: Add and configure ruff and mypy (Python), javac -Xlint (Java). Run once, record findings. Config only, no code changes.  
Where: ruff/mypy config at repo root, docs/rubrics/02  
Done when: Commands documented, findings listed, rules chosen.  
Metric: BASELINE #4, #5, #6a/#6b  
Waits for: -  
Parallelism: Has no dependencies. Can be done at any slot; T3 is just when Saad has room.

**R02b-S Sweep: WebApp + publishers** (R02, slot T6, 1 pt)  
What: Fix the findings in Saad's code: type annotations, broad except, unused code.  
Where: WebApp/, TweetsClassification/, SensorsAnomalyDetection/  
Done when: Checker clean on these folders. Tests still green.  
Metric: BASELINE #4 (8), #6b (1 of 21 annotated)  
Waits for: R02a, R01a  
Parallelism: Runs at T6 in parallel with the other two sweeps (disjoint folders).

**R01b UML diagrams** (R01, slot T6, 2 pts, critical path)  
What: Component diagram of the system, sequence diagrams for the four flows, class diagram for PulseRules and the allocation ADT. Source and exported image both committed.  
Where: docs/uml/  
Done when: Diagrams match the merged code. Sources (Mermaid or PlantUML) committed beside exports.  
Metric: docs/uml holds only a README today  
Waits for: R10, R13, R12, R01a  
Parallelism: The component and sequence diagrams can be drafted from T4. Only the class diagram waits for R10 and R12.

**R04z Close-out review** (R04, slot T7, 1 pt, critical path)  
What: Every PR reviewed by someone who did not write it. Fill docs/rubrics/04, add the 'after' column to BASELINE.md, tag final, confirm git log has no Claude/co-author text.  
Where: BASELINE.md, docs/rubrics/04-*.md, git tag  
Done when: Reviewer is not the author on every PR. After-metrics recorded. Tag pushed.  
Metric: #9 secrets 3 -> 0 (via R04a)  
Waits for: R02b-S, R02b-H, R02b-R, R01b  
Parallelism: Last step. All three members review.

### Muhammad Hashim Mughal

**R08 Recursion** (R08, slot T1, 1 pt)  
What: Document and test the recursion PulseRules already uses: recursive-descent parser, evaluate / unparse / fields_used over Expr. State base case, recursive step, termination for each.  
Where: PulseRules/pulserules/{parser,evaluator,nodes}.py, PulseRules/tests/, docs/rubrics/08  
Done when: Every recursive function listed with base case and termination argument. Deep-nesting behaviour tested and documented.  
Metric: Define at start (recursive functions covered)  
Waits for: -  
Parallelism: No dependencies. Fills Hashim's wait while R03 is being written.

**R09 Recursive types, regex, grammar** (R09, slot T2, 1 pt)  
What: Write up Expr as a recursive data type, the regex lexer and grammar.ebnf. Add a test that every grammar production is exercised by the parser, and regex partition tests.  
Where: PulseRules/pulserules/{nodes,lexer}.py, PulseRules/grammar.ebnf, PulseRules/tests/, docs/rubrics/09  
Done when: Grammar-to-parser conformance test passes. Write-up filed.  
Metric: Define at start (productions covered)  
Waits for: -  
Parallelism: No dependencies. Fills Hashim's wait.

**R06 Debugging** (R06, slot T3, 2 pts, critical path)  
What: Reproduce, hypothesise, fix, regression-test (failing test first, per CLAUDE.md). Candidates seen while reading the code, to confirm before claiming: in AllocateFromAssetsFunction an empty catch(Exception ex){} makes an unparsable available_count silently count as 0, and (Number)c.getOrDefault("distance_m",0) throws ClassCastException for a string value even though the sort accepts strings. Check AllocateFromInventoryFunction for the same.  
Where: CitizenCaseAnalysis/UDF_Utility/pulseaiudf/*.java, docs/debugging/  
Done when: Write-up with reproduction, root cause, fix and the regression test committed.  
Metric: BASELINE #5: 2 empty catches -> 0  
Waits for: R03  
Parallelism: Needs R03's UDF tests. Same files as R07 and R10, so the three go in order.

**R07 Immutability** (R07, slot T4, 2 pts, critical path)  
What: UDFs: final locals, unmodifiable results, no shared mutable state. Python: frozen dataclasses or NamedTuples for event/case records in triage and views. Note every mutable thing kept and why. JSON output stays identical.  
Where: CitizenCaseAnalysis/UDF_Utility/pulseaiudf/*.java, WebApp/PulseAI/pulseaiapp/triage.py  
Done when: Documented list of mutable vs immutable. Tests from R03 unchanged and green.  
Metric: Define at start (mutable collections exposed from public methods)  
Waits for: R03 (same-file order: R06)  
Parallelism: After R06: both edit the UDF files, so running them together means merge conflicts.

**R10 ADTs & invariants** (R10, slot T5, 3 pts, critical path)  
What: Introduce Allocation and AllocationPlan as an ADT shared by both UDFs. Rep invariant: allocated > 0; allocated <= available; per resource, sum(allocated) + unmet = requested. Add abstraction function and checkRep. JSON contract unchanged.  
Where: CitizenCaseAnalysis/UDF_Utility/pulseaiudf/, docs/specs/  
Done when: Invariants stated in the spec, enforced in code, and tested at the boundaries.  
Metric: Define at start (duplicated allocation logic between the two UDFs)  
Waits for: R05, R07  
Parallelism: Last of the UDF chain. Rohaan is idle by now and can review it.

**R02b-H Sweep: ADK_Agent + UDF lint** (R02, slot T6, 1 pt)  
What: Fix the findings in Hashim's code: annotations, broad except, javac lint warnings.  
Where: ADK_Agent/, CitizenCaseAnalysis/UDF_Utility/  
Done when: Checker clean on these folders.  
Metric: BASELINE #4, #6b  
Waits for: R02a, R10  
Parallelism: Parallel with the other two sweeps.

### Rohaan Ahmad

**R14g PulseRules + wiring** (R14, slot T0, 0 pts)  
What: The little language (lexer, parser, AST, checker, evaluator, 13 rules), Django wiring, Docker packaging, LaTeX report. Built as Assignment 2.  
Where: PulseRules/, WebApp/PulseAI/pulseaiapp/triage.py  
Done when: Code merged on rubric/14-little-languages (21360a8, 4c83a1a, 8d70046, 69197d1, 8e670ee). NOT yet verified: Docker image, Django/BigQuery paths. docs/rubrics/14 still an empty template.  
Metric: -  
Waits for: -  
Parallelism: 

**R11 ANTLR grammar** (R11, slot T1, 3 pts)  
What: Write PulseRules.g4 from grammar.ebnf, generate a parser, compare with the hand-written one. Java 11 is installed here; check that the antlr4 Python runtime supports Python 3.14 before starting (not verified).  
Where: PulseRules/antlr/PulseRules.g4, generation script, docs/rubrics/11  
Done when: Generated parser accepts all 13 rules and the examples, and rejects the same bad inputs as the hand-written one.  
Metric: Define at start  
Waits for: -  
Parallelism: No dependencies. Start at T1. R12 follows it directly.

**R12 Parse tree to AST** (R12, slot T2, 2 pts)  
What: Visitor over the ANTLR parse tree that builds the existing nodes.py AST. Explain parse tree vs AST and visitor vs listener.  
Where: PulseRules/antlr/, PulseRules/tests/, docs/rubrics/12  
Done when: For every rule in pulse.rules and examples, ANTLR-path AST == hand-parser AST.  
Metric: Define at start  
Waits for: R11  
Parallelism: Strictly after R11.

**R13 Concurrency** (R13, slot T3, 3 pts)  
What: mcp_server.py keeps TRIGGERED_REQUESTS as a module-level set with check-then-add, records the id before the call succeeds, drops the create_task handle, and lives per instance (Cloud Run can run several). Make the idempotency check atomic, keep task references, decide failure behaviour (README says no retries), test with concurrent duplicates. First verify whether FastMCP runs this sync tool on the event-loop thread, since create_task needs a running loop (not verified).  
Where: MCPCloudRunJob/mcp_server.py, tests, docs/rubrics/13  
Done when: Concurrent duplicate calls trigger exactly once. Safety argument written down.  
Metric: Define at start  
Waits for: - (same-file order: R05)  
Parallelism: Independent of everything. Rohaan owns this file alone; nobody else edits it.

**R04a Secrets out of git** (R04, slot T4, 1 pt)  
What: SECRET_KEY read from an env var; placeholders for the two SQL keys; add .env.example; update security-findings.md. Rotating the real keys is a manual job for whoever owns the accounts.  
Where: WebApp/PulseAI/PulseAI/settings.py, CitizenCaseAnalysis/Agent_Creation.sql:5, TweetsClassification/Flink_Queries.sql:5  
Done when: No secret values in tracked files. App still starts with the env var set.  
Metric: BASELINE #9: 3 -> 0  
Waits for: -  
Parallelism: No dependencies. Can move earlier if Rohaan has a gap.

**R14c Close out + verify** (R14, slot T4, 1 pt)  
What: Fill docs/rubrics/14, open the PR, and verify what was never run: PulseRules tests, WebApp tests, WebApp Docker build. Decide whether to commit report.pdf (currently untracked).  
Where: docs/rubrics/14-little-languages.md, PulseRules/, WebApp/  
Done when: Tests green, Docker build succeeds (or the failure is recorded), PR link in the rubric file.  
Metric: 102 PulseRules tests (claimed in the report, re-run to confirm)  
Waits for: -  
Parallelism: No dependencies.

**R02b-R Sweep: MCP + PulseRules** (R02, slot T6, 1 pt)  
What: Fix the findings in Rohaan's code: annotations, broad except.  
Where: MCPCloudRunJob/, PulseRules/  
Done when: Checker clean on these folders.  
Metric: BASELINE #4, #6b  
Waits for: R02a, R13, R12  
Parallelism: Parallel with the other two sweeps.

## 6. Rules for everyone

- Branch `rubric/NN-name`, commit prefix `[RNN]`, small PRs, never mix reformatting with logic.
- Failing test before a bug fix. No secrets in git.
- **Commits and PRs carry only the author's own git identity. No Claude name, no `Co-Authored-By`, no 'Generated with' footer.**
- Per rubric, done means: code merged, tests, `docs/rubrics/NN-*.md` filled (What, Where, Before, After, Evidence), PR link recorded, before/after number from `BASELINE.md`.
- PR template: reviewer is not the author.

## 7. Risks and open questions

1. **Real rubric text.** Needed to confirm every 'done when'. Biggest unknown.
2. **Deadline.** Unknown; slots are an order only.
3. **ANTLR on Python 3.14** (R11): runtime compatibility unchecked. Java 11 is present. Fallback: pin an older Python in a venv.
4. **FastMCP threading** (R13): unverified whether the sync tool runs on the event-loop thread. Settle it first.
5. **Secret rotation** (R04a): code can remove the keys, but only an account owner can rotate them. Old values stay in git history by decision.
6. **R14 unverified paths:** Docker, Django, BigQuery were never run. R14c covers the first two; BigQuery needs real credentials.
7. **Baseline drift:** R14 added tests, so BASELINE #7 is out of date. Re-measure before R03.
