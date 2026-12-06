"""PulseRules: a small external DSL for triaging PulseAI events.

    from pulserules import RuleEngine
    engine = RuleEngine.from_file("rules/pulse.rules")
    decision = engine.decide({"origin": "SENSOR_ALERT", "reading_value": 548.7})
"""

from .adapters import event_from_allocation, event_from_case_row, event_from_trigger_row
from .checker import check, validate
from .errors import EvalError, LexError, ParseError, PulseRulesError, RuleCheckError
from .evaluator import Action, Decision, RuleEngine, evaluate
from .nodes import Program, Rule, fields_used, unparse
from .parser import parse, parse_expression

__all__ = [
    "Action", "Decision", "EvalError", "LexError", "ParseError", "Program",
    "PulseRulesError", "Rule", "RuleCheckError", "RuleEngine", "check",
    "evaluate", "event_from_allocation", "event_from_case_row",
    "event_from_trigger_row", "fields_used", "parse", "parse_expression",
    "unparse", "validate",
]
