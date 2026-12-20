"""Recursion in PulseRules: base cases, recursive steps and the depth limit."""

import sys
import unittest

from pulserules.evaluator import evaluate
from pulserules.nodes import Binary, Field, Num, Unary, fields_used, unparse, walk
from pulserules.parser import parse_expression


def nested_not(depth):
    """`not not ... not true` built directly, without the parser."""
    tree = parse_expression("true")
    for _ in range(depth):
        tree = Unary("not", tree)
    return tree


class BaseCaseTests(unittest.TestCase):
    """A leaf ends the recursion: no further calls are needed."""

    def test_leaf_in_every_traversal(self):
        for text, value in [("7", 7), ('"a"', "a"), ("true", True), ("null", None), ("x", 3)]:
            with self.subTest(text=text):
                tree = parse_expression(text)
                self.assertEqual(evaluate(tree, {"x": 3}), value)
                self.assertEqual(list(walk(tree)), [tree])
                self.assertEqual(unparse(tree), text)


class RecursiveStepTests(unittest.TestCase):
    def test_walk_visits_parent_before_children_left_to_right(self):
        tree = parse_expression("a + b * 2")
        self.assertEqual(
            list(walk(tree)),
            [tree, Field("a"), Binary("*", Field("b"), Num(2)), Field("b"), Num(2)],
        )

    def test_one_level_of_each_recursive_shape(self):
        tree = parse_expression("not (max(x, 2) in [1, -(y)])")
        self.assertEqual(fields_used(tree), frozenset({"x", "y"}))
        self.assertEqual(parse_expression(unparse(tree)), tree)
        self.assertIs(evaluate(tree, {"x": 5, "y": 1}), True)


class DepthTests(unittest.TestCase):
    """Each level of nesting uses stack frames, so depth is limited by Python."""

    def test_moderate_nesting_works(self):
        depth = 50
        tree = parse_expression("(" * depth + "1" + ")" * depth)
        self.assertEqual(tree, Num(1))
        self.assertIs(evaluate(nested_not(100), {}), True)

    def test_very_deep_brackets_exceed_the_limit_in_the_parser(self):
        depth = sys.getrecursionlimit()
        with self.assertRaises(RecursionError):
            parse_expression("(" * depth + "1" + ")" * depth)

    def test_very_deep_tree_exceeds_the_limit_in_the_evaluator(self):
        with self.assertRaises(RecursionError):
            evaluate(nested_not(sys.getrecursionlimit() * 2), {})

    def test_a_long_flat_sum_is_parsed_in_a_loop_but_evaluated_recursively(self):
        # "1 + 1 + ... + 1" needs no recursion to parse, but the tree leans left
        # and is as deep as it is long, so evaluating it recurses once per term.
        tree = parse_expression(" + ".join(["1"] * (sys.getrecursionlimit() * 2)))
        with self.assertRaises(RecursionError):
            evaluate(tree, {})


if __name__ == "__main__":
    unittest.main()
