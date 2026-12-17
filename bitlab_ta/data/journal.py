import logging
from dataclasses import astuple, dataclass
from threading import Lock
from typing import Protocol

COURSE_SHEETS = {"java": "Лист учета студентов Java", "go": "Лист учета студентов Go"}
LINKS_SHEET = "Discord"
LINKS_HEADER = ["Ник", "Фамилия и Имя"]
SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class JournalEntry:
    date: str
    student_name: str
    group: str
    format: str
    initiator: str


class Journal(Protocol):
    def append(self, course: str, entry: JournalEntry) -> str:
        ...

    def links(self) -> dict[str, str]:
        ...

    def link(self, nick: str, student_name: str) -> None:
        ...


class InMemoryJournal:
    def __init__(self) -> None:
        self.entries: list[tuple[str, JournalEntry]] = []
        self._links: dict[str, str] = {}

    def append(self, course: str, entry: JournalEntry) -> str:
        self.entries.append((course, entry))
        return f"{COURSE_SHEETS[course]}, строка {len(self.entries) + 1}"

    def links(self) -> dict[str, str]:
        return dict(self._links)

    def link(self, nick: str, student_name: str) -> None:
        self._links[nick] = student_name


class GoogleSheetsJournal:
    def __init__(self, sheet_id: str, credentials_file: str) -> None:
        self._sheet_id = sheet_id
        self._credentials_file = credentials_file
        self._service = None
        self._lock = Lock()

    def append(self, course: str, entry: JournalEntry) -> str:
        return self._append_row(COURSE_SHEETS[course], "E", list(astuple(entry)))

    def links(self) -> dict[str, str]:
        with self._lock:
            self._ensure_links_sheet()
            result = self._sheets().values().get(
                spreadsheetId=self._sheet_id, range=f"'{LINKS_SHEET}'!A2:B"
            ).execute()
        return {row[0]: row[1] for row in result.get("values", []) if len(row) == 2}

    def link(self, nick: str, student_name: str) -> None:
        if self.links().get(nick) != student_name:
            self._append_row(LINKS_SHEET, "B", [nick, student_name])

    def _append_row(self, sheet: str, last_column: str, row: list[str]) -> str:
        with self._lock:
            # values.append would write below the whole formatted table, not after the last filled row
            filled = self._sheets().values().get(
                spreadsheetId=self._sheet_id, range=f"'{sheet}'!A:{last_column}"
            ).execute()
            number = len(filled.get("values", [])) + 1
            result = self._sheets().values().update(
                spreadsheetId=self._sheet_id,
                range=f"'{sheet}'!A{number}:{last_column}{number}",
                valueInputOption="USER_ENTERED",
                body={"values": [row]},
            ).execute()
        if result.get("updatedRows") != 1:
            raise RuntimeError("Google Sheets did not confirm the new row")
        log.info("Google Sheets: запись подтверждена, лист «%s», строка %d", sheet, number)
        return f"{sheet}, строка {number}"

    def _ensure_links_sheet(self) -> None:
        meta = self._sheets().get(spreadsheetId=self._sheet_id, fields="sheets.properties.title").execute()
        if any(sheet["properties"]["title"] == LINKS_SHEET for sheet in meta["sheets"]):
            return
        self._sheets().batchUpdate(
            spreadsheetId=self._sheet_id,
            body={"requests": [{"addSheet": {"properties": {"title": LINKS_SHEET}}}]},
        ).execute()
        self._sheets().values().update(
            spreadsheetId=self._sheet_id,
            range=f"'{LINKS_SHEET}'!A1:B1",
            valueInputOption="RAW",
            body={"values": [LINKS_HEADER]},
        ).execute()

    def _sheets(self):
        if self._service is None:
            from google.oauth2.service_account import Credentials
            from googleapiclient.discovery import build

            credentials = Credentials.from_service_account_file(self._credentials_file, scopes=[SHEETS_SCOPE])
            self._service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        return self._service.spreadsheets()
