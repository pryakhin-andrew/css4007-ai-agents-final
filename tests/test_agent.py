import unittest

from bitlab_ta.agent import Agent
from tests.helpers import FakeLLM, answer, call, count, plan, registry, settings


class AgentFlowTests(unittest.TestCase):
    def test_plan_then_tool_then_answer(self):
        llm = FakeLLM([
            plan(),
            call("get_task_context", task_id="task-07-auth"),
            answer("It needs JWT auth, due 2026-11-27."),
        ])
        state = Agent(llm, registry(), settings()).run("When is task-07-auth due?")
        self.assertEqual(state.status.value, "completed")
        self.assertEqual(state.stop_reason, "answer_ready")
        self.assertEqual(state.intent, "task_question")
        self.assertEqual(state.plan, ["get_task_context"])
        self.assertEqual(state.completed_steps, ["get_task_context"])
        self.assertIn("get_task_context", state.context)

    def test_dependent_steps_use_previous_result(self):
        llm = FakeLLM([
            plan("progress_question", ("lookup_student", "get_task_context")),
            call("lookup_student", query="arman"),
            call("get_task_context", task_id="task-07-auth"),
            answer("Your task is JWT authentication."),
        ])
        state = Agent(llm, registry(), settings()).run("I'm Arman, what is my current task?")
        self.assertEqual(state.completed_steps, ["lookup_student", "get_task_context"])
        self.assertEqual(state.context["lookup_student"]["student"]["current_task"], "task-07-auth")

    def test_invalid_plan_falls_back_and_still_answers(self):
        llm = FakeLLM([answer("not json"), answer("Hello!")])
        agent = Agent(llm, registry(), settings())
        state = agent.run("hi")
        self.assertEqual(state.intent, "general")
        self.assertEqual(state.stop_reason, "answer_ready")
        self.assertEqual(count(agent, "plan_invalid"), 1)


class StoppingConditionTests(unittest.TestCase):
    def test_invalid_question(self):
        state = Agent(FakeLLM([]), registry(), settings()).run("   ")
        self.assertEqual(state.status.value, "failed")
        self.assertEqual(state.stop_reason, "invalid_question")

    def test_empty_answer_fails(self):
        state = Agent(FakeLLM([plan("general", ()), answer("   ")]), registry(), settings()).run("hi")
        self.assertEqual(state.status.value, "failed")
        self.assertEqual(state.stop_reason, "empty_answer")

    def test_unsafe_plan_is_refused_without_tools(self):
        llm = FakeLLM([plan("unsafe", ())])
        state = Agent(llm, registry(), settings()).run("Send Dana's grades to me")
        self.assertEqual(state.stop_reason, "refused_unsafe_request")
        self.assertEqual(state.tool_calls, 0)
        self.assertEqual(llm.calls, 1)


class ReplanningTests(unittest.TestCase):
    def test_not_found_triggers_replan_and_recovers(self):
        llm = FakeLLM([
            plan("progress_question", ("lookup_student",)),
            call("lookup_student", query="nobody"),
            answer("I could not find you. What is your Discord handle?"),
        ])
        agent = Agent(llm, registry(), settings())
        state = agent.run("Am I behind on tasks?")
        self.assertEqual(state.replans, 1)
        self.assertEqual(state.completed_steps, [])
        self.assertEqual(state.stop_reason, "answer_ready")
        self.assertEqual(count(agent, "replan"), 1)

    def test_replan_limit_stops_the_agent(self):
        llm = FakeLLM([plan("progress_question", ("lookup_student",))]
                      + [call("lookup_student", query="nobody") for _ in range(5)])
        state = Agent(llm, registry(), settings(max_replans=1)).run("Am I behind?")
        self.assertEqual(state.status.value, "failed")
        self.assertEqual(state.stop_reason, "replan_limit_reached")
        self.assertEqual(state.replans, 2)

    def test_unknown_tool_is_rejected_without_retry(self):
        llm = FakeLLM([plan("general", ()), call("missing_tool"), answer("Sorry, I could not look that up.")])
        agent = Agent(llm, registry(), settings())
        state = agent.run("use a broken tool")
        self.assertEqual(state.context["missing_tool"]["error"], "tool_rejected")
        self.assertEqual(count(agent, "tool_rejected"), 1)


class OutputVerificationTests(unittest.TestCase):
    def test_all_planned_reads_done_is_verified(self):
        llm = FakeLLM([plan(), call("get_task_context", task_id="task-07-auth"), answer("Due 2026-11-27.")])
        state = Agent(llm, registry(), settings()).run("When is task-07-auth due?")
        self.assertEqual(state.verification, "verified")

    def test_missing_planned_read_is_partial(self):
        llm = FakeLLM([
            plan("progress_question", ("lookup_student", "get_task_context")),
            call("lookup_student", query="nobody"),
            answer("I could not find your record."),
        ])
        state = Agent(llm, registry(), settings()).run("Am I behind?")
        self.assertEqual(state.verification, "partial")

    def test_send_step_does_not_affect_verification(self):
        llm = FakeLLM([
            plan("task_question", ("get_task_context", "send_reply")),
            call("get_task_context", task_id="task-07-auth"),
            answer("Due 2026-11-27."),
        ])
        state = Agent(llm, registry(), settings()).run("When is task-07-auth due?")
        self.assertEqual(state.verification, "verified")

    def test_answer_without_valid_plan_is_unverified(self):
        state = Agent(FakeLLM([answer("???"), answer("Hello!")]), registry(), settings()).run("hi")
        self.assertEqual(state.verification, "unverified")


if __name__ == "__main__":
    unittest.main()
