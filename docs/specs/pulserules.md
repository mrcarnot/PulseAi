# PulseRules

`PulseRules/pulserules/`. The grammar is in `PulseRules/grammar.ebnf`.

## `parse(source: str) -> Program`

**requires**: `source` is a string.

**effects**: returns the rules in file order. Empty input gives a program with no rules. Throws
`LexError` or `ParseError`, with line and column, if `source` does not follow the grammar.

## `check(program: Program) -> list[str]`

**effects**: returns one message for every problem found (duplicate rule name, unknown action or
function, wrong number of arguments, non-literal or disallowed name argument, bad `matches` pattern).
An empty list means the program passed. Does not change `program`.

`validate(program)` returns `program` if the list is empty and otherwise throws `RuleCheckError`.

## `evaluate(expr: Expr, event: Mapping) -> value`

**requires**: `expr` is an expression whose function calls and `matches` patterns have passed `check`.

**effects**

- Returns the value of `expr` for `event`. Does not change either.
- A missing field is `null`. Arithmetic with `null` gives `null`. Ordering and text tests with `null`
  give `false`. `==` and `!=` work with `null`.
- `and` and `or` do not evaluate the right side when the left side decides the answer.
- Throws `EvalError` for a wrong type (including `not null`) or division by zero.

## `RuleEngine(program)` and `decide(event: Mapping) -> Decision`

**requires**: for `decide`, `event` is a flat mapping of field names to numbers, strings, booleans,
lists or `None`.

**effects**

- The constructor throws `RuleCheckError` for a program that fails `check`.
- `decide` runs every rule, higher priority first, then file order, and changes nothing.
- A rule that raises `EvalError` does not fire and is listed in `errors`; other rules still run.
- Identical actions appear once. Several `dispatch` of one resource become one with the largest count.
- `level` is the highest `escalate` level, or `None`.
- `ignored` is true only if `ignore()` fired and no escalate, notify, dispatch or request did.

## Known gaps

- Very deeply nested input makes `parse` throw `RecursionError` instead of `ParseError`.
- `evaluate` on a program that was never checked can raise errors other than `EvalError`
  (for example a bad regular expression).
- `true` is not equal to `1` on its own, but `[1] == [true]` is true.
