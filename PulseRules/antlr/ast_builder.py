"""Turn an ANTLR parse tree into the AST of pulserules/nodes.py.

The parse tree records every grammar rule and token that was matched, including
brackets, commas and one level per precedence rule. The AST keeps only what the
evaluator needs. This visitor does that reduction, one method per grammar rule
or labelled alternative.

A visitor is used, not a listener, because every method has to *return* the node
it builds from its children. A listener only receives enter and exit events, so
it would need its own stack to pass results upwards.
"""

from __future__ import annotations

from pulserules.errors import ParseError
from pulserules.lexer import tokenize
from pulserules.nodes import (
    ActionCall,
    Binary,
    Bool,
    Call,
    Expr,
    Field,
    ListLit,
    Null,
    Num,
    Program,
    Rule,
    Str,
    Unary,
)
from pulserules.parser import DEFAULT_PRIORITY

from .frontend import expression_tree, program_tree
from .generated.PulseRulesVisitor import PulseRulesVisitor


class AstBuilder(PulseRulesVisitor):
    def visitProgram(self, ctx) -> Program:
        return Program(tuple(self.visit(rule) for rule in ctx.ruleDecl()))

    def visitSingleExpression(self, ctx) -> Expr:
        return self.visit(ctx.expr())

    def visitRuleDecl(self, ctx) -> Rule:
        priority = int(ctx.INT().getText()) if ctx.INT() else DEFAULT_PRIORITY
        return Rule(
            ctx.IDENT().getText(),
            priority,
            self.visit(ctx.expr()),
            tuple(self.visit(action) for action in ctx.action()),
            ctx.start.line,
        )

    def visitAction(self, ctx) -> ActionCall:
        return ActionCall(ctx.IDENT().getText(), self._arguments(ctx.arguments()), ctx.start.line)

    def _arguments(self, ctx) -> tuple[Expr, ...]:
        """`ctx` is an `arguments` node, or None for an empty list."""
        return tuple(self.visit(e) for e in ctx.expr()) if ctx else ()

    # -- precedence levels ---------------------------------------------------
    def visitExpr(self, ctx) -> Expr:
        return self.visit(ctx.orExpr())

    def visitOrExpr(self, ctx) -> Expr:
        return self._left_assoc(ctx.andExpr(), ["or"] * len(ctx.andExpr()))

    def visitAndExpr(self, ctx) -> Expr:
        return self._left_assoc(ctx.notExpr(), ["and"] * len(ctx.notExpr()))

    def visitAdditive(self, ctx) -> Expr:
        return self._left_assoc(ctx.term(), [op.getText() for op in ctx.addOp()])

    def visitTerm(self, ctx) -> Expr:
        return self._left_assoc(ctx.unary(), [op.getText() for op in ctx.mulOp()])

    def _left_assoc(self, operands, operators) -> Expr:
        """Fold `a op b op c` into Binary(op, Binary(op, a, b), c)."""
        result = self.visit(operands[0])
        for operator, operand in zip(operators, operands[1:], strict=False):
            result = Binary(operator, result, self.visit(operand))
        return result

    def visitComparison(self, ctx) -> Expr:
        left = self.visit(ctx.additive(0))
        if ctx.cmpOp() is None:
            return left
        return Binary(ctx.cmpOp().getText(), left, self.visit(ctx.additive(1)))

    # -- labelled alternatives -----------------------------------------------
    def visitNegation(self, ctx) -> Expr:
        return Unary("not", self.visit(ctx.notExpr()))

    def visitPlainComparison(self, ctx) -> Expr:
        return self.visit(ctx.comparison())

    def visitMinus(self, ctx) -> Expr:
        return Unary("-", self.visit(ctx.unary()))

    def visitPlainPrimary(self, ctx) -> Expr:
        return self.visit(ctx.primary())

    def visitNumberLiteral(self, ctx) -> Expr:
        text = ctx.getText()
        return Num(float(text) if "." in text else int(text))

    def visitStringLiteral(self, ctx) -> Expr:
        # Reuse the hand lexer so that escapes are decoded in exactly one place.
        return Str(str(tokenize(ctx.getText())[0].value))

    def visitBooleanLiteral(self, ctx) -> Expr:
        return Bool(ctx.getText() == "true")

    def visitNullLiteral(self, ctx) -> Expr:
        return Null()

    def visitCall(self, ctx) -> Expr:
        return Call(ctx.IDENT().getText(), self._arguments(ctx.arguments()))

    def visitField(self, ctx) -> Expr:
        return Field(ctx.IDENT().getText())

    def visitListLiteral(self, ctx) -> Expr:
        return ListLit(self._arguments(ctx.arguments()))

    def visitBracketed(self, ctx) -> Expr:
        return self.visit(ctx.expr())  # brackets leave no node in the AST


def parse_with_antlr(source: str) -> Program:
    """Same contract as pulserules.parser.parse."""
    try:
        return AstBuilder().visit(program_tree(source))
    except ValueError as exc:  # a Rule invariant
        raise ParseError(str(exc), 1, 1) from exc


def parse_expression_with_antlr(source: str) -> Expr:
    """Same contract as pulserules.parser.parse_expression."""
    return AstBuilder().visit(expression_tree(source))
