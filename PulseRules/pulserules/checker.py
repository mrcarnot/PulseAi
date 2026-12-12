"""Static checker: finds mistakes in a parsed program *before* any event runs.

This is the "static checking" of the little language. It reports every
problem at once (not just the first), each with the rule name and line.

Checks
------
* duplicate rule names
* unknown action names and wrong number of arguments
* escalate / dispatch / request / notify / tag need a *literal* string for the
  name argument (so every action is auditable by reading the rules file)
* escalate level, dispatch resource and request task must be in the allowed sets
* unknown built-in functions and wrong number of arguments
* `matches` needs a literal pattern that compiles as a regular expression
"""

from __future__ import annotations

import re

from .errors import RuleCheckError
from .nodes import ActionCall, Binary, Call, Expr, Program, Rule, Str, walk

LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
# Same resource names as the Flink allocation UDF in CitizenCaseAnalysis.
RESOURCES = ("ambulances", "fire_trucks", "doctors", "nurses", "beds")
# Names of the tasks the ADK agents can perform.
TASKS = ("damage_analysis", "human_detection")

# action name -> number of arguments
ACTION_ARITY = {
    "escalate": 1,
    "notify": 1,
    "dispatch": 2,
    "request": 1,
    "tag": 1,
    "ignore": 0,
}
# built-in function name -> number of arguments
FUNCTION_ARITY = {"lower": 1, "len": 1, "abs": 1, "ceil": 1, "min": 2, "max": 2}

_ALLOWED_LITERALS = {
    ("escalate", 0): LEVELS,
    ("dispatch", 0): RESOURCES,
    ("request", 0): TASKS,
}


def _check_expr(expr: Expr, where: str, problems: list[str]) -> None:
    for node in walk(expr):
        if isinstance(node, Call):
            arity = FUNCTION_ARITY.get(node.name)
            if arity is None:
                problems.append(f"{where}: unknown function {node.name!r}")
            elif arity != len(node.args):
                problems.append(
                    f"{where}: {node.name}() takes {arity} argument(s), got {len(node.args)}"
                )
        elif isinstance(node, Binary) and node.op == "matches":
            if not isinstance(node.right, Str):
                problems.append(f"{where}: 'matches' needs a literal pattern string")
            else:
                try:
                    re.compile(node.right.value)
                except re.error as exc:
                    problems.append(f"{where}: invalid regular expression ({exc})")


def _check_action(action: ActionCall, rule: Rule, problems: list[str]) -> None:
    where = f"rule {rule.name!r} (line {action.line or rule.line})"
    arity = ACTION_ARITY.get(action.name)
    if arity is None:
        problems.append(f"{where}: unknown action {action.name!r}")
        return
    if arity != len(action.args):
        problems.append(
            f"{where}: {action.name}() takes {arity} argument(s), got {len(action.args)}"
        )
        return
    if action.args:
        first = action.args[0]
        if not isinstance(first, Str):
            problems.append(f"{where}: first argument of {action.name}() must be a string literal")
        else:
            allowed = _ALLOWED_LITERALS.get((action.name, 0))
            if allowed is not None and first.value not in allowed:
                problems.append(
                    f"{where}: {first.value!r} is not valid for {action.name}() "
                    f"(allowed: {', '.join(allowed)})"
                )
    for arg in action.args:
        _check_expr(arg, where, problems)


def check(program: Program) -> list[str]:
    """Return a list of human-readable problems (empty list = program is fine)."""
    problems: list[str] = []
    seen: dict[str, int] = {}
    for rule in program.rules:
        where = f"rule {rule.name!r} (line {rule.line})"
        if rule.name in seen:
            problems.append(f"{where}: duplicate rule name (first defined on line {seen[rule.name]})")
        else:
            seen[rule.name] = rule.line
        _check_expr(rule.condition, where, problems)
        for action in rule.actions:
            _check_action(action, rule, problems)
    return problems


def validate(program: Program) -> Program:
    """Return `program` unchanged if it is fine, otherwise raise RuleCheckError."""
    problems = check(program)
    if problems:
        raise RuleCheckError(problems)
    return program
