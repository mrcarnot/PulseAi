"""Exception types for PulseRules.

All errors derive from PulseRulesError so callers can catch one type.
Errors that come from the rule *text* carry a line and column.
"""

from __future__ import annotations


class PulseRulesError(Exception):
    """Base class for every error raised by this package."""


class SourceError(PulseRulesError):
    """An error located at a line/column of the rules source text."""

    def __init__(self, message: str, line: int, col: int) -> None:
        super().__init__(f"line {line}, col {col}: {message}")
        self.message = message
        self.line = line
        self.col = col


class LexError(SourceError):
    """The text contains something that is not a valid token."""


class ParseError(SourceError):
    """The tokens do not follow the grammar."""


class RuleCheckError(PulseRulesError):
    """The rules parse, but break a static rule (unknown action, bad arity...)."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = list(problems)


class EvalError(PulseRulesError):
    """A rule could not be evaluated for one event (e.g. type mismatch)."""
