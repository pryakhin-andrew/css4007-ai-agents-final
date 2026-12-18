import unittest

from bitlab_ta.data.bitlab import html_to_text, parse_stream
from bitlab_ta.data.journal import InMemoryJournal
from bitlab_ta.data.lms import match_tasks, mentions_author, typical_solution
from bitlab_ta.guardrails import GuardrailError
from bitlab_ta.tools.log_request import LogRequestTool
from bitlab_ta.tools.student_lookup import StudentLookupTool
from bitlab_ta.tools.task_context import TaskContextTool
from bitlab_ta.tools.task_search import TaskSearchTool
from tests.helpers import ASKER, LOG_ARGS, platform


class StudentLookupTests(unittest.TestCase):
    def test_found_without_email(self):
        result = StudentLookupTool(platform(), ASKER).run({"query": "тестов арман"})
        self.assertEqual(result["student"]["groups"][0]["group"], "G900")
        self.assertNotIn("email", result["student"])

    def test_not_found(self):
        result = StudentLookupTool(platform(), "Никто").run({"query": "никто"})
        self.assertEqual(result["error"], "student_not_found")

    def test_unconfirmed_student_gives_no_access(self):
        with self.assertRaises(PermissionError):
            StudentLookupTool(platform(), "").run({"query": "Дана Примерова"})

    def test_empty_query_is_rejected(self):
        with self.assertRaises(GuardrailError):
            StudentLookupTool(platform(), ASKER).validate({"query": " "})


class TaskContextTests(unittest.TestCase):
    def test_attempt_belongs_to_the_asker(self):
        result = TaskContextTool(platform(), ASKER).run({"task_id": 201})
        self.assertTrue(result["found"])
        self.assertIsNone(result["last_attempt"])

    def test_invalid_task_id_is_rejected(self):
        for value in ("../admin", "", 0, "-5", None):
            with self.subTest(value=value), self.assertRaises(GuardrailError):
                TaskContextTool(platform(), ASKER).validate({"task_id": value})


class TaskSearchTests(unittest.TestCase):
    def test_task_is_found_by_its_condition(self):
        result = TaskSearchTool(platform()).run({"text": "Как посчитать, сколько раз слово встречается в строке?"})
        self.assertEqual(result["tasks"][0]["task_id"], 201)

    def test_known_student_searches_only_their_course(self):
        text = "Посчитайте, сколько раз каждое слово встречается в строке"
        self.assertEqual(TaskSearchTool(platform(), "").run({"text": text})["tasks"][0]["task_id"], 201)
        self.assertEqual(TaskSearchTool(platform(), ASKER).run({"text": text})["error"], "task_not_found")

    def test_unrelated_text_finds_nothing(self):
        self.assertEqual(TaskSearchTool(platform()).run({"text": "привет"})["error"], "task_not_found")

    def test_pasted_condition_leaves_one_candidate(self):
        base = {"title": "Practice", "course": "Go"}
        tasks = [
            {"task_id": 1, **base, "requirements": "Выведите произведение чисел массива"},
            {"task_id": 2, **base, "requirements": "Выведите сумму чисел массива"},
        ]
        self.assertEqual([item["task_id"] for item in match_tasks(tasks, "Выведите сумму чисел массива")], [2])

    def test_copy_of_a_condition_is_skipped(self):
        task = {"title": "Practice 3", "course": "Go", "requirements": "Создайте структуру Book"}
        tasks = [{"task_id": 2, **task, "title": "Practice 4"}, {"task_id": 1, **task}]
        self.assertEqual([item["task_id"] for item in match_tasks(tasks, "структуру Book")], [1])


class ReferenceSolutionTests(unittest.TestCase):
    def test_typical_solution_without_comments_wins(self):
        typical = "int sum = 0; for (int n : nums) sum += n;"
        odd = "int armanchik = 0; while (true) break;"
        self.assertEqual(typical_solution([odd, typical, typical, f"{typical} // мой код"]), typical)
        self.assertIsNone(typical_solution([]))

    def test_author_is_recognised_by_name_or_email(self):
        self.assertTrue(mentions_author("package kz.testov;", "Арман Тестов", "arman.testov9@example.com"))
        self.assertFalse(mentions_author("int sum = 0;", "Арман Тестов", "arman.testov9@example.com"))

    def test_reference_contains_no_author(self):
        result = str(TaskContextTool(platform(), ASKER).run({"task_id": 101}))
        self.assertNotIn("Образцов", result)
        self.assertNotIn("timur", result)


class LogRequestTests(unittest.TestCase):
    def test_bad_cells_are_rejected(self):
        tool = LogRequestTool(InMemoryJournal())
        for change in ({"student_name": "=IMPORTXML(1)"}, {"course": "python"}, {"group": ""}, {"format": "Завтра"}):
            with self.subTest(change=change), self.assertRaises(GuardrailError):
                tool.validate({**LOG_ARGS, **change})


class BitlabParsingTests(unittest.TestCase):
    def test_stream_names(self):
        self.assertEqual(parse_stream("Java Developer | G146"), {"group": "G146", "course": "java"})
        self.assertEqual(parse_stream("Golang Developer | F114"), {"group": "F114", "course": "go"})
        self.assertEqual(parse_stream("Tech Orda 2026-2027 | Go"), {"group": "TECHORDA", "course": "go"})

    def test_html_is_removed_but_generics_stay(self):
        text = html_to_text("<p>Верните <strong>List&lt;String&gt;</strong></p>")
        self.assertEqual(text, "Верните List<String>")


if __name__ == "__main__":
    unittest.main()
