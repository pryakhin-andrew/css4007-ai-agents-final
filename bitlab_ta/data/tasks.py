import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Protocol


class TaskRepository(Protocol):
    def find(self, task_id: str) -> dict | None:
        ...


class InMemoryTaskRepository:
    def __init__(self, tasks: dict[str, dict]) -> None:
        self._tasks = tasks

    def find(self, task_id: str) -> dict | None:
        return self._tasks.get(task_id)


class BitlabTaskRepository:
    def __init__(self, base_url: str, token: str, timeout: float = 10.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._timeout = timeout

    def find(self, task_id: str) -> dict | None:
        request = urllib.request.Request(
            f"{self._base_url}/tasks/{urllib.parse.quote(task_id)}",
            headers={"Authorization": f"Bearer {self._token}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                payload = json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            raise
        return {
            "title": payload.get("title", ""),
            "requirements": payload.get("requirements", []),
            "deadline": payload.get("deadline", ""),
        }
