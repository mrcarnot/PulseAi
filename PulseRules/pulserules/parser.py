"""Recursive-descent parser: tokens -> AST.

The grammar (also in grammar.ebnf) has one function per non-terminal. The
precedence of operators is encoded by the *order* of the functions: the
lowest-precedence operator (`or`) is parsed first and calls the next level
down, and so on until the primary expressions.

    program     := { rule } EOF
    rule        := "rule" IDENT [ "priority" NUMBER ] ":"
                   "when" expr "then" action { "," action } ";"
    action      := IDENT "(" [ expr { "," expr } ] ")"

    expr        := or_expr
    or_expr     := and_expr { "or" and_expr }
    and_expr    := not_expr { "and" not_expr }
    not_expr    := "not" not_expr | comparison
    comparison  := additive [ cmp_op additive ]          (not chainable)
    additive    := term { ( "+" | "-" ) term }
    term        := unary { ( "*" | "/" ) unary }
    unary       := "-" unary | primary
    primary     := NUMBER | STRING | "true" | "false" | "null"
                 | IDENT [ "(" [ expr { "," expr } ] ")" ]
                 | "[" [ expr { "," expr } ] "]"
                 | "(" expr ")"
"""

from __future__ import annotations

from .errors import ParseError
from .lexer import Token, tokenize
from .nodes import (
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

DEFAULT_PRIORITY = 50
_CMP_OPS = frozenset(
    {"==", "!=", "<", "<=", ">", ">=", "contains", "starts_with", "matches", "in"}
)


class _Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self._tokens = tokens
        self._pos = 0

    # -- token helpers -------------------------------------------------------
    def _peek(self) -> Token:
        return self._tokens[self._pos]

    def _advance(self) -> Token:
        tok = self._tokens[self._pos]
        if tok.kind != "EOF":
            self._pos += 1
        return tok

    def _at(self, kind: str) -> bool:
        return self._peek().kind == kind

    def _accept(self, kind: str) -> bool:
        if self._at(kind):
            self._advance()
            return True
        return False

    def _error(self, expected: str) -> ParseError:
        tok = self._peek()
        return ParseError(f"expected {expected} but found {tok.text!r}", tok.line, tok.col)

    def _expect(self, kind: str, what: str = "") -> Token:
        if not self._at(kind):
            raise self._error(what or repr(kind))
        return self._advance()

    # -- program / rule / action --------------------------------------------
    def program(self) -> Program:
        rules: list[Rule] = []
        while not self._at("EOF"):
            rules.append(self.rule())
        return Program(tuple(rules))

    def rule(self) -> Rule:
        start = self._expect("rule", "'rule'")
        name = self._expect("IDENT", "a rule name").text
        priority = DEFAULT_PRIORITY
        if self._accept("priority"):
            num = self._expect("NUMBER", "a whole-number priority")
            if not isinstance(num.value, int):
                raise ParseError("priority must be a whole number", num.line, num.col)
            priority = num.value
        self._expect(":", "':' after the rule header")
        self._expect("when", "'when'")
        condition = self.expr()
        self._expect("then", "'then'")
        actions = [self.action()]
        while self._accept(","):
            actions.append(self.action())
        self._expect(";", "';' at the end of the rule")
        return Rule(name, priority, condition, tuple(actions), start.line)

    def action(self) -> ActionCall:
        name_tok = self._expect("IDENT", "an action name")
        self._expect("(", "'(' after the action name")
        args = self._arguments()
        return ActionCall(name_tok.text, args, name_tok.line)

    def _arguments(self) -> tuple[Expr, ...]:
        """Parse `[ expr {, expr} ] ")"` (the opening bracket is already consumed)."""
        args: list[Expr] = []
        if not self._at(")"):
            args.append(self.expr())
            while self._accept(","):
                args.append(self.expr())
        self._expect(")", "')'")
        return tuple(args)

    # -- expressions, lowest precedence first -------------------------------
    def expr(self) -> Expr:
        return self._or()

    def _or(self) -> Expr:
        left = self._and()
        while self._accept("or"):
            left = Binary("or", left, self._and())
        return left

    def _and(self) -> Expr:
        left = self._not()
        while self._accept("and"):
            left = Binary("and", left, self._not())
        return left

    def _not(self) -> Expr:
        if self._accept("not"):
            return Unary("not", self._not())
        return self._comparison()

    def _comparison(self) -> Expr:
        left = self._additive()
        if self._peek().kind in _CMP_OPS:
            op = self._advance().kind
            left = Binary(op, left, self._additive())
            if self._peek().kind in _CMP_OPS:
                tok = self._peek()
                raise ParseError(
                    "comparisons cannot be chained; combine them with 'and'", tok.line, tok.col
                )
        return left

    def _additive(self) -> Expr:
        left = self._term()
        while self._peek().kind in ("+", "-"):
            op = self._advance().kind
            left = Binary(op, left, self._term())
        return left

    def _term(self) -> Expr:
        left = self._unary()
        while self._peek().kind in ("*", "/"):
            op = self._advance().kind
            left = Binary(op, left, self._unary())
        return left

    def _unary(self) -> Expr:
        if self._accept("-"):
            return Unary("-", self._unary())
        return self._primary()

    def _primary(self) -> Expr:
        tok = self._peek()
        kind = tok.kind
        if kind == "NUMBER":
            self._advance()
            return Num(tok.value)  # type: ignore[arg-type]
        if kind == "STRING":
            self._advance()
            return Str(str(tok.value))
        if kind in ("true", "false"):
            self._advance()
            return Bool(kind == "true")
        if kind == "null":
            self._advance()
            return Null()
        if kind == "IDENT":
            self._advance()
            if self._accept("("):
                return Call(tok.text, self._arguments())
            return Field(tok.text)
        if kind == "[":
            self._advance()
            items: list[Expr] = []
            if not self._at("]"):
                items.append(self.expr())
                while self._accept(","):
                    items.append(self.expr())
            self._expect("]", "']'")
            return ListLit(tuple(items))
        if kind == "(":
            self._advance()
            inner = self.expr()
            self._expect(")", "')'")
            return inner
        raise self._error("a value, field name or '('")


def parse(source: str) -> Program:
    """Parse a whole rules file. Raises LexError / ParseError with line+col."""
    return _Parser(tokenize(source)).program()


def parse_expression(source: str) -> Expr:
    """Parse a single expression (handy for tests and the REPL)."""
    parser = _Parser(tokenize(source))
    result = parser.expr()
    if not parser._at("EOF"):  # noqa: SLF001 - same module
        raise parser._error("end of input")  # noqa: SLF001
    return result
