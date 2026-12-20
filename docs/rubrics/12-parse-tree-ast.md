# Rubric 12: parse tree ast

## Rubric

-

## What we did

Wrote a visitor that walks the ANTLR parse tree and builds the AST in `pulserules/nodes.py`.

**Parse tree and AST.** For `(x)` the parse tree has a node for every grammar rule passed through
(`expr`, `orExpr`, `andExpr`, `notExpr`, `comparison`, `additive`, `term`, `unary`, `primary`, then `expr` again)
plus both bracket tokens. The AST is one node: `Field("x")`.

**Visitor and listener.** A visitor method decides which children to visit and returns a value.
A listener is called on entering and leaving each node and returns nothing, so building a tree with it needs a stack.
We use a visitor for that reason.

## Where (files)

- `PulseRules/antlr/ast_builder.py`
- `PulseRules/tests/test_antlr_ast.py`

## Before

Only the hand-written parser could produce the AST.

## After

Both paths produce equal ASTs for every rule in `pulse.rules` and for 500 random expressions (fixed seed).
PulseRules tests: 83 -> 86. String escapes are decoded by the existing lexer, so that logic exists once.

## Evidence (PRs/commits)

- Branch `rubric/12-parse-tree` (contains `rubric/11-antlr`)
