from dataclasses import dataclass, field
from enum import Enum


class Status(str, Enum):
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


class StopReason(str, Enum):
    ANSWER_READY = "answer_ready"
    REFUSED_UNSAFE_REQUEST = "refused_unsafe_request"
    INVALID_QUESTION = "invalid_question"
    EMPTY_ANSWER = "empty_answer"
    EXECUTION_LIMIT_REACHED = "execution_limit_reached"
    REPLAN_LIMIT_REACHED = "replan_limit_reached"
    LLM_FAILED = "llm_failed"


class Verification(str, Enum):
    VERIFIED = "verified"
    PARTIAL = "partial"
    UNVERIFIED = "unverified"


@dataclass(frozen=True)
class PendingAction:
    tool: str
    args: dict


@dataclass
class AgentState:
    goal: str
    question: str
    status: Status = Status.RUNNING
    intent: str = ""
    plan: list[str] = field(default_factory=list)
    plan_valid: bool = True
    completed_steps: list[str] = field(default_factory=list)
    replans: int = 0
    steps: int = 0
    tool_calls: int = 0
    context: dict = field(default_factory=dict)
    tainted: bool = False
    pending_actions: list[PendingAction] = field(default_factory=list)
    draft_answer: str = ""
    solution_accepted: bool = False
    verification: str = ""
    stop_reason: str = ""
