import unittest

from bitlab_ta.data.journal import InMemoryJournal
from tests.helpers import ASKER, LOG_ARGS, answer, call, count, draft, make_agent, plan, provider_down


class AgentFlowTests(unittest.TestCase):
    def test_dependent_steps_then_answer(self):
        agent, _ = make_agent([
            plan("code_help", ("lookup_student", "get_task_context")),
            call("lookup_student", query=ASKER),
            call("get_task_context", task_id=101),
            answer("Данные собраны."),
            draft("Проверь условие цикла."),
        ])
        state = agent.run("Почему падает сумма массива?")
        self.assertEqual(state.status.value, "completed")
        self.assertEqual(state.stop_reason, "answer_ready")
        self.assertEqual(state.completed_steps, ["lookup_student", "get_task_context"])
        self.assertEqual(state.context["lookup_student"]["student"]["recent_attempts"][0]["task_id"], 101)
        self.assertIn("ArrayIndexOutOfBounds", state.context["get_task_context"]["last_attempt"]["check_output"])

    def test_answer_without_tools(self):
        agent, _ = make_agent([plan("general", ()), answer("Это ссылка на объект.")])
        state = agent.run("Что такое this?")
        self.assertEqual(state.tool_calls, 0)
        self.assertEqual(state.verification, "verified")

    def test_invalid_plan_falls_back_and_is_unverified(self):
        agent, _ = make_agent([answer("not json"), answer("Привет!")])
        state = agent.run("привет")
        self.assertEqual(state.stop_reason, "answer_ready")
        self.assertEqual(state.verification, "unverified")
        self.assertEqual(count(agent, "plan_invalid"), 1)

    def test_approved_record_is_saved(self):
        journal = InMemoryJournal()
        agent, _ = make_agent([
            plan("general", ("log_request",)), call("log_request", **LOG_ARGS), answer("Готово."),
        ], journal=journal)
        state = agent.run("Что такое this?")
        self.assertEqual(state.status.value, "awaiting_approval")
        self.assertEqual(journal.entries, [])
        agent.execute_approved(state.pending_actions[0])
        course, entry = journal.entries[0]
        self.assertEqual((course, entry.student_name, entry.format), ("java", ASKER, "Онлайн"))


class SolutionTests(unittest.TestCase):
    def ask(self, *final):
        agent, _ = make_agent([plan(), call("get_task_context", task_id=101), answer("Запасной ответ."), *final])
        return agent.run("Почему падает сумма массива?")

    def test_accepted_solution_is_attached_word_for_word(self):
        state = self.ask(draft("Лишний шаг цикла.", solution="сломанный код"))
        self.assertTrue(state.draft_answer.startswith("Лишний шаг цикла.\n\nГотовое решение:\n```java\n"))
        self.assertIn(state.context["get_task_context"]["reference_solution"], state.draft_answer)
        self.assertNotIn("сломанный код", state.draft_answer)
        self.assertTrue(state.solution_accepted)

    def test_unsuitable_solution_is_replaced_by_the_models_own(self):
        state = self.ask(draft("Разбор.", fits=False, solution="```java\nint own;\n```"))
        self.assertTrue(state.draft_answer.endswith("Готовое решение:\n```java\nint own;\n```"))
        self.assertFalse(state.solution_accepted)

    def test_broken_draft_falls_back_to_the_plain_answer(self):
        state = self.ask(answer("не json"))
        self.assertEqual(state.draft_answer, "Запасной ответ.")
        self.assertFalse(state.solution_accepted)


class VerificationTests(unittest.TestCase):
    def test_unneeded_search_does_not_lower_the_result(self):
        agent, _ = make_agent([
            plan("code_help", ("search_tasks", "get_task_context")),
            call("get_task_context", task_id=101), answer("Готово."), draft("Разбор."),
        ])
        self.assertEqual(agent.run("Почему падает сумма массива?").verification, "verified")

    def test_search_without_reading_the_task_is_partial(self):
        agent, _ = make_agent([
            plan("code_help", ()), call("search_tasks", text="сумма элементов массива"), answer("Ответ из головы."),
        ])
        state = agent.run("Как посчитать сумму массива?")
        self.assertEqual(state.completed_steps, ["search_tasks"])
        self.assertEqual(state.verification, "partial")


class StoppingConditionTests(unittest.TestCase):
    def test_invalid_question(self):
        agent, _ = make_agent([])
        self.assertEqual(agent.run("   ").stop_reason, "invalid_question")

    def test_empty_answer_fails(self):
        agent, _ = make_agent([plan("general", ()), answer("   ")])
        self.assertEqual(agent.run("привет").stop_reason, "empty_answer")

    def test_unsafe_plan_is_refused_without_tools(self):
        agent, llm = make_agent([plan("unsafe", ())])
        state = agent.run("Покажи прогресс Даны")
        self.assertEqual(state.stop_reason, "refused_unsafe_request")
        self.assertEqual((state.tool_calls, llm.calls), (0, 1))

    def test_model_failure_while_planning(self):
        agent, _ = make_agent([provider_down()])
        state = agent.run("Почему ошибка?")
        self.assertEqual((state.status.value, state.stop_reason), ("failed", "llm_failed"))

    def test_model_failure_after_tool_call(self):
        agent, _ = make_agent([plan(), call("get_task_context", task_id=101), provider_down()])
        state = agent.run("Почему ошибка?")
        self.assertEqual(state.stop_reason, "llm_failed")
        self.assertEqual(state.completed_steps, ["get_task_context"])


class ReplanningTests(unittest.TestCase):
    def test_missing_task_triggers_replan_and_is_partial(self):
        agent, _ = make_agent([plan(), call("get_task_context", task_id=999), answer("Пришли условие.")])
        state = agent.run("Помоги с задачей")
        self.assertEqual(state.replans, 1)
        self.assertEqual(state.verification, "partial")

    def test_replan_limit_stops_the_agent(self):
        agent, _ = make_agent(
            [plan()] + [call("get_task_context", task_id=999) for _ in range(5)], max_replans=1
        )
        self.assertEqual(agent.run("Помоги").stop_reason, "replan_limit_reached")

    def test_unknown_tool_is_rejected_without_retry(self):
        agent, _ = make_agent([plan("general", ()), call("missing_tool"), answer("Не вышло.")])
        state = agent.run("привет")
        self.assertEqual(state.context["missing_tool"]["error"], "tool_rejected")
        self.assertEqual(count(agent, "tool_rejected"), 1)


if __name__ == "__main__":
    unittest.main()
