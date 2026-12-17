import json
import logging
import time
from dataclasses import dataclass, field

REQUEST_TIMEOUT_SECONDS = 60
MAX_ANSWER_TOKENS = 2500


log = logging.getLogger(__name__)


class LLMError(Exception):
    pass


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMClient:
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url
        self._client = None

    def _ensure(self):
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(
                api_key=self._api_key, base_url=self._base_url, timeout=REQUEST_TIMEOUT_SECONDS
            )
        return self._client

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> LLMResponse:
        params = {"model": self._model, "messages": messages, "max_tokens": MAX_ANSWER_TOKENS}
        if tools:
            params["tools"] = tools
        started = time.monotonic()
        try:
            completion = self._ensure().chat.completions.create(**params)
            message = completion.choices[0].message
            tool_calls = [
                ToolCall(
                    id=call.id,
                    name=call.function.name,
                    arguments=json.loads(call.function.arguments or "{}"),
                )
                for call in (message.tool_calls or [])
            ]
        except Exception as error:
            raise LLMError(type(error).__name__) from error
        usage = completion.usage
        log.info(
            "Ответ модели %s за %.1f с | токены: вход %s, выход %s | инструменты: %s",
            self._model,
            time.monotonic() - started,
            usage.prompt_tokens if usage else "?",
            usage.completion_tokens if usage else "?",
            ", ".join(call.name for call in tool_calls) or "нет",
        )
        return LLMResponse(text=message.content or "", tool_calls=tool_calls)
