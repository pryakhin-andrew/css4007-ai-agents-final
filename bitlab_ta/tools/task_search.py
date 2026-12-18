from ..data.lms import LearningPlatform, find_single_student
from ..guardrails import require
from .base import READ, Tool


class TaskSearchTool(Tool):
    name = "search_tasks"
    description = (
        "Find platform tasks by the text of their condition. Returns up to three tasks, the closest first. "
        "Take the first one, unless its requirements or programming language contradict the question "
        "or the student's course. When the asking student is known, only their course is searched. Read-only."
    )
    permission = READ

    def __init__(self, platform: LearningPlatform, asker: str = "") -> None:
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
                    "properties": {
                        "text": {"type": "string", "description": "Task condition copied from the student's message"}
                    },
                    "required": ["text"],
                },
            },
        }

    def validate(self, args: dict) -> dict:
        return {"text": require("text", args.get("text"))}

    def run(self, args: dict) -> dict:
        tasks = self._platform.search_tasks(args["text"], self._course())
        if not tasks:
            return {"found": False, "error": "task_not_found"}
        fields = ("task_id", "title", "course", "lesson", "requirements")
        return {"found": True, "tasks": [{field: task[field] for field in fields} for task in tasks]}

    def _course(self) -> str:
        student = find_single_student(self._platform, self._asker)
        courses = {group["course"] for group in student["groups"]} if student else set()
        return courses.pop() if len(courses) == 1 else ""
