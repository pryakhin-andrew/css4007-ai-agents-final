from ..data.lms import LearningPlatform, name_tokens
from ..guardrails import require
from .base import READ, Tool


class StudentLookupTool(Tool):
    name = "lookup_student"
    description = (
        "Find the asking student by name: groups, course and recent task attempts with task ids. Read-only."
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
                    "properties": {"query": {"type": "string", "description": "Student's full name"}},
                    "required": ["query"],
                },
            },
        }

    def validate(self, args: dict) -> dict:
        return {"query": require("query", args.get("query"))}

    def run(self, args: dict) -> dict:
        if not name_tokens(args["query"]) <= name_tokens(self._asker):
            raise PermissionError("Only the confirmed asking student's data may be read")
        matches = self._platform.find_students(self._asker)
        if len(matches) != 1:
            return {"found": False, "error": "student_not_found" if not matches else "several_students_match"}
        student = matches[0]
        return {
            "found": True,
            "student": {
                "name": student["name"],
                "groups": student["groups"],
                "recent_attempts": self._platform.recent_attempts(student),
            },
        }
