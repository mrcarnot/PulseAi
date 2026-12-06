import unittest
from pathlib import Path

from pulserules.checker import check, validate
from pulserules.errors import RuleCheckError
from pulserules.parser import parse

RULES_FILE = Path(__file__).resolve().parent.parent / "rules" / "pulse.rules"


def problems(source):
    return check(parse(source))


class CheckerTests(unittest.TestCase):
    def test_the_shipped_rules_file_is_clean(self):
        self.assertEqual(check(parse(RULES_FILE.read_text(encoding="utf-8"))), [])

    def test_duplicate_rule_name(self):
        found = problems('rule a: when true then ignore();\nrule a: when true then ignore();')
        self.assertEqual(len(found), 1)
        self.assertIn("duplicate rule name", found[0])

    def test_unknown_action(self):
        self.assertIn("unknown action", problems('rule a: when true then explode();')[0])

    def test_wrong_action_arity(self):
        self.assertIn("takes 2 argument", problems('rule a: when true then dispatch("beds");')[0])

    def test_invalid_escalation_level(self):
        found = problems('rule a: when true then escalate("PANIC");')
        self.assertIn("not valid for escalate", found[0])

    def test_invalid_resource(self):
        found = problems('rule a: when true then dispatch("helicopters", 1);')
        self.assertIn("not valid for dispatch", found[0])

    def test_invalid_task(self):
        self.assertIn("not valid for request", problems('rule a: when true then request("magic");')[0])

    def test_action_name_must_be_a_literal(self):
        found = problems("rule a: when true then notify(group);")
        self.assertIn("must be a string literal", found[0])

    def test_unknown_function_and_arity(self):
        self.assertIn("unknown function", problems("rule a: when sqrt(x) > 1 then ignore();")[0])
        self.assertIn("takes 2 argument", problems("rule a: when min(x) > 1 then ignore();")[0])

    def test_bad_regular_expression(self):
        found = problems('rule a: when x matches "(" then ignore();')
        self.assertIn("invalid regular expression", found[0])

    def test_matches_needs_a_literal_pattern(self):
        found = problems("rule a: when x matches y then ignore();")
        self.assertIn("literal pattern", found[0])

    def test_all_problems_are_reported_together(self):
        found = problems('rule a: when true then explode(), escalate("PANIC");')
        self.assertEqual(len(found), 2)

    def test_validate_raises_with_the_problem_list(self):
        with self.assertRaises(RuleCheckError) as ctx:
            validate(parse('rule a: when true then explode();'))
        self.assertEqual(len(ctx.exception.problems), 1)


if __name__ == "__main__":
    unittest.main()
