from typing import Protocol

STUDENT_COLUMNS = ("name", "discord", "group", "current_task", "completed", "total")
SHEETS_READONLY_SCOPE = "https://www.googleapis.com/auth/spreadsheets.readonly"


class StudentRepository(Protocol):
    def find(self, query: str) -> dict | None:
        ...


class InMemoryStudentRepository:
    def __init__(self, students: dict[str, dict]) -> None:
        self._students = {key.lower(): value for key, value in students.items()}

    def find(self, query: str) -> dict | None:
        return self._students.get(query.lower())


class GoogleSheetsStudentRepository:
    def __init__(self, sheet_id: str, credentials_file: str, cell_range: str = "Students!A:F") -> None:
        self._sheet_id = sheet_id
        self._credentials_file = credentials_file
        self._range = cell_range
        self._service = None

    def _sheets(self):
        if self._service is None:
            from google.oauth2.service_account import Credentials
            from googleapiclient.discovery import build

            credentials = Credentials.from_service_account_file(
                self._credentials_file, scopes=[SHEETS_READONLY_SCOPE]
            )
            self._service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        return self._service.spreadsheets()

    def find(self, query: str) -> dict | None:
        result = self._sheets().values().get(spreadsheetId=self._sheet_id, range=self._range).execute()
        return index_students(result.get("values", [])).get(query.lower())


def index_students(rows: list[list[str]]) -> dict[str, dict]:
    index = {}
    for row in rows[1:]:
        cells = [cell.strip() for cell in row] + [""] * (len(STUDENT_COLUMNS) - len(row))
        record = dict(zip(STUDENT_COLUMNS, cells))
        if not record["name"]:
            continue
        record["completed"] = _to_int(record["completed"])
        record["total"] = _to_int(record["total"])
        for key in (record["name"], record["discord"]):
            if key:
                index[key.lower()] = record
    return index


def _to_int(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        return 0
