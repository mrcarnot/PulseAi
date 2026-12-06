import unittest

from pulserules.errors import LexError
from pulserules.lexer import tokenize


def kinds(source):
    return [t.kind for t in tokenize(source)]


class LexerTests(unittest.TestCase):
    def test_empty_input_gives_only_eof(self):
        self.assertEqual(kinds(""), ["EOF"])

    def test_keywords_identifiers_numbers_and_operators(self):
        self.assertEqual(
            kinds("when reading_value >= 5.5 and x"),
            ["when", "IDENT", ">=", "NUMBER", "and", "IDENT", "EOF"],
        )

    def test_numbers_are_int_or_float(self):
        toks = tokenize("7 7.5")
        self.assertEqual((toks[0].value, type(toks[0].value)), (7, int))
        self.assertEqual((toks[1].value, type(toks[1].value)), (7.5, float))

    def test_string_escapes_are_decoded(self):
        tok = tokenize(r'"a\"b\\c\n"')[0]
        self.assertEqual(tok.value, 'a"b\\c\n')

    def test_comments_and_whitespace_are_skipped(self):
        self.assertEqual(kinds("# only a comment\n  x # trailing\n"), ["IDENT", "EOF"])

    def test_positions_are_line_and_column(self):
        toks = tokenize("a\n  bb")
        self.assertEqual((toks[0].line, toks[0].col), (1, 1))
        self.assertEqual((toks[1].line, toks[1].col), (2, 3))

    def test_unknown_character_reports_position(self):
        with self.assertRaises(LexError) as ctx:
            tokenize("a\n  @")
        self.assertEqual((ctx.exception.line, ctx.exception.col), (2, 3))

    def test_unterminated_string(self):
        with self.assertRaises(LexError) as ctx:
            tokenize('x == "abc')
        self.assertIn("unterminated", str(ctx.exception))

    def test_unknown_escape(self):
        with self.assertRaises(LexError):
            tokenize(r'"\q"')

    def test_keyword_prefix_is_still_an_identifier(self):
        # "android" starts with "and" but is a plain field name
        self.assertEqual(kinds("android"), ["IDENT", "EOF"])


if __name__ == "__main__":
    unittest.main()
