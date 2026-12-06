import unittest

from bitlab_ta.planner import PlanError, parse_plan

TOOLS = ["lookup_student", "get_task_context", "send_reply"]


class ParsePlanTests(unittest.TestCase):
    def test_valid_plan(self):
        plan = parse_plan('{"intent": "task_question", "steps": ["get_task_context"]}', TOOLS)
        self.assertEqual(plan.intent, "task_question")
        self.assertEqual(plan.steps, ["get_task_context"])

    def test_plan_wrapped_in_prose(self):
        plan = parse_plan('Sure:\n```json\n{"intent": "general", "steps": []}\n```', TOOLS)
        self.assertEqual(plan.intent, "general")

    def test_unknown_intent_is_rejected(self):
        with self.assertRaises(PlanError):
            parse_plan('{"intent": "hack", "steps": []}', TOOLS)

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(PlanError):
            parse_plan('{"intent": "general", "steps": ["delete_students"]}', TOOLS)

    def test_non_json_is_rejected(self):
        with self.assertRaises(PlanError):
            parse_plan("I will look it up", TOOLS)


if __name__ == "__main__":
    unittest.main()
