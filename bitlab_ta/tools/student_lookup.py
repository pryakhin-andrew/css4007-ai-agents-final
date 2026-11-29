from ..data.students import StudentRepository
from ..guardrails import require
from .base import READ, Tool


class StudentLookupTool(Tool):
    name = "lookup_student"
    description = (
        "Look up a Bitlab student's record (group, current task, progress) "
        "by their name or Discord handle. Read-only."
    )
    permission = READ

    def __init__(self, students: StudentRepository) -> None:
        self._students = students

    def schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Student name or Discord handle"}
                    },
                    "required": ["query"],
                },
            },
        }

    def validate(self, args: dict) -> dict:
        return {"query": require("query", args.get("query", "")).lower()}

    def run(self, args: dict) -> dict:
        record = self._students.find(args["query"])
        if not record:
            return {"found": False, "error": "student_not_found"}
        return {"found": True, "student": record}
