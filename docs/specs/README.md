# Specifications

Method and ADT specifications (R05): preconditions, postconditions, invariants. One file per module.

## Format

- **requires**: the precondition. The caller must make it true. If it is false, nothing is promised.
- **effects**: the postcondition. What the function returns, throws and changes when `requires` holds.
- **Known gaps**: places where today's code does not do what a safe spec should promise. These are
  inputs for the testing (R03) and debugging (R06) work, not promises.

## Files

| File | Covers |
|---|---|
| [allocation-udfs.md](allocation-udfs.md) | The two Flink allocation functions (Java) |
| [mcp-server.md](mcp-server.md) | `trigger_damage_detection` |
| [publishers.md](publishers.md) | The two Kafka publishers' `to_dict` |
| [pulserules.md](pulserules.md) | `parse`, `check`, `evaluate`, `RuleEngine.decide` |
| [webapp.md](webapp.md) | `triage.py` and `views.py` |
