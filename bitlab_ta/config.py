import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    llm_api_key: str = ""
    llm_model: str = "openai/gpt-4o-mini"
    llm_base_url: str = "https://openrouter.ai/api/v1"
    discord_bot_token: str = ""
    google_service_account_file: str = ""
    students_sheet_id: str = ""
    bitlab_api_base: str = "https://lms.bitlab.kz/api"
    bitlab_email: str = ""
    bitlab_password: str = ""
    max_steps: int = 8
    max_tool_calls: int = 12
    max_retries: int = 2
    max_replans: int = 2

    @staticmethod
    def from_env() -> "Settings":
        defaults = Settings()
        return Settings(
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            llm_model=os.getenv("LLM_MODEL") or defaults.llm_model,
            llm_base_url=os.getenv("LLM_BASE_URL") or defaults.llm_base_url,
            discord_bot_token=os.getenv("DISCORD_BOT_TOKEN", ""),
            google_service_account_file=os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", ""),
            students_sheet_id=os.getenv("STUDENTS_SHEET_ID", ""),
            bitlab_api_base=os.getenv("BITLAB_API_BASE") or defaults.bitlab_api_base,
            bitlab_email=os.getenv("BITLAB_EMAIL", ""),
            bitlab_password=os.getenv("BITLAB_PASSWORD", ""),
            max_steps=int(os.getenv("AGENT_MAX_STEPS") or defaults.max_steps),
            max_tool_calls=int(os.getenv("AGENT_MAX_TOOL_CALLS") or defaults.max_tool_calls),
            max_retries=int(os.getenv("AGENT_MAX_RETRIES") or defaults.max_retries),
            max_replans=int(os.getenv("AGENT_MAX_REPLANS") or defaults.max_replans),
        )
