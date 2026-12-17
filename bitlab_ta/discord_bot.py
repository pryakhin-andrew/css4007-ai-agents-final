import asyncio
import logging
import time

import discord
from discord import app_commands

from .agent import Agent
from .config import Settings
from .data.journal import Journal
from .data.lms import LearningPlatform, find_single_student
from .factory import build_agent
from .guardrails import GuardrailError
from .state import AgentState, PendingAction

MESSAGE_LIMIT = 1900
CODE_FENCE = "```"
VIEW_TIMEOUT_SECONDS = 14 * 60

log = logging.getLogger(__name__)


class MentorApp(discord.Client):
    def __init__(self, settings: Settings, platform: LearningPlatform, journal: Journal) -> None:
        super().__init__(intents=discord.Intents.none())
        self.settings = settings
        self.platform = platform
        self.journal = journal
        self.links: dict[str, str] = {}
        self.owner_id = 0
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        self.owner_id = (await self.application_info()).owner.id
        self.links = await asyncio.to_thread(self.journal.links)
        self._warm_up = asyncio.create_task(asyncio.to_thread(self._load_catalog))
        self.tree.add_command(_help_command(self))
        await self.tree.sync()

    async def on_ready(self) -> None:
        log.info("Приложение запущено, команда «Помочь ответить» доступна в меню сообщения")

    def _load_catalog(self) -> None:
        try:
            self.platform.search_tasks("")
        except OSError:
            log.exception("Task catalog is unavailable")

    def is_mentor(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.owner_id


def _help_command(app: MentorApp) -> app_commands.ContextMenu:
    @app_commands.allowed_installs(guilds=False, users=True)
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def help_reply(interaction: discord.Interaction, message: discord.Message) -> None:
        if not app.is_mentor(interaction):
            await interaction.response.send_message("Команда доступна только ментору.", ephemeral=True)
            return
        log.info("Discord: открыта форма для сообщения от %s", message.author.name)
        await interaction.response.send_modal(QuestionModal(app, message))

    return app_commands.ContextMenu(name="Помочь ответить", callback=help_reply)


class QuestionModal(discord.ui.Modal, title="Помочь ответить"):
    def __init__(self, app: MentorApp, message: discord.Message) -> None:
        super().__init__()
        self._app = app
        self._nick = message.author.name
        self.student = discord.ui.TextInput(
            label="Студент, как в Битлабе",
            default=(app.links.get(self._nick) or message.author.display_name)[:100],
            required=False,
            max_length=100,
        )
        self.question = discord.ui.TextInput(
            label="Вопрос", style=discord.TextStyle.paragraph, default=message.content[:4000], max_length=4000
        )
        self.extra = discord.ui.TextInput(
            label="Код или текст ошибки", style=discord.TextStyle.paragraph, required=False, max_length=3500
        )
        for field in (self.student, self.question, self.extra):
            self.add_item(field)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        question = self.question.value
        if self.extra.value:
            question += f"\n\nКод или ошибка:\n{self.extra.value}"
        started = time.monotonic()
        agent, state, student = await asyncio.to_thread(self._answer, self.student.value.strip(), question)
        log.info("Discord: черновик готов за %.0f с, отправляю ментору", time.monotonic() - started)

        if student and self._app.links.get(self._nick) != student["name"]:
            await asyncio.to_thread(self._app.journal.link, self._nick, student["name"])
            self._app.links[self._nick] = student["name"]

        for chunk in _chunks(_draft_text(state)):
            await interaction.followup.send(chunk, ephemeral=True)
        await interaction.followup.send(
            _notes(state, student), view=JournalView(agent, _journal_defaults(state, student, self.student.value)), ephemeral=True
        )

    def _answer(self, name: str, question: str) -> tuple[Agent, AgentState, dict | None]:
        try:
            student = find_single_student(self._app.platform, name)
        except OSError:
            log.exception("Bitlab is unavailable")
            student = None
        log.info("Студент в Битлабе: %s", student["name"] if student else "не найден")
        asker = student["name"] if student else ""
        agent = build_agent(self._app.settings, self._app.platform, self._app.journal, asker)
        return agent, agent.run(question), student

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        await _report_error(interaction, error)


class JournalView(discord.ui.View):
    def __init__(self, agent: Agent, defaults: dict) -> None:
        super().__init__(timeout=VIEW_TIMEOUT_SECONDS)
        self.agent = agent
        self.defaults = defaults
        self.saved = False

    @discord.ui.button(label="Записать в таблицу", style=discord.ButtonStyle.primary)
    async def save(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if self.saved:
            await interaction.response.send_message("Это обращение уже записано.", ephemeral=True)
            return
        await interaction.response.send_modal(JournalModal(self))


class JournalModal(discord.ui.Modal, title="Запись в журнал"):
    FIELDS = (
        ("student_name", "Фамилия и Имя"),
        ("group", "Группа"),
        ("course", "Курс: java или go"),
        ("format", "Формат: Онлайн или Офлайн"),
        ("initiator", "Инициатор: Студент или Ментор"),
    )

    def __init__(self, view: JournalView) -> None:
        super().__init__()
        self._view = view
        self._inputs = {}
        for name, label in self.FIELDS:
            self._inputs[name] = discord.ui.TextInput(label=label, default=view.defaults[name][:100], max_length=100)
            self.add_item(self._inputs[name])

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        if self._view.saved:
            await interaction.followup.send("Это обращение уже записано.", ephemeral=True)
            return
        self._view.saved = True
        action = PendingAction("log_request", {name: field.value.strip() for name, field in self._inputs.items()})
        try:
            result = await asyncio.to_thread(self._view.agent.execute_approved, action)
        except GuardrailError as error:
            self._view.saved = False
            await interaction.followup.send(f"Не записал, проверь поля: {error}", ephemeral=True)
            return
        except Exception:
            self._view.saved = False
            raise
        await interaction.followup.send(f"Записал: {result['row']}", ephemeral=True)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        await _report_error(interaction, error)


def _journal_defaults(state: AgentState, student: dict | None, typed_name: str) -> dict:
    groups = student["groups"] if student else []
    defaults = {
        "student_name": student["name"] if student else typed_name,
        "group": " / ".join(item["group"] for item in groups),
        "course": groups[0]["course"] if groups else _task_course(state),
        "format": "Онлайн",
        "initiator": "Студент",
    }
    for action in state.pending_actions:
        if action.tool == "log_request" and len(groups) == 1:
            defaults.update(action.args)
    return defaults


def _task_course(state: AgentState) -> str:
    task = state.context.get("get_task_context", {}).get("task") or {}
    return "go" if task.get("language", "").startswith("GO") else "java"


def _draft_text(state: AgentState) -> str:
    return state.draft_answer or f"Ответить не получилось: {state.stop_reason}. Попробуй ещё раз."


def _notes(state: AgentState, student: dict | None) -> str:
    notes = ["Выше черновик для студента, эту заметку видишь только ты."]
    context = state.context.get("get_task_context", {})
    if context.get("found"):
        task = context["task"]
        notes.append(f"Задача: {task['lesson']}, {task['title']}.")
    if state.solution_accepted:
        notes.append("Решение принято проверкой Битлаба.")
    elif CODE_FENCE in state.draft_answer:
        notes.append("Решение написал ИИ, его никто не проверял.")
    if not student:
        notes.append("Студента в Битлабе не нашёл, его код не видел.")
    if state.tainted:
        notes.append("В данных была подозрительная инструкция, проверь ответ внимательно.")
    elif state.verification and state.verification != "verified":
        notes.append("Агент получил не все данные, проверь ответ.")
    return "\n".join(f"-# {note}" for note in notes)


def _chunks(text: str) -> list[str]:
    chunks = []
    while len(text) > MESSAGE_LIMIT:
        cut = text.rfind("\n", 1, MESSAGE_LIMIT)
        cut = cut if cut > 0 else MESSAGE_LIMIT
        chunk, text = text[:cut], text[cut:].lstrip("\n")
        if chunk.count(CODE_FENCE) % 2:
            language = chunk.rsplit(CODE_FENCE, 1)[1].split("\n", 1)[0]
            chunk += f"\n{CODE_FENCE}"
            text = f"{CODE_FENCE}{language}\n{text}"
        chunks.append(chunk)
    return [*chunks, text]


async def _report_error(interaction: discord.Interaction, error: Exception) -> None:
    log.error("Interaction failed", exc_info=error)
    text = f"Что-то сломалось: {type(error).__name__}. Подробности в терминале."
    if interaction.response.is_done():
        await interaction.followup.send(text, ephemeral=True)
    else:
        await interaction.response.send_message(text, ephemeral=True)


def run_bot(settings: Settings, platform: LearningPlatform, journal: Journal) -> None:
    MentorApp(settings, platform, journal).run(settings.discord_bot_token, log_handler=None)
