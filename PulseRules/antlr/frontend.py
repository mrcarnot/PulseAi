"""Run the generated ANTLR parser and report errors like the hand-written one.

Import this only after `python antlr/generate.py`.
"""

from __future__ import annotations

from antlr4 import CommonTokenStream, InputStream
from antlr4.error.ErrorListener import ErrorListener

from pulserules.errors import LexError, ParseError

from .generated.PulseRulesLexer import PulseRulesLexer
from .generated.PulseRulesParser import PulseRulesParser


class _Raise(ErrorListener):
    """Stop at the first problem. ANTLR would otherwise print it and recover."""

    def __init__(self, error_type: type) -> None:
        self._error_type = error_type

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        # ANTLR columns start at 0, PulseRules columns at 1.
        raise self._error_type(msg, line, column + 1)


def _parser(source: str) -> PulseRulesParser:
    lexer = PulseRulesLexer(InputStream(source))
    lexer.removeErrorListeners()
    lexer.addErrorListener(_Raise(LexError))
    parser = PulseRulesParser(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(_Raise(ParseError))
    return parser


def program_tree(source: str):
    """Parse tree of a whole rules file. Raises LexError or ParseError."""
    return _parser(source).program()


def expression_tree(source: str):
    """Parse tree of one expression. Raises LexError or ParseError."""
    return _parser(source).singleExpression()
