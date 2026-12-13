# Rubric 09: recursive data types, regex and grammar

## Rubric

-

## What we did

Described the recursive data type, the regular expressions and the grammar of PulseRules, and tested them.

**Recursive data type** (`nodes.py`):

```
Expr = Num(n) + Str(s) + Bool(b) + Null + Field(name)          -- base variants
     + ListLit(Expr*) + Unary(op, Expr) + Binary(op, Expr, Expr) + Call(name, Expr*)   -- recursive variants
```

Each operation (`evaluate`, `unparse`, `walk`) has one case per variant.

**Regular expressions** (`lexer.py`): one pattern with a named group per token kind, tried in order. Order matters:
`<=` is listed before `<`, and keywords are recognised after matching a whole name, so `andy` stays one name.

**Grammar** (`grammar.ebnf`): a context-free grammar with one nonterminal per precedence level. Expressions nest to
any depth, which a single regular expression cannot describe; this is why tokens use regex and structure uses the
grammar.

## Where (files)

- `PulseRules/pulserules/nodes.py`, `lexer.py`, `PulseRules/grammar.ebnf`
- `PulseRules/tests/test_grammar_coverage.py`, `test_lexer_partitions.py`

## Before

Nothing checked that `grammar.ebnf` and the parser matched.

## After

A test fails if a nonterminal is added without a parser method. All 13 nonterminals are reached and all 10
comparison operators accepted. Token partitions and boundaries are tested. PulseRules tests: 78 -> 90.

## Evidence (PRs/commits)

- Branch `rubric/09-recursive-types`
