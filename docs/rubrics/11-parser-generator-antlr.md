# Rubric 11: parser generator antlr

## Rubric

-

## What we did

Wrote `PulseRules.g4`, an ANTLR 4 grammar for the PulseRules language, and generated a Python parser from it.
The hand-written recursive-descent parser stays as the one the application uses; the generated one is checked against it.

- A parser generator turns a grammar into lexer and parser code, so the grammar is the only thing to maintain.
- Operator precedence is encoded the same way as in the hand parser: one grammar rule per level, lowest first.
- Comparisons are not chainable: `comparison : additive (cmpOp additive)?` allows at most one operator.
- A priority must be `INT`, so `priority 1.5` is rejected by the grammar itself (the hand parser checks it in code).

## Where (files)

- `PulseRules/antlr/PulseRules.g4`
- `PulseRules/antlr/generate.py`, `requirements.txt`, `frontend.py`
- `PulseRules/tests/test_antlr_grammar.py`

To run: `pip install -r antlr/requirements.txt`, then `python antlr/generate.py` (needs Java 11+), then
`python -m unittest discover -s tests -t .` from `PulseRules/`. Without the generated parser these tests are skipped.

## Before

One hand-written parser. `grammar.ebnf` was documentation only, so nothing checked that the code followed it.

## After

A grammar that a tool can read, tested against the hand parser: the rules file, 16 invalid programs,
empty programs and 3000 random token sequences (fixed seed). PulseRules tests: 78 -> 83.

One difference was found: `lexer.py` uses `\d`, which also accepts non-ASCII digits (for example Arabic-Indic),
while `grammar.ebnf` means 0-9. A test records it; the lexer is not changed here.

## Evidence (PRs/commits)

- Branch `rubric/11-antlr`
