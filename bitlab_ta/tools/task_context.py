import re

from ..data.tasks import TaskRepository
from ..guardrails import GuardrailError, require
from .base import READ, Tool

TASK_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


class TaskContextTool(Tool):
    name = "get_task_context"
    description = (
        "Fetch a Bitlab task's title, requirements and deadline by its id, "
        "so answers are grounded in the real assignment. Read-only."
    )
    permission = READ

    def __init__(self, tasks: TaskRepository) -> None:
        self._tasks = tasks

    def schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "task_id": {"type": "string", "description": "Task id, for example task-07-auth"}
                    },
                    "required": ["task_id"],
                },
            },
        }

    def validate(self, args: dict) -> dict:
        task_id = require("task_id", args.get("task_id", "")).lower()
        if not TASK_ID_PATTERN.match(task_id):
            raise GuardrailError("task_id has an invalid format")
        return {"task_id": task_id}

    def run(self, args: dict) -> dict:
        task = self._tasks.find(args["task_id"])
        if not task:
            return {"found": False, "error": "task_not_found"}
        return {"found": True, "task": task}
