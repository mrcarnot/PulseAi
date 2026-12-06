"""Lexer: turns rule text into a list of tokens.

Token kinds
-----------
NUMBER, STRING, IDENT, EOF
keywords      -> kind is the keyword itself ("and", "when", ...)
punctuation   -> kind is the symbol itself ("==", "(", ",", ...)

Regular expressions are used for the token shapes (this is where the
"regex" part of the course shows up in the project).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Union

from .errors import LexError

KEYWORDS = frozenset(
    {
        "rule", "when", "then", "priority",
        "and", "or", "not",
        "true", "false", "null",
        "in", "contains", "starts_with", "matches",
    }
)

_TOKEN_RE = re.compile(
    r"""
      (?P<WS>[ \t\r]+)
    | (?P<NL>\n)
    | (?P<COMMENT>\#[^\n]*)
    | (?P<NUMBER>\d+(?:\.\d+)?)
    | (?P<STRING>"(?:[^"\\\n]|\\.)*")
    | (?P<IDENT>[A-Za-z_][A-Za-z0-9_]*)
    | (?P<OP>==|!=|<=|>=|<|>|\+|-|\*|/|\(|\)|\[|\]|,|:|;)
    """,
    re.VERBOSE,
)

_ESCAPES = {"\\": "\\", '"': '"', "n": "\n", "t": "\t"}


@dataclass(frozen=True)
class Token:
    """One lexical unit. `value` is the decoded number/string, else the text."""

    kind: str
    text: str
    value: Union[int, float, str]
    line: int
    col: int


def _unescape(raw: str, line: int, col: int) -> str:
    """Decode the body of a string literal (without the surrounding quotes)."""
    out: list[str] = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        nxt = raw[i + 1]  # the regex guarantees a char follows a backslash
        if nxt not in _ESCAPES:
            raise LexError(f"unknown escape sequence '\\{nxt}'", line, col + i + 1)
        out.append(_ESCAPES[nxt])
        i += 2
    return "".join(out)


def tokenize(source: str) -> list[Token]:
    """Split `source` into tokens, ending with an EOF token.

    Raises LexError (with line/col) on an unknown character, an unterminated
    string, or an unknown escape sequence.
    """
    tokens: list[Token] = []
    pos = 0
    line = 1
    line_start = 0
    n = len(source)

    while pos < n:
        col = pos - line_start + 1
        m = _TOKEN_RE.match(source, pos)
        if m is None:
            if source[pos] == '"':
                raise LexError("unterminated string literal", line, col)
            raise LexError(f"unexpected character {source[pos]!r}", line, col)

        kind = m.lastgroup
        text = m.group()
        pos = m.end()

        if kind == "NL":
            line += 1
            line_start = pos
        elif kind in ("WS", "COMMENT"):
            pass
        elif kind == "NUMBER":
            value: Union[int, float] = float(text) if "." in text else int(text)
            tokens.append(Token("NUMBER", text, value, line, col))
        elif kind == "STRING":
            tokens.append(Token("STRING", text, _unescape(text[1:-1], line, col), line, col))
        elif kind == "IDENT":
            tok_kind = text if text in KEYWORDS else "IDENT"
            tokens.append(Token(tok_kind, text, text, line, col))
        else:  # OP
            tokens.append(Token(text, text, text, line, col))

    tokens.append(Token("EOF", "<end of input>", "<end of input>", line, pos - line_start + 1))
    return tokens
