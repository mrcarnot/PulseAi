"""Semantics: what the rules *mean* when run against an event.

`evaluate` walks the expression tree recursively. `RuleEngine.decide` runs all
rules against one event and returns an immutable `Decision`.

Semantics summary
-----------------
* An event is a flat dict, e.g. {"origin": "SENSOR_ALERT", "reading_value": 548.7}.
* A missing field reads as null. Arithmetic with null gives null. Ordering,
  `contains`, `starts_with`, `matches` with null give false. `==`/`!=` work
  with null (`x == null` tests for a missing field).
* `and` / `or` short-circuit, so `x != null and x > 5` is safe.
* A rule whose condition or actions raise an EvalError (type mismatch, divide
  by zero, bad dispatch count) does NOT fire; the error is recorded in
  Decision.errors and the other rules still run.
* All firing rules contribute actions, in order of priority (high first), then
  file order. Identical actions are kept once. `dispatch` of the same resource
  from several rules is merged by taking the largest count (rules describe the
  same need; summing would double-send).
* Decision.level is the highest `escalate` level. Decision.ignored is true
  when `ignore()` fired and nothing actionable (escalate/notify/dispatch/
  request) fired.

The engine holds no mutable state besides a regex cache, so one engine may be
used from many threads.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Optional, Union

from .checker import LEVELS, validate
from .errors import EvalError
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
from .parser import parse

_ACTIONABLE = frozenset({"escalate", "notify", "dispatch", "request"})


@dataclass(frozen=True)
class Action:
    """A concrete action produced by a rule, with evaluated arguments."""

    name: str
    args: tuple[Any, ...]

    def __str__(self) -> str:
        return f"{self.name}({', '.join(repr(a) for a in self.args)})"


@dataclass(frozen=True)
class Decision:
    """The result of running all rules on one event."""

    fired: tuple[str, ...]
    actions: tuple[Action, ...]
    level: Optional[str]
    ignored: bool
    errors: tuple[tuple[str, str], ...]

    def explain(self) -> str:
        lines = [f"fired:   {', '.join(self.fired) or '-'}"]
        lines.append(f"level:   {self.level or '-'}{'  (ignored)' if self.ignored else ''}")
        lines.append("actions: " + ("; ".join(str(a) for a in self.actions) or "-"))
        for rule, message in self.errors:
            lines.append(f"error in {rule}: {message}")
        return "\n".join(lines)


# --- expression evaluation (recursive) --------------------------------------

@lru_cache(maxsize=256)
def _regex(pattern: str) -> "re.Pattern[str]":
    return re.compile(pattern)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _equals(a: Any, b: Any) -> bool:
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return a == b


def _need_bool(value: Any, what: str) -> bool:
    if not isinstance(value, bool):
        raise EvalError(f"{what} must be true/false, got {value!r}")
    return value


def _compare(op: str, a: Any, b: Any) -> bool:
    if a is None or b is None:
        return False
    if _is_number(a) and _is_number(b):
        pass
    elif isinstance(a, str) and isinstance(b, str):
        pass
    else:
        raise EvalError(f"cannot compare {a!r} {op} {b!r}")
    if op == "<":
        return a < b
    if op == "<=":
        return a <= b
    if op == ">":
        return a > b
    return a >= b


def _arith(op: str, a: Any, b: Any) -> Any:
    if a is None or b is None:
        return None
    if not (_is_number(a) and _is_number(b)):
        raise EvalError(f"arithmetic needs numbers, got {a!r} {op} {b!r}")
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if b == 0:
        raise EvalError("division by zero")
    return a / b


def _call(name: str, args: list[Any]) -> Any:
    if any(a is None for a in args):
        return None
    if name == "lower":
        if not isinstance(args[0], str):
            raise EvalError(f"lower() needs a string, got {args[0]!r}")
        return args[0].lower()
    if name == "len":
        if not isinstance(args[0], (str, list)):
            raise EvalError(f"len() needs a string or list, got {args[0]!r}")
        return len(args[0])
    if not all(_is_number(a) for a in args):
        raise EvalError(f"{name}() needs numbers, got {args!r}")
    if name == "abs":
        return abs(args[0])
    if name == "ceil":
        return math.ceil(args[0])
    if name == "min":
        return min(args)
    return max(args)  # "max"; the checker guarantees the name is known


def evaluate(expr: Expr, event: Mapping[str, Any]) -> Any:
    """Evaluate `expr` for `event`. Recursion follows the shape of the tree."""
    if isinstance(expr, (Num, Str, Bool)):
        return expr.value
    if isinstance(expr, Null):
        return None
    if isinstance(expr, Field):
        return event.get(expr.name)
    if isinstance(expr, ListLit):
        return [evaluate(item, event) for item in expr.items]
    if isinstance(expr, Call):
        return _call(expr.name, [evaluate(a, event) for a in expr.args])
    if isinstance(expr, Unary):
        value = evaluate(expr.operand, event)
        if expr.op == "not":
            return not _need_bool(value, "'not' operand")
        if value is None:
            return None
        if not _is_number(value):
            raise EvalError(f"unary '-' needs a number, got {value!r}")
        return -value
    if isinstance(expr, Binary):
        return _evaluate_binary(expr, event)
    raise TypeError(f"not an expression: {expr!r}")


def _evaluate_binary(expr: Binary, event: Mapping[str, Any]) -> Any:
    op = expr.op
    if op == "and":
        if not _need_bool(evaluate(expr.left, event), "'and' operand"):
            return False
        return _need_bool(evaluate(expr.right, event), "'and' operand")
    if op == "or":
        if _need_bool(evaluate(expr.left, event), "'or' operand"):
            return True
        return _need_bool(evaluate(expr.right, event), "'or' operand")

    left = evaluate(expr.left, event)
    right = evaluate(expr.right, event)

    if op == "==":
        return _equals(left, right)
    if op == "!=":
        return not _equals(left, right)
    if op in ("<", "<=", ">", ">="):
        return _compare(op, left, right)
    if op in ("+", "-", "*", "/"):
        return _arith(op, left, right)
    if op == "in":
        if not isinstance(right, list):
            raise EvalError(f"'in' needs a list on the right, got {right!r}")
        return any(_equals(left, item) for item in right)
    # remaining operators work on text; null on the left means "no match"
    if left is None:
        return False
    if op == "contains":
        if isinstance(left, list):
            return any(_equals(item, right) for item in left)
        if isinstance(left, str) and isinstance(right, str):
            return right in left
        raise EvalError(f"cannot test {left!r} contains {right!r}")
    if op == "starts_with":
        if isinstance(left, str) and isinstance(right, str):
            return left.startswith(right)
        raise EvalError(f"cannot test {left!r} starts_with {right!r}")
    if op == "matches":
        if not isinstance(left, str) or not isinstance(right, str):
            raise EvalError(f"'matches' needs text, got {left!r} matches {right!r}")
        return _regex(right).search(left) is not None
    raise TypeError(f"unknown operator {op!r}")


# --- running the rules ------------------------------------------------------

def _build_action(call: ActionCall, event: Mapping[str, Any]) -> Action:
    values = tuple(evaluate(arg, event) for arg in call.args)
    if call.name == "dispatch":
        count = values[1]
        if not _is_number(count):
            raise EvalError(f"dispatch count must be a number, got {count!r}")
        if isinstance(count, float):
            if not count.is_integer():
                raise EvalError(f"dispatch count must be a whole number, got {count!r}; use ceil()")
            count = int(count)
        if count < 0:
            raise EvalError(f"dispatch count must not be negative, got {count}")
        values = (values[0], count)
    return Action(call.name, values)


def _merge_actions(actions: list[Action]) -> tuple[Action, ...]:
    """Drop exact duplicates; merge dispatches of one resource by max count."""
    merged: list[Action] = []
    dispatch_at: dict[str, int] = {}
    for action in actions:
        if action.name == "dispatch":
            resource, count = action.args
            if resource in dispatch_at:
                i = dispatch_at[resource]
                if count > merged[i].args[1]:
                    merged[i] = action
                continue
            dispatch_at[resource] = len(merged)
        elif action in merged:
            continue
        merged.append(action)
    return tuple(merged)


class RuleEngine:
    """Runs a validated program on events. Immutable after construction."""

    def __init__(self, program: Program) -> None:
        validate(program)
        indexed = list(enumerate(program.rules))
        indexed.sort(key=lambda pair: (-pair[1].priority, pair[0]))
        self._rules: tuple[Rule, ...] = tuple(rule for _, rule in indexed)

    @classmethod
    def from_source(cls, text: str) -> "RuleEngine":
        return cls(parse(text))

    @classmethod
    def from_file(cls, path: Union[str, Path]) -> "RuleEngine":
        return cls.from_source(Path(path).read_text(encoding="utf-8"))

    @property
    def rule_names(self) -> tuple[str, ...]:
        """Rule names in the order they are applied (priority, then file order)."""
        return tuple(rule.name for rule in self._rules)

    def decide(self, event: Mapping[str, Any]) -> Decision:
        fired: list[str] = []
        collected: list[Action] = []
        errors: list[tuple[str, str]] = []

        for rule in self._rules:
            try:
                condition = evaluate(rule.condition, event)
                if not _need_bool(condition, "rule condition"):
                    continue
                actions = [_build_action(call, event) for call in rule.actions]
            except EvalError as exc:
                errors.append((rule.name, str(exc)))
                continue
            fired.append(rule.name)
            collected.extend(actions)

        actions_final = _merge_actions(collected)
        levels = [a.args[0] for a in actions_final if a.name == "escalate"]
        level = max(levels, key=LEVELS.index) if levels else None
        has_ignore = any(a.name == "ignore" for a in actions_final)
        actionable = any(a.name in _ACTIONABLE for a in actions_final)
        return Decision(
            fired=tuple(fired),
            actions=actions_final,
            level=level,
            ignored=has_ignore and not actionable,
            errors=tuple(errors),
        )
