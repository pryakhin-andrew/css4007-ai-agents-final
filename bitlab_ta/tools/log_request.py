from datetime import date

from ..data.journal import COURSE_SHEETS, Journal, JournalEntry
from ..guardrails import GuardrailError, require
from .base import WRITE, Tool

FORMATS = ("Онлайн", "Офлайн")
INITIATORS = ("Студент", "Ментор")
MAX_CELL_CHARS = 100


class LogRequestTool(Tool):
    name = "log_request"
    description = (
        "Propose a row in the mentor's journal of student requests. "
        "Use the name, group and course returned by lookup_student. Saved only after the mentor approves."
    )
    permission = WRITE

    def __init__(self, journal: Journal) -> None:
        self._journal = journal

    def schema(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        "student_name": {"type": "string"},
                        "group": {"type": "string", "description": "Group code, for example G900"},
                        "course": {"type": "string", "enum": list(COURSE_SHEETS)},
                    },
                    "required": ["student_name", "group", "course"],
                },
            },
        }

    def validate(self, args: dict) -> dict:
        return {
            "student_name": _cell("student_name", args.get("student_name")),
            "group": _cell("group", args.get("group")),
            "course": _choice("course", str(args.get("course", "")).lower(), COURSE_SHEETS),
            "format": _choice("format", args.get("format", FORMATS[0]), FORMATS),
            "initiator": _choice("initiator", args.get("initiator", INITIATORS[0]), INITIATORS),
        }

    def run(self, args: dict) -> dict:
        entry = JournalEntry(
            date=date.today().strftime("%d.%m.%Y"),
            student_name=args["student_name"],
            group=args["group"],
            format=args["format"],
            initiator=args["initiator"],
        )
        return {"saved": True, "row": self._journal.append(args["course"], entry)}


def _cell(name: str, value) -> str:
    text = require(name, value)
    if len(text) > MAX_CELL_CHARS or text[0] in "=+-@" or "\n" in text:
        raise GuardrailError(f"{name} has an invalid format")
    return text


def _choice(name: str, value: str, allowed) -> str:
    if value not in allowed:
        raise GuardrailError(f"{name} must be one of: {', '.join(allowed)}")
    return value
