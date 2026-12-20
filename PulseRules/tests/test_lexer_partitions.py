"""The lexer's regular expressions, tested by input partitions and their boundaries."""

import unittest

from pulserules.errors import LexError
from pulserules.lexer import tokenize


def kinds_and_values(text):
    return [(t.kind, t.value) for t in tokenize(text)[:-1]]  # drop EOF


class NumberTests(unittest.TestCase):
    def test_integer_and_decimal(self):
        self.assertEqual(kinds_and_values("0 42 2.5"), [("NUMBER", 0), ("NUMBER", 42), ("NUMBER", 2.5)])
        self.assertIsInstance(tokenize("42")[0].value, int)

    def test_a_dot_needs_digits_on_both_sides(self):
        for text in ["1.", ".5", "1.2.3"]:
            with self.subTest(text=text), self.assertRaises(LexError):
                tokenize(text)


class StringTests(unittest.TestCase):
    def test_empty_and_escapes(self):
        self.assertEqual(kinds_and_values('""'), [("STRING", "")])
        self.assertEqual(kinds_and_values(r'"a\"b\\c\n\t"'), [("STRING", 'a"b\\c\n\t')])

    def test_invalid_strings(self):
        for text in ['"open', '"two\nlines"', r'"bad\q"', '"ends with backslash\\"']:
            with self.subTest(text=text), self.assertRaises(LexError):
                tokenize(text)


class NameTests(unittest.TestCase):
    def test_keyword_or_identifier(self):
        self.assertEqual(
            [kind for kind, _ in kinds_and_values("and andy _x x1 When")],
            ["and", "IDENT", "IDENT", "IDENT", "IDENT"],
        )

    def test_a_name_cannot_start_with_a_digit(self):
        self.assertEqual(kinds_and_values("1x"), [("NUMBER", 1), ("IDENT", "x")])


class OperatorTests(unittest.TestCase):
    def test_two_character_operators_win_over_one(self):
        self.assertEqual([k for k, _ in kinds_and_values("<= < == >= > !=")], ["<=", "<", "==", ">=", ">", "!="])

    def test_single_equals_is_not_an_operator(self):
        with self.assertRaises(LexError):
            tokenize("a = 1")


class SkippedTextTests(unittest.TestCase):
    def test_comments_and_blank_lines_are_skipped_and_lines_are_counted(self):
        tokens = tokenize("# note\n\n  x # end")
        self.assertEqual([(t.kind, t.line, t.col) for t in tokens[:-1]], [("IDENT", 3, 3)])


if __name__ == "__main__":
    unittest.main()
