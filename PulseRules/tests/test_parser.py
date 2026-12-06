import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

from pulserules.errors import ParseError
from pulserules.nodes import Binary, Call, Field, ListLit, Null, Num, Str, Unary, fields_used, unparse
from pulserules.parser import parse, parse_expression

RULES_FILE = Path(__file__).resolve().parent.parent / "rules" / "pulse.rules"


class ExpressionParsingTests(unittest.TestCase):
    def test_and_binds_tighter_than_or(self):
        tree = parse_expression("a or b and c")
        self.assertEqual(tree, Binary("or", Field("a"), Binary("and", Field("b"), Field("c"))))

    def test_multiplication_binds_tighter_than_addition(self):
        tree = parse_expression("1 + 2 * 3")
        self.assertEqual(tree, Binary("+", Num(1), Binary("*", Num(2), Num(3))))

    def test_subtraction_is_left_associative(self):
        tree = parse_expression("10 - 3 - 2")
        self.assertEqual(tree, Binary("-", Binary("-", Num(10), Num(3)), Num(2)))

    def test_brackets_override_precedence(self):
        tree = parse_expression("(1 + 2) * 3")
        self.assertEqual(tree, Binary("*", Binary("+", Num(1), Num(2)), Num(3)))

    def test_comparison_binds_tighter_than_and(self):
        tree = parse_expression("a + 1 > 2 and b")
        self.assertEqual(
            tree, Binary("and", Binary(">", Binary("+", Field("a"), Num(1)), Num(2)), Field("b"))
        )

    def test_not_applies_to_a_whole_comparison(self):
        self.assertEqual(
            parse_expression("not a == 1"), Unary("not", Binary("==", Field("a"), Num(1)))
        )

    def test_call_list_and_null(self):
        self.assertEqual(
            parse_expression('max(1, 2) in [1, "x"] or x == null'),
            Binary(
                "or",
                Binary("in", Call("max", (Num(1), Num(2))), ListLit((Num(1), Str("x")))),
                Binary("==", Field("x"), Null()),
            ),
        )

    def test_chained_comparison_is_rejected(self):
        with self.assertRaises(ParseError):
            parse_expression("1 < x < 5")

    def test_trailing_garbage_is_rejected(self):
        with self.assertRaises(ParseError):
            parse_expression("a b")

    def test_fields_used_collects_every_field(self):
        tree = parse_expression("a + b > c and lower(d) == e")
        self.assertEqual(fields_used(tree), frozenset("abcde"))


class RuleParsingTests(unittest.TestCase):
    SIMPLE = 'rule r priority 7: when x > 1 then tag("t"), ignore();'

    def test_rule_parts(self):
        rule = parse(self.SIMPLE).rules[0]
        self.assertEqual((rule.name, rule.priority), ("r", 7))
        self.assertEqual([a.name for a in rule.actions], ["tag", "ignore"])

    def test_default_priority(self):
        rule = parse('rule r: when true then ignore();').rules[0]
        self.assertEqual(rule.priority, 50)

    def test_missing_semicolon_reports_position(self):
        with self.assertRaises(ParseError) as ctx:
            parse('rule r: when true then ignore()\nrule s: when true then ignore();')
        self.assertEqual(ctx.exception.line, 2)

    def test_missing_then(self):
        with self.assertRaises(ParseError):
            parse("rule r: when true ignore();")

    def test_fractional_priority_is_rejected(self):
        with self.assertRaises(ParseError):
            parse("rule r priority 1.5: when true then ignore();")

    def test_empty_program_is_allowed(self):
        self.assertEqual(parse("# nothing here\n").rules, ())

    def test_ast_is_immutable(self):
        rule = parse(self.SIMPLE).rules[0]
        with self.assertRaises(FrozenInstanceError):
            rule.priority = 1  # type: ignore[misc]

    def test_negative_priority_violates_invariant(self):
        from pulserules.nodes import Bool, Rule

        with self.assertRaises(ValueError):
            Rule("r", -1, Bool(True), ())


class RoundTripTests(unittest.TestCase):
    """parse(unparse(tree)) must give the same tree back."""

    def test_every_condition_in_the_rules_file_round_trips(self):
        program = parse(RULES_FILE.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(program.rules), 10)
        for rule in program.rules:
            with self.subTest(rule=rule.name):
                self.assertEqual(parse_expression(unparse(rule.condition)), rule.condition)
                for action in rule.actions:
                    for arg in action.args:
                        self.assertEqual(parse_expression(unparse(arg)), arg)

    def test_round_trip_keeps_tricky_bracketing(self):
        for text in [
            "a - (b - c)",
            "(a or b) and c",
            "not (a and b)",
            "-(a + b) * 2",
            "(a == b) == c",
            'x matches "a\\"b"',
        ]:
            with self.subTest(text=text):
                tree = parse_expression(text)
                self.assertEqual(parse_expression(unparse(tree)), tree)


if __name__ == "__main__":
    unittest.main()
