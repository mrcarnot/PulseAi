"""AST node types (the "representation" of the little language).

Every node is an immutable (frozen) dataclass and every collection inside a
node is a tuple, so a parsed program can be shared freely and never changes.

Expression nodes form a recursive data type:

    Expr = Num | Str | Bool | Null | Field | ListLit | Unary | Binary | Call

where Unary, Binary, Call and ListLit contain further Exprs.

Rep invariants (checked in __post_init__)
-----------------------------------------
Rule.priority >= 0 and Rule.actions is non-empty.
Program rule names are NOT required unique here; the static checker reports
duplicates so that all problems can be listed at once.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Union


@dataclass(frozen=True)
class Num:
    value: Union[int, float]


@dataclass(frozen=True)
class Str:
    value: str


@dataclass(frozen=True)
class Bool:
    value: bool


@dataclass(frozen=True)
class Null:
    pass


@dataclass(frozen=True)
class Field:
    """A reference to a field of the event, e.g. `reading_value`."""

    name: str


@dataclass(frozen=True)
class ListLit:
    items: tuple["Expr", ...]


@dataclass(frozen=True)
class Unary:
    op: str  # "not" or "-"
    operand: "Expr"


@dataclass(frozen=True)
class Binary:
    # and, or, ==, !=, <, <=, >, >=, contains, starts_with, matches, in, + - * /
    op: str
    left: "Expr"
    right: "Expr"


@dataclass(frozen=True)
class Call:
    """A call of a built-in function such as `ceil(x)`."""

    name: str
    args: tuple["Expr", ...]


Expr = Union[Num, Str, Bool, Null, Field, ListLit, Unary, Binary, Call]


@dataclass(frozen=True)
class ActionCall:
    """An action such as `dispatch("ambulances", 2)`; arguments are expressions."""

    name: str
    args: tuple[Expr, ...]
    line: int = 0


@dataclass(frozen=True)
class Rule:
    name: str
    priority: int
    condition: Expr
    actions: tuple[ActionCall, ...]
    line: int = 0

    def __post_init__(self) -> None:
        if self.priority < 0:
            raise ValueError(f"rule {self.name!r}: priority must be >= 0")
        if not self.actions:
            raise ValueError(f"rule {self.name!r}: needs at least one action")


@dataclass(frozen=True)
class Program:
    rules: tuple[Rule, ...]


def children(expr: Expr) -> tuple[Expr, ...]:
    """The direct sub-expressions of `expr` (empty for leaves)."""
    if isinstance(expr, Unary):
        return (expr.operand,)
    if isinstance(expr, Binary):
        return (expr.left, expr.right)
    if isinstance(expr, (Call, ListLit)):
        return tuple(expr.args if isinstance(expr, Call) else expr.items)
    return ()


def walk(expr: Expr) -> Iterator[Expr]:
    """Yield `expr` and all of its sub-expressions (pre-order, recursive)."""
    yield expr
    for child in children(expr):
        yield from walk(child)


def fields_used(expr: Expr) -> frozenset[str]:
    """Names of all event fields that `expr` reads."""
    return frozenset(node.name for node in walk(expr) if isinstance(node, Field))


# --- unparse: AST -> source text (a second traversal of the tree) ----------

_PRECEDENCE = {
    "or": 1,
    "and": 2,
    "not": 3,
    "==": 4, "!=": 4, "<": 4, "<=": 4, ">": 4, ">=": 4,
    "contains": 4, "starts_with": 4, "matches": 4, "in": 4,
    "+": 5, "-": 5,
    "*": 6, "/": 6,
    "neg": 7,
}


def _quote(text: str) -> str:
    escaped = (
        text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    )
    return f'"{escaped}"'


def _prec(expr: Expr) -> int:
    if isinstance(expr, Binary):
        return _PRECEDENCE[expr.op]
    if isinstance(expr, Unary):
        return _PRECEDENCE["not"] if expr.op == "not" else _PRECEDENCE["neg"]
    return 10


def unparse(expr: Expr) -> str:
    """Render `expr` back to rule text. parse(unparse(e)) == e for parsed e."""
    if isinstance(expr, Num):
        return repr(expr.value)
    if isinstance(expr, Str):
        return _quote(expr.value)
    if isinstance(expr, Bool):
        return "true" if expr.value else "false"
    if isinstance(expr, Null):
        return "null"
    if isinstance(expr, Field):
        return expr.name
    if isinstance(expr, ListLit):
        return "[" + ", ".join(unparse(i) for i in expr.items) + "]"
    if isinstance(expr, Call):
        return f"{expr.name}(" + ", ".join(unparse(a) for a in expr.args) + ")"
    if isinstance(expr, Unary):
        inner = unparse(expr.operand)
        if _prec(expr.operand) < _prec(expr):
            inner = f"({inner})"
        return f"not {inner}" if expr.op == "not" else f"-{inner}"
    if isinstance(expr, Binary):
        p = _PRECEDENCE[expr.op]
        left, right = unparse(expr.left), unparse(expr.right)
        # Comparisons are non-associative, so both sides need brackets if they
        # are comparisons too; for the others the left side is associative.
        if _prec(expr.left) < p or (p == 4 and _prec(expr.left) == 4):
            left = f"({left})"
        if _prec(expr.right) <= p:
            right = f"({right})"
        return f"{left} {expr.op} {right}"
    raise TypeError(f"not an expression: {expr!r}")
