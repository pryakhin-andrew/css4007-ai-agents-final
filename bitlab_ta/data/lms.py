import math
import re
from collections import Counter
from typing import Protocol

SEARCH_LIMIT = 3
MIN_TASK_SCORE = 0.2
CONFIDENT_TASK_SCORE = 0.9


class LearningPlatform(Protocol):
    def find_students(self, query: str) -> list[dict]:
        ...

    def recent_attempts(self, student: dict) -> list[dict]:
        ...

    def find_task(self, task_id: int) -> dict | None:
        ...

    def search_tasks(self, text: str, course: str = "") -> list[dict]:
        ...

    def last_attempt(self, task_id: int, student: dict) -> dict | None:
        ...

    def accepted_solutions(self, task_id: int) -> list[str]:
        ...


def name_tokens(name: str) -> set[str]:
    return set(name.lower().replace(".", " ").split())


def match_students(students: list[dict], query: str) -> list[dict]:
    wanted = name_tokens(query)
    return [student for student in students if wanted and wanted <= name_tokens(student["name"])]


def find_single_student(platform: LearningPlatform, name: str) -> dict | None:
    matches = platform.find_students(name) if name else []
    return matches[0] if len(matches) == 1 else None


def course_of(title: str) -> str:
    return "go" if re.search(r"\bgo(lang)?\b", title, re.IGNORECASE) else "java"


def match_tasks(tasks: list[dict], text: str, course: str = "") -> list[dict]:
    if course:
        tasks = [task for task in tasks if course_of(task["course"]) == course]
    documents = [_words(f"{task['title']} {task['requirements']}") for task in tasks]
    frequency = Counter(word for words in documents for word in words)
    wanted = _words(text) & frequency.keys()

    def weight(words: set[str]) -> float:
        return sum(math.log(1 + len(tasks) / frequency[word]) for word in words)

    scored = [
        (round(weight(words & wanted) / math.sqrt(weight(words) * weight(wanted)), 1), task)
        for task, words in zip(tasks, documents)
        if words & wanted
    ]
    best = max((score for score, _ in scored), default=0)
    # a condition pasted almost word for word leaves nothing to choose from
    threshold = best if best >= CONFIDENT_TASK_SCORE else MIN_TASK_SCORE
    unique: dict[tuple[str, str], dict] = {}
    for score, task in sorted(scored, key=lambda item: (-item[0], item[1]["task_id"])):
        if score >= threshold:
            unique.setdefault((task["course"], task["requirements"]), task)
    return list(unique.values())[:SEARCH_LIMIT]


def mentions_author(code: str, name: str, email: str) -> bool:
    parts = re.findall(r"[^\W\d_]{3,}", f"{name} {email.split('@')[0]}".lower())
    return any(part in code.lower() for part in parts)


def typical_solution(solutions: list[str]) -> str | None:
    """Pick the solution closest to all the others, so one student's personal style does not leak."""
    solutions = [code for code in solutions if not re.search(r"//|/\*", code)] or solutions
    words = [_words(code) for code in solutions]

    def closeness(index: int) -> float:
        return sum(len(words[index] & other) / len(words[index] | other) for other in words if other)

    return solutions[max(range(len(solutions)), key=closeness)] if solutions else None


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


class InMemoryPlatform:
    def __init__(self, students: list[dict], tasks: dict[int, dict], attempts: dict[tuple[int, int], dict]) -> None:
        self._students = students
        self._tasks = tasks
        self._attempts = attempts

    def find_students(self, query: str) -> list[dict]:
        return match_students(self._students, query)

    def recent_attempts(self, student: dict) -> list[dict]:
        return [
            {"task_id": task_id, "title": self._tasks[task_id]["title"], "accepted": attempt["accepted"]}
            for (student_id, task_id), attempt in self._attempts.items()
            if student_id == student["id"]
        ]

    def find_task(self, task_id: int) -> dict | None:
        return self._tasks.get(task_id)

    def search_tasks(self, text: str, course: str = "") -> list[dict]:
        return match_tasks([{"task_id": task_id, **task} for task_id, task in self._tasks.items()], text, course)

    def accepted_solutions(self, task_id: int) -> list[str]:
        return [
            attempt["code"]
            for (_, attempt_task_id), attempt in self._attempts.items()
            if attempt_task_id == task_id and attempt["accepted"]
        ]

    def last_attempt(self, task_id: int, student: dict) -> dict | None:
        return self._attempts.get((student["id"], task_id))
