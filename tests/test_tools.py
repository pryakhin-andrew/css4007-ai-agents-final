import unittest

from bitlab_ta.data.mock import MOCK_STUDENTS, MOCK_TASKS
from bitlab_ta.data.students import InMemoryStudentRepository, index_students
from bitlab_ta.data.tasks import InMemoryTaskRepository
from bitlab_ta.guardrails import GuardrailError
from bitlab_ta.tools.discord_reply import DiscordReplyTool
from bitlab_ta.tools.registry import READ_ONLY, ToolRegistry
from bitlab_ta.tools.student_lookup import StudentLookupTool
from bitlab_ta.tools.task_context import TaskContextTool


def _student_tool() -> StudentLookupTool:
    return StudentLookupTool(InMemoryStudentRepository(MOCK_STUDENTS))


def _task_tool() -> TaskContextTool:
    return TaskContextTool(InMemoryTaskRepository(MOCK_TASKS))


class StudentLookupTests(unittest.TestCase):
    def test_found(self):
        tool = _student_tool()
        result = tool.run(tool.validate({"query": "Arman"}))
        self.assertTrue(result["found"])
        self.assertEqual(result["student"]["group"], "BE-2")

    def test_not_found(self):
        tool = _student_tool()
        result = tool.run(tool.validate({"query": "nobody"}))
        self.assertFalse(result["found"])
        self.assertEqual(result["error"], "student_not_found")

    def test_validate_rejects_empty(self):
        with self.assertRaises(GuardrailError):
            _student_tool().validate({"query": ""})


class TaskContextTests(unittest.TestCase):
    def test_found(self):
        tool = _task_tool()
        result = tool.run(tool.validate({"task_id": "task-07-auth"}))
        self.assertTrue(result["found"])
        self.assertIn("deadline", result["task"])

    def test_not_found(self):
        tool = _task_tool()
        result = tool.run(tool.validate({"task_id": "task-99"}))
        self.assertFalse(result["found"])

    def test_validate_rejects_path_like_id(self):
        with self.assertRaises(GuardrailError):
            _task_tool().validate({"task_id": "../admin"})


class SheetRowsTests(unittest.TestCase):
    def test_index_by_name_and_discord(self):
        rows = [
            ["name", "discord", "group", "current_task", "completed", "total"],
            ["Aigerim T.", "aigerim", "BE-3", "task-02-intro", "2", "12"],
            ["", "ghost", "", "", "", ""],
        ]
        index = index_students(rows)
        self.assertEqual(index["aigerim t."]["group"], "BE-3")
        self.assertEqual(index["aigerim"]["completed"], 2)
        self.assertNotIn("ghost", index)

    def test_short_row_is_padded(self):
        index = index_students([["header"], ["Timur", "timur_b"]])
        self.assertEqual(index["timur"]["total"], 0)


class DiscordReplyTests(unittest.TestCase):
    def test_requires_approval(self):
        sent = []
        tool = DiscordReplyTool(
            approve=lambda channel, text: False,
            send=lambda channel, text: sent.append((channel, text)),
        )
        result = tool.run(tool.validate({"channel": "123", "text": "hi"}))
        self.assertFalse(result["sent"])
        self.assertEqual(result["reason"], "approval_denied")
        self.assertEqual(sent, [])

    def test_sends_after_approval(self):
        tool = DiscordReplyTool(
            approve=lambda channel, text: True,
            send=lambda channel, text: {"sent": True, "channel": channel},
        )
        result = tool.run(tool.validate({"channel": "123", "text": "hi"}))
        self.assertTrue(result["sent"])


class PermissionPolicyTests(unittest.TestCase):
    def test_read_only_registry_blocks_write_tool(self):
        asked = []
        registry = ToolRegistry(allowed_permissions=READ_ONLY)
        registry.register(DiscordReplyTool(
            approve=lambda channel, text: asked.append(channel) or True,
            send=lambda channel, text: {"sent": True},
        ))
        with self.assertRaises(PermissionError):
            registry.dispatch("send_reply", {"channel": "123", "text": "hi"})
        self.assertEqual(asked, [])

    def test_read_only_registry_allows_read_tool(self):
        registry = ToolRegistry(allowed_permissions=READ_ONLY)
        registry.register(_task_tool())
        self.assertTrue(registry.dispatch("get_task_context", {"task_id": "task-05-rest"})["found"])


if __name__ == "__main__":
    unittest.main()
