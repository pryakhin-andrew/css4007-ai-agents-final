import argparse
import json
import logging

from dotenv import load_dotenv

from .agent import Agent
from .config import Settings
from .data.journal import InMemoryJournal
from .factory import build_agent, build_journal, build_platform, build_registry, mock_platform


def configure_logging(verbose: bool) -> None:
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger(__package__).setLevel(logging.DEBUG if verbose else logging.INFO)


def run_demo() -> None:
    registry = build_registry(mock_platform(), InMemoryJournal(), asker="Арман Тестов")
    print("Registered tools:", ", ".join(registry.names()))
    for name, args in (
        ("lookup_student", {"query": "Арман Тестов"}),
        ("get_task_context", {"task_id": 101}),
        ("log_request", {"student_name": "Арман Тестов", "group": "G900", "course": "java"}),
    ):
        print(f"\n{name}({args}):")
        print(json.dumps(registry.dispatch(name, args), ensure_ascii=False, indent=2))


def run_question(agent: Agent, question: str) -> None:
    state = agent.run(question)
    print("\n--- draft ---")
    print(state.draft_answer or "(no answer produced)")
    for action in state.pending_actions:
        print(f"\n[approval needed] {action.tool}: {json.dumps(action.args, ensure_ascii=False)}")
        if _confirmed():
            print(agent.execute_approved(action))
        else:
            agent.trace.record("approval_denied", tool=action.tool)
    print(f"\nstatus={state.status.value} steps={state.steps} "
          f"tool_calls={state.tool_calls} stop={state.stop_reason} "
          f"verification={state.verification or '-'}")
    print("\n--- trace ---")
    print(agent.trace.as_json())


def _confirmed() -> bool:
    try:
        return input("save? [y/N] ").strip().lower() == "y"
    except EOFError:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(prog="bitlab_ta")
    parser.add_argument("question", nargs="*", help="student question")
    parser.add_argument("--student", default="", help="full name of the asking student")
    parser.add_argument("--mock", action="store_true", help="use fictional data instead of Bitlab and Google Sheets")
    parser.add_argument("--demo", action="store_true", help="show the tools offline, without the model")
    parser.add_argument("--discord", action="store_true", help="run the Discord application")
    parser.add_argument("--verbose", action="store_true", help="also log every request to Bitlab")
    options = parser.parse_args()
    configure_logging(options.verbose)

    if options.demo:
        run_demo()
        return

    load_dotenv()
    settings = Settings.from_env()
    platform = mock_platform() if options.mock else build_platform(settings)
    journal = InMemoryJournal() if options.mock else build_journal(settings)

    if options.discord:
        from .discord_bot import run_bot

        run_bot(settings, platform, journal)
    elif options.question:
        run_question(build_agent(settings, platform, journal, options.student), " ".join(options.question))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
