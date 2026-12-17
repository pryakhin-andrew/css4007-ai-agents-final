from ..data.lms import LearningPlatform, find_single_student, typical_solution
from ..guardrails import GuardrailError
from .base import READ, Tool


class TaskContextTool(Tool):
    name = "get_task_context"
    description = (
        "Fetch a platform task by the numeric id from lookup_student or search_tasks: requirements, starter code, "
        "the asking student's last submitted code with the checker output, and an anonymous reference solution "
        "that passed the checker. Read-only."
    )
    permission = READ

    def __init__(self, platform: LearningPlatform, asker: str) -> None:
        self._platform = platform
        self._asker = asker

    def schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {"task_id": {"type": "integer", "description": "Numeric task id"}},
                    "required": ["task_id"],
                },
            },
        }

    def validate(self, args: dict) -> dict:
        task_id = str(args.get("task_id", "")).strip()
        if not (task_id.isascii() and task_id.isdigit()) or int(task_id) == 0:
            raise GuardrailError("task_id must be a positive number")
        return {"task_id": int(task_id)}

    def run(self, args: dict) -> dict:
        task = self._platform.find_task(args["task_id"])
        if not task:
            return {"found": False, "error": "task_not_found"}
        student = find_single_student(self._platform, self._asker)
        attempt = self._platform.last_attempt(args["task_id"], student) if student else None
        return {
            "found": True,
            "task": task,
            "last_attempt": attempt,
            "reference_solution": typical_solution(self._platform.accepted_solutions(args["task_id"])),
        }
