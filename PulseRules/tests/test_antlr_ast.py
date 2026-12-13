"""The AST built from the ANTLR parse tree must equal the hand parser's AST."""

import random
import unittest
from pathlib import Path

from pulserules.nodes import Binary, Bool, Call, Field, ListLit, Null, Num, Str, Unary, unparse
from pulserules.parser import parse, parse_expression

try:
    from antlr.ast_builder import parse_expression_with_antlr, parse_with_antlr
except ImportError:  # runtime not installed, or antlr/generate.py not run yet
    parse_with_antlr = parse_expression_with_antlr = None

RULES_FILE = Path(__file__).resolve().parent.parent / "rules" / "pulse.rules"

BINARY_OPS = [
    "or", "and", "==", "!=", "<", "<=", ">", ">=",
    "contains", "starts_with", "matches", "in", "+", "-", "*", "/",
]


def random_expression(rng, depth):
    """A random AST, at most `depth` operators deep."""
    if depth == 0 or rng.random() < 0.25:
        return rng.choice([
            Num(7), Num(2.5), Str('a "b" \\ c\n'), Bool(True), Bool(False), Null(), Field("x"),
        ])
    kind = rng.choice(["binary", "binary", "binary", "not", "minus", "call", "list"])
    if kind == "binary":
        return Binary(
            rng.choice(BINARY_OPS),
            random_expression(rng, depth - 1),
            random_expression(rng, depth - 1),
        )
    if kind == "not":
        return Unary("not", random_expression(rng, depth - 1))
    if kind == "minus":
        return Unary("-", random_expression(rng, depth - 1))
    items = tuple(random_expression(rng, depth - 1) for _ in range(rng.randint(0, 2)))
    return Call("max", items) if kind == "call" else ListLit(items)


@unittest.skipIf(parse_with_antlr is None, "ANTLR parser not generated")
class SameTreeTests(unittest.TestCase):
    def test_rules_file_gives_the_same_program(self):
        source = RULES_FILE.read_text(encoding="utf-8")
        # Equality covers names, priorities, conditions, actions and line numbers.
        self.assertEqual(parse_with_antlr(source), parse(source))

    def test_random_expressions_give_the_same_tree(self):
        rng = random.Random(2026)
        for _ in range(500):
            text = unparse(random_expression(rng, 4))
            self.assertEqual(parse_expression_with_antlr(text), parse_expression(text), text)

    def test_brackets_are_in_the_parse_tree_but_not_in_the_ast(self):
        self.assertEqual(parse_expression_with_antlr("((x))"), Field("x"))


if __name__ == "__main__":
    unittest.main()
