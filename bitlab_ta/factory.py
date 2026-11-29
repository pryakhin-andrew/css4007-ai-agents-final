from collections.abc import Callable

from .agent import Agent
from .config import Settings
from .data.mock import MOCK_STUDENTS, MOCK_TASKS
from .data.students import GoogleSheetsStudentRepository, InMemoryStudentRepository, StudentRepository
from .data.tasks import BitlabTaskRepository, InMemoryTaskRepository, TaskRepository
from .llm import LLMClient
from .tools.discord_reply import DiscordReplyTool
from .tools.registry import ToolRegistry
from .tools.student_lookup import StudentLookupTool
from .tools.task_context import TaskContextTool


def build_student_repository(settings: Settings) -> StudentRepository:
    if settings.students_sheet_id and settings.google_service_account_file:
        return GoogleSheetsStudentRepository(settings.students_sheet_id, settings.google_service_account_file)
    return InMemoryStudentRepository(MOCK_STUDENTS)


def build_task_repository(settings: Settings) -> TaskRepository:
    if settings.bitlab_api_base:
        return BitlabTaskRepository(settings.bitlab_api_base, settings.bitlab_api_token)
    return InMemoryTaskRepository(MOCK_TASKS)


def build_registry(
    approve: Callable[[str, str], bool],
    send: Callable[[str, str], dict],
    students: StudentRepository | None = None,
    tasks: TaskRepository | None = None,
) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(StudentLookupTool(students or InMemoryStudentRepository(MOCK_STUDENTS)))
    registry.register(TaskContextTool(tasks or InMemoryTaskRepository(MOCK_TASKS)))
    registry.register(DiscordReplyTool(approve=approve, send=send))
    return registry


def build_agent(
    settings: Settings,
    approve: Callable[[str, str], bool],
    send: Callable[[str, str], dict],
) -> Agent:
    registry = build_registry(
        approve,
        send,
        students=build_student_repository(settings),
        tasks=build_task_repository(settings),
    )
    llm = LLMClient(settings.llm_api_key, settings.llm_model, settings.llm_base_url)
    return Agent(llm, registry, settings)
