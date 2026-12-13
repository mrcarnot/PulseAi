# Rubric 08: recursion

## Rubric

-

## What we did

Listed the recursive functions in PulseRules, argued why each one terminates, and tested their depth limit.

| Function | Base case | Recursive step | Why it terminates |
|---|---|---|---|
| `parser` (`expr` -> `_or` -> ... -> `_primary` -> `expr`), `_not`, `_unary` | number, string, `true`, `false`, `null`, field name | `(`, `[`, call, `not`, `-` | a token is consumed before every recursive call, and the token list is finite |
| `evaluate` / `_evaluate_binary` (mutual) | `Num`, `Str`, `Bool`, `Null`, `Field` | `ListLit`, `Call`, `Unary`, `Binary` | each call gets a child of the node; an AST is a finite tree without cycles (frozen dataclasses) |
| `nodes.walk` | node without children | each child | same: children are smaller trees |
| `nodes.unparse` | leaf nodes | operands, items, arguments | same |

`checker._check_expr` and `fields_used` are not recursive themselves; they loop over `walk`.

## Depth limit

Every level of nesting uses stack frames, so Python's recursion limit (1000 by default) applies.

- 50 nested brackets and 100 nested `not` work.
- Very deep brackets raise `RecursionError` in the parser.
- A long flat sum `1 + 1 + ...` parses in a loop but builds a tree as deep as it is long, so `evaluate` raises
  `RecursionError`.

This is documented, not changed: rules are written by people and are a few levels deep. If rules ever came from
untrusted input, a depth limit that raises `ParseError` would be needed.

## Where (files)

- `PulseRules/pulserules/parser.py`, `evaluator.py`, `nodes.py`
- `PulseRules/tests/test_recursion.py`

## Before

No test or write-up about recursion.

## After

7 tests covering base cases, recursive steps and the depth limit. PulseRules tests: 78 -> 85.

## Evidence (PRs/commits)

- Branch `rubric/08-recursion`
