"""Every production in grammar.ebnf has a parser method, and tests reach each one."""

import re
import unittest
from pathlib import Path
from unittest import mock

from pulserules.parser import _Parser, parse

GRAMMAR = Path(__file__).resolve().parent.parent / "grammar.ebnf"

# nonterminal in grammar.ebnf -> the parser method that implements it
METHOD_FOR = {
    "program": "program",
    "rule": "rule",
    "action": "action",
    "expr": "expr",
    "or_expr": "_or",
    "and_expr": "_and",
    "not_expr": "_not",
    "comparison": "_comparison",
    "cmp_op": "_comparison",  # written inline as a set of token kinds
    "additive": "_additive",
    "term": "_term",
    "unary": "_unary",
    "primary": "_primary",
}
TOKENS = {"NUMBER", "STRING", "IDENT", "COMMENT"}  # implemented by the lexer


def productions():
    text = re.sub(r"\(\*.*?\*\)", "", GRAMMAR.read_text(encoding="utf-8"), flags=re.S)
    return set(re.findall(r"^(\w+)\s*=", text, flags=re.M))


class GrammarCoverageTests(unittest.TestCase):
    def test_every_production_has_a_parser_method(self):
        self.assertEqual(productions() - TOKENS, set(METHOD_FOR))
        for method in METHOD_FOR.values():
            self.assertTrue(callable(getattr(_Parser, method, None)), method)

    def test_one_small_program_reaches_every_method(self):
        source = 'rule r priority 1: when not (a + 2 * -b > 1) and c in [1] or d then tag("t");'
        calls = set()

        def recording(name, original):
            def wrapper(self, *args):
                calls.add(name)
                return original(self, *args)
            return wrapper

        patches = [
            mock.patch.object(_Parser, name, recording(name, getattr(_Parser, name)))
            for name in set(METHOD_FOR.values())
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        parse(source)
        self.assertEqual(calls, set(METHOD_FOR.values()))

    def test_every_comparison_operator_in_the_grammar_is_accepted(self):
        text = GRAMMAR.read_text(encoding="utf-8")
        line = re.search(r"^cmp_op\s*=([^;]*);", text, flags=re.M).group(1)
        operators = re.findall(r'"([^"]+)"', line)
        self.assertEqual(len(operators), 10)
        for operator in operators:
            with self.subTest(operator=operator):
                parse(f"rule r: when a {operator} b then ignore();")


if __name__ == "__main__":
    unittest.main()
