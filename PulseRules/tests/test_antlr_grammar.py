"""The ANTLR grammar and the hand-written parser must accept the same language."""

import random
import unittest
from pathlib import Path

from pulserules.errors import LexError, ParseError
from pulserules.parser import parse, parse_expression

try:
    from antlr.frontend import expression_tree, program_tree
except ImportError:  # runtime not installed, or antlr/generate.py not run yet
    program_tree = expression_tree = None

RULES_FILE = Path(__file__).resolve().parent.parent / "rules" / "pulse.rules"

BAD_PROGRAMS = [
    "rule r: when true ignore();",                        # missing then
    "rule r: when true then ignore()",                    # missing semicolon
    "rule r: when true then ;",                           # no action
    "rule r: when then ignore();",                        # no condition
    "rule : when true then ignore();",                    # no name
    "rule r priority 1.5: when true then ignore();",      # fractional priority
    "rule r priority x: when true then ignore();",
    "rule rule: when true then ignore();",                # keyword as name
    "rule r: when 1 < x < 5 then ignore();",              # chained comparison
    "rule r: when a b then ignore();",
    "rule r: when (a then ignore();",
    'rule r: when "open then ignore();',                  # unterminated string
    'rule r: when "a\\q" == x then ignore();',            # unknown escape
    "rule r: when a & b then ignore();",                  # unknown character
    "rule r: when [1,] == x then ignore();",
    "nonsense",
]

FRAGMENTS = [
    "a", "b", "1", "2.5", '"x"', "true", "false", "null", "and", "or", "not",
    "==", "!=", "<", "<=", ">", ">=", "in", "contains", "starts_with", "matches",
    "+", "-", "*", "/", "(", ")", "[", "]", ",",
]


def accepts(parse_function, text):
    try:
        parse_function(text)
    except (LexError, ParseError):
        return False
    return True


@unittest.skipIf(program_tree is None, "ANTLR parser not generated")
class SameLanguageTests(unittest.TestCase):
    def test_rules_file_is_accepted(self):
        source = RULES_FILE.read_text(encoding="utf-8")
        tree = program_tree(source)
        self.assertEqual(len(tree.ruleDecl()), len(parse(source).rules))

    def test_bad_programs_are_rejected_by_both(self):
        for text in BAD_PROGRAMS:
            with self.subTest(text=text):
                self.assertFalse(accepts(parse, text), "hand-written parser accepted it")
                self.assertFalse(accepts(program_tree, text), "ANTLR parser accepted it")

    def test_empty_program_is_accepted_by_both(self):
        for text in ["", "   \n", "# only a comment"]:
            with self.subTest(text=text):
                self.assertTrue(accepts(parse, text))
                self.assertTrue(accepts(program_tree, text))

    def test_random_token_sequences_give_the_same_verdict(self):
        rng = random.Random(314)  # fixed seed: a failure can be repeated
        accepted = 0
        for _ in range(3000):
            text = " ".join(rng.choice(FRAGMENTS) for _ in range(rng.randint(1, 7)))
            expected = accepts(parse_expression, text)
            accepted += expected
            self.assertEqual(accepts(expression_tree, text), expected, repr(text))
        self.assertGreater(accepted, 100, "too few valid samples to mean anything")

    def test_non_ascii_digits_are_the_one_known_difference(self):
        # lexer.py uses \d, which also matches digits such as Arabic-Indic ones.
        # grammar.ebnf means 0-9, which is what the ANTLR grammar does.
        text = "١ == 1"
        self.assertTrue(accepts(parse_expression, text))
        self.assertFalse(accepts(expression_tree, text))


if __name__ == "__main__":
    unittest.main()
