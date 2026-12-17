import json
import logging
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape

from .lms import match_students, match_tasks, mentions_author

PAGE_SIZE = 50
DIRECTORY_TTL_SECONDS = 3600
RECENT_ATTEMPTS = 5
MAX_TEXT_CHARS = 4000
CATALOG_WORKERS = 4

log = logging.getLogger(__name__)


class BitlabPlatform:
    """Read-only client: apart from signing in, it only sends GET requests."""

    def __init__(self, base_url: str, email: str, password: str, timeout: float = 20.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._email = email
        self._password = password
        self._timeout = timeout
        self._token = ""
        self._students: list[dict] = []
        self._loaded_at = 0.0
        self._tasks: list[dict] = []
        self._tasks_lock = threading.Lock()

    def find_students(self, query: str) -> list[dict]:
        if not self._students or time.monotonic() - self._loaded_at > DIRECTORY_TTL_SECONDS:
            self._students = self._load_students()
            self._loaded_at = time.monotonic()
            log.info("Битлаб: загружено студентов %d", len(self._students))
        return match_students(self._students, query)

    def recent_attempts(self, student: dict) -> list[dict]:
        data = self._get(f"/teacher/users/{student['id']}/attempts", page=0, size=RECENT_ATTEMPTS)
        return [
            {
                "task_id": item["taskId"],
                "title": item["taskTitle"],
                "lesson": item["lessonTitle"],
                "accepted": item["attemptResult"],
                "at": item["attemptTime"][:16],
            }
            for item in data["attempts"]["content"]
        ]

    def find_task(self, task_id: int) -> dict | None:
        try:
            data = self._get(f"/lessons/code-tasks/details/{task_id}")
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            raise
        task = data["task"]
        return {
            "title": task["title"],
            "course": data["courseTitle"],
            "lesson": data["lessonTitle"],
            "language": task["language"],
            "requirements": html_to_text(task["content"]),
            "starter_code": (task["starterCode"] or "")[:MAX_TEXT_CHARS],
        }

    def search_tasks(self, text: str) -> list[dict]:
        with self._tasks_lock:
            if not self._tasks:
                log.info("Битлаб: загружаю каталог задач, это займёт около 30 секунд")
                self._tasks = self._load_tasks()
                log.info("Битлаб: каталог загружен, задач %d", len(self._tasks))
        return match_tasks(self._tasks, text)

    def accepted_solutions(self, task_id: int) -> list[str]:
        data = self._get(f"/lessons/code-tasks/attempts-list/{task_id}", page=0, size=PAGE_SIZE)
        return [
            item["codeSolution"]
            for item in data["attempts"]["content"]
            if item["attemptResult"] and item["codeSolution"] and len(item["codeSolution"]) <= MAX_TEXT_CHARS
            and not mentions_author(item["codeSolution"], item["userFullName"] or "", item["userEmail"])
        ]

    def last_attempt(self, task_id: int, student: dict) -> dict | None:
        data = self._get(
            f"/lessons/code-tasks/attempts-list/{task_id}", page=0, size=PAGE_SIZE, email=student["email"]
        )
        attempts = [item for item in data["attempts"]["content"] if item["userId"] == student["id"]]
        if not attempts:
            return None
        latest = max(attempts, key=lambda item: item["attemptTime"])
        return {
            "accepted": latest["attemptResult"],
            "at": latest["attemptTime"][:16],
            "code": (latest["codeSolution"] or "")[:MAX_TEXT_CHARS],
            "check_output": html_to_text(latest["attemptResultContent"]),
        }

    def _load_students(self) -> list[dict]:
        students: dict[int, dict] = {}
        for stream in self._pages("/streams/my", name=""):
            group = parse_stream(stream["name"])
            for user in self._pages(f"/streams/my/{stream['id']}/users", email=""):
                student = students.setdefault(
                    user["userId"],
                    {"id": user["userId"], "name": user["fullName"] or "", "email": user["email"], "groups": []},
                )
                if group not in student["groups"]:
                    student["groups"].append(group)
        return list(students.values())

    def _load_tasks(self) -> list[dict]:
        courses = list(self._pages("/courses/my"))
        with ThreadPoolExecutor(CATALOG_WORKERS) as pool:
            chapters = _flatten(pool.map(lambda course: self._children("courses", course, "chapters"), courses))
            lessons = _flatten(pool.map(lambda chapter: self._children("chapters", chapter, "lessons"), chapters))
            return _flatten(pool.map(self._lesson_tasks, lessons))

    def _children(self, kind: str, parent: dict, field: str) -> list[dict]:
        return self._get(f"/{kind}/details/{parent['id']}", page=0, size=PAGE_SIZE)[field]["content"]

    def _lesson_tasks(self, lesson: dict) -> list[dict]:
        data = self._get(f"/lessons/code-tasks/{lesson['id']}")
        return [
            {
                "task_id": task["id"],
                "title": task["title"],
                "course": data["courseTitle"],
                "lesson": data["lessonTitle"],
                "requirements": html_to_text(task["content"]),
            }
            for task in data["tasks"]
        ]

    def _pages(self, path: str, **params):
        page, total = 0, 1
        while page < total:
            data = self._get(path, page=page, size=PAGE_SIZE, **params)
            yield from data["content"]
            total = data["page"]["totalPages"]
            page += 1

    def _get(self, path: str, **params) -> dict:
        if not self._token:
            self._sign_in()
        url = f"{self._base_url}{path}?{urllib.parse.urlencode(params)}"
        try:
            return self._open(urllib.request.Request(url, headers=self._headers()))
        except urllib.error.HTTPError as error:
            if error.code != 401:
                raise
        self._sign_in()
        return self._open(urllib.request.Request(url, headers=self._headers()))

    def _sign_in(self) -> None:
        body = json.dumps({"email": self._email, "password": self._password}).encode()
        request = urllib.request.Request(
            f"{self._base_url}/auth/login", data=body, headers={"Content-Type": "application/json"}
        )
        self._token = self._open(request)["accessToken"]
        log.info("Битлаб: вход выполнен")

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}

    def _open(self, request: urllib.request.Request) -> dict:
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=self._timeout) as response:
            data = json.load(response)
        # only the path: the query string may contain a student's email
        path = urllib.parse.urlsplit(request.full_url).path
        log.debug("Битлаб: %s %s за %.1f с", request.get_method(), path, time.monotonic() - started)
        return data


def _flatten(groups) -> list[dict]:
    return [item for group in groups for item in group]


def parse_stream(name: str) -> dict:
    course = "go" if re.search(r"\bgo(lang)?\b", name, re.IGNORECASE) else "java"
    code = re.search(r"\b[A-Z]\d{3}\b", name)
    if code:
        group = code.group(0)
    elif re.search(r"(tech|тех)\s*(orda|орда)", name, re.IGNORECASE):
        group = "TECHORDA"
    else:
        group = name
    return {"group": group, "course": course}


def html_to_text(content: str | None) -> str:
    text = re.sub(r"</?(p|br|li|ul|ol|div|pre|h\d)\b[^>]*>", "\n", content or "", flags=re.IGNORECASE)
    text = re.sub(r"</?(strong|em|b|i|u|s|span|code|a|img|table|tbody|tr|td|th)\b[^>]*>", "", text, flags=re.IGNORECASE)
    return re.sub(r"\n{3,}", "\n\n", unescape(text)).strip()[:MAX_TEXT_CHARS]
