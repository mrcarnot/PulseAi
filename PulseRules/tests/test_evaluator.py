import unittest

from pulserules.errors import EvalError
from pulserules.evaluator import RuleEngine, evaluate
from pulserules.parser import parse_expression


def ev(text, event=None):
    return evaluate(parse_expression(text), event or {})


class ExpressionTests(unittest.TestCase):
    def test_arithmetic_and_precedence(self):
        self.assertEqual(ev("1 + 2 * 3"), 7)
        self.assertEqual(ev("(1 + 2) * 3"), 9)
        self.assertEqual(ev("7 / 2"), 3.5)
        self.assertEqual(ev("-(2 + 3)"), -5)

    def test_division_by_zero_is_an_eval_error(self):
        with self.assertRaises(EvalError):
            ev("1 / 0")

    def test_missing_field_is_null(self):
        self.assertIsNone(ev("x"))
        self.assertTrue(ev("x == null"))
        self.assertFalse(ev("x != null"))

    def test_null_makes_ordering_false_and_arithmetic_null(self):
        self.assertFalse(ev("x > 1"))
        self.assertFalse(ev("x <= 1"))
        self.assertIsNone(ev("x + 1"))
        self.assertFalse(ev("x matches \"a\""))
        self.assertFalse(ev("x contains \"a\""))
        self.assertFalse(ev("x starts_with \"a\""))

    def test_and_or_short_circuit(self):
        # right side would raise (string compared with number) if it were evaluated
        self.assertFalse(ev('false and name > 3', {"name": "bob"}))
        self.assertTrue(ev('true or name > 3', {"name": "bob"}))

    def test_type_mismatch_is_an_eval_error(self):
        with self.assertRaises(EvalError):
            ev('name > 3', {"name": "bob"})
        with self.assertRaises(EvalError):
            ev('1 and true')

    def test_text_operators(self):
        event = {"t": "Fire near the MARKET"}
        self.assertTrue(ev('t contains "MARKET"', event))
        self.assertFalse(ev('t contains "market"', event))
        self.assertTrue(ev('lower(t) contains "market"', event))
        self.assertTrue(ev('t starts_with "Fire"', event))
        self.assertTrue(ev('t matches "(?i)fire|flood"', event))
        self.assertFalse(ev('t matches "^market"', event))

    def test_in_and_list_contains(self):
        self.assertTrue(ev('x in ["a", "b"]', {"x": "b"}))
        self.assertFalse(ev('x in ["a", "b"]', {"x": "c"}))
        self.assertTrue(ev('["a", "b"] contains "a"'))

    def test_booleans_are_not_numbers(self):
        self.assertFalse(ev("true == 1"))

    def test_builtin_functions(self):
        self.assertEqual(ev("ceil(2.1)"), 3)
        self.assertEqual(ev("max(2, 9)"), 9)
        self.assertEqual(ev("min(2, 9)"), 2)
        self.assertEqual(ev("abs(-4)"), 4)
        self.assertEqual(ev('len("abc")'), 3)
        self.assertIsNone(ev("ceil(x)"))


class EngineTests(unittest.TestCase):
    def test_priority_decides_order_then_file_order(self):
        engine = RuleEngine.from_source(
            'rule low priority 1: when true then tag("l");\n'
            'rule high priority 9: when true then tag("h");\n'
            'rule mid_a priority 5: when true then tag("a");\n'
            'rule mid_b priority 5: when true then tag("b");'
        )
        self.assertEqual(engine.rule_names, ("high", "mid_a", "mid_b", "low"))
        self.assertEqual(engine.decide({}).fired, ("high", "mid_a", "mid_b", "low"))

    def test_identical_actions_are_kept_once(self):
        engine = RuleEngine.from_source(
            'rule a: when true then notify("ops");\nrule b: when true then notify("ops");'
        )
        decision = engine.decide({})
        self.assertEqual(decision.fired, ("a", "b"))
        self.assertEqual(len(decision.actions), 1)

    def test_dispatch_of_one_resource_is_merged_by_max(self):
        engine = RuleEngine.from_source(
            'rule a priority 9: when true then dispatch("ambulances", 1);\n'
            'rule b priority 5: when true then dispatch("ambulances", 4), dispatch("doctors", 2);\n'
            'rule c priority 1: when true then dispatch("ambulances", 2);'
        )
        actions = [(a.name, a.args) for a in engine.decide({}).actions]
        self.assertEqual(
            actions, [("dispatch", ("ambulances", 4)), ("dispatch", ("doctors", 2))]
        )

    def test_highest_escalation_level_wins(self):
        engine = RuleEngine.from_source(
            'rule a: when true then escalate("HIGH");\nrule b: when true then escalate("MEDIUM");'
        )
        self.assertEqual(engine.decide({}).level, "HIGH")

    def test_no_match_gives_an_empty_decision(self):
        decision = RuleEngine.from_source('rule a: when false then escalate("LOW");').decide({})
        self.assertEqual((decision.fired, decision.actions, decision.level), ((), (), None))
        self.assertFalse(decision.ignored)

    def test_ignore_only_counts_when_nothing_actionable_fired(self):
        engine = RuleEngine.from_source(
            'rule skip priority 1: when true then ignore();\n'
            'rule act priority 9: when flag then notify("ops");'
        )
        self.assertTrue(engine.decide({"flag": False}).ignored)
        self.assertFalse(engine.decide({"flag": True}).ignored)

    def test_tags_do_not_make_an_event_actionable(self):
        engine = RuleEngine.from_source('rule a: when true then tag("x"), ignore();')
        self.assertTrue(engine.decide({}).ignored)

    def test_a_failing_rule_is_recorded_and_others_still_run(self):
        engine = RuleEngine.from_source(
            'rule broken priority 9: when name > 3 then escalate("HIGH");\n'
            'rule fine priority 1: when true then tag("ok");'
        )
        decision = engine.decide({"name": "bob"})
        self.assertEqual(decision.fired, ("fine",))
        self.assertEqual(decision.errors[0][0], "broken")
        self.assertIsNone(decision.level)

    def test_a_rule_with_a_bad_action_fires_nothing_from_that_rule(self):
        engine = RuleEngine.from_source(
            'rule r: when true then notify("ops"), dispatch("beds", ceil(1 / 0));'
        )
        decision = engine.decide({})
        self.assertEqual(decision.fired, ())
        self.assertEqual(decision.actions, ())
        self.assertEqual(len(decision.errors), 1)

    def test_dispatch_count_must_be_a_whole_non_negative_number(self):
        engine = RuleEngine.from_source('rule r: when true then dispatch("beds", n);')
        self.assertEqual(engine.decide({"n": 3}).actions[0].args, ("beds", 3))
        self.assertEqual(engine.decide({"n": 3.0}).actions[0].args, ("beds", 3))
        for bad in (2.5, -1, None, "3"):
            with self.subTest(n=bad):
                self.assertEqual(len(engine.decide({"n": bad}).errors), 1)

    def test_engine_rejects_a_program_that_fails_the_checker(self):
        from pulserules.errors import RuleCheckError

        with self.assertRaises(RuleCheckError):
            RuleEngine.from_source("rule r: when true then explode();")

    def test_decide_does_not_change_the_event(self):
        event = {"origin": "X", "n": 1}
        before = dict(event)
        RuleEngine.from_source('rule r: when true then tag("t");').decide(event)
        self.assertEqual(event, before)


if __name__ == "__main__":
    unittest.main()
