import json
import logging
import time
from dataclasses import dataclass, field

MAX_LOG_VALUE_CHARS = 160

TITLES = {
    "goal": "Новый вопрос",
    "plan": "План готов",
    "plan_invalid": "План не разобран, работаю без него",
    "llm_step": "Шаг агента",
    "tool_result": "Инструмент выполнен",
    "observation": "Результат инструмента",
    "approval_requested": "Действие ждёт подтверждения ментора",
    "approved_action": "Ментор подтвердил действие",
    "approval_denied": "Ментор отклонил действие",
    "draft": "Черновик собран",
    "verification": "Проверка результата",
    "stop": "Работа закончена",
    "replan": "Данных не хватило, меняю план",
    "guardrail": "Сработала защита",
    "action_blocked": "Действие запрещено",
    "tool_rejected": "Вызов инструмента отклонён",
    "tool_error": "Инструмент упал",
    "llm_error": "Модель недоступна",
}
WARNINGS = frozenset({
    "plan_invalid", "replan", "guardrail", "action_blocked", "tool_rejected", "tool_error", "llm_error",
})

log = logging.getLogger(__name__)


@dataclass
class Trace:
    goal: str
    events: list = field(default_factory=list)

    def record(self, kind: str, **data) -> None:
        self.events.append({"at": round(time.time(), 3), "kind": kind, **data})
        level = logging.WARNING if kind in WARNINGS else logging.INFO
        log.log(level, "%s | %s", TITLES.get(kind, kind), _details(data))

    def as_json(self) -> str:
        return json.dumps(
            {"goal": self.goal, "events": self.events},
            ensure_ascii=False,
            indent=2,
        )


def _details(data: dict) -> str:
    return ", ".join(f"{key}={_short(value)}" for key, value in data.items())


def _short(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= MAX_LOG_VALUE_CHARS else f"{text[:MAX_LOG_VALUE_CHARS]}..."
