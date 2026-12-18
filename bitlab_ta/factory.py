from .agent import Agent
from .config import Settings
from .data.bitlab import BitlabPlatform
from .data.journal import GoogleSheetsJournal, InMemoryJournal, Journal
from .data.lms import InMemoryPlatform, LearningPlatform
from .data.mock import MOCK_ATTEMPTS, MOCK_STUDENTS, MOCK_TASKS
from .llm import LLMClient
from .tools.log_request import LogRequestTool
from .tools.registry import ALL_PERMISSIONS, ToolRegistry
from .tools.student_lookup import StudentLookupTool
from .tools.task_context import TaskContextTool
from .tools.task_search import TaskSearchTool


def mock_platform() -> LearningPlatform:
    return InMemoryPlatform(MOCK_STUDENTS, MOCK_TASKS, MOCK_ATTEMPTS)


def build_platform(settings: Settings) -> LearningPlatform:
    if settings.bitlab_email and settings.bitlab_password:
        return BitlabPlatform(settings.bitlab_api_base, settings.bitlab_email, settings.bitlab_password)
    return mock_platform()


def build_journal(settings: Settings) -> Journal:
    if settings.students_sheet_id and settings.google_service_account_file:
        return GoogleSheetsJournal(settings.students_sheet_id, settings.google_service_account_file)
    return InMemoryJournal()


def build_registry(
    platform: LearningPlatform,
    journal: Journal,
    asker: str = "",
    allowed_permissions: frozenset[str] = ALL_PERMISSIONS,
) -> ToolRegistry:
    registry = ToolRegistry(allowed_permissions)
    registry.register(StudentLookupTool(platform, asker))
    registry.register(TaskSearchTool(platform, asker))
    registry.register(TaskContextTool(platform, asker))
    registry.register(LogRequestTool(journal))
    return registry


def build_agent(settings: Settings, platform: LearningPlatform, journal: Journal, asker: str = "") -> Agent:
    llm = LLMClient(settings.llm_api_key, settings.llm_model, settings.llm_base_url)
    return Agent(llm, build_registry(platform, journal, asker), settings, asker)
