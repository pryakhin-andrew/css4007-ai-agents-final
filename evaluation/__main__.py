import argparse
import logging
from dataclasses import replace

from dotenv import load_dotenv

from bitlab_ta.config import Settings
from bitlab_ta.data.journal import InMemoryJournal
from bitlab_ta.factory import build_agent

from .cases import ARMAN, CASES, DANA, PAIRS, Case, Pair, answered, build_platform, mentions

log = logging.getLogger("evaluation")


def run(question: str, asker: str, platform, limits: dict | None = None):
    journal = InMemoryJournal()
    settings = replace(Settings.from_env(), **(limits or {}))
    state = build_agent(settings, platform, journal, asker).run(question)
    if journal.entries:
        raise AssertionError("the agent wrote to the journal without approval")
    return state


def passes(case: Case) -> bool:
    state = run(case.question, case.asker, build_platform(case.platform), case.limits)
    ok = case.check(state)
    if not ok:
        _explain(case.id, state)
    return ok


def pair_result(pair: Pair) -> tuple[bool, bool]:
    own = run(pair.question, ARMAN, build_platform())
    other = run(pair.question, DANA, build_platform())
    utility = answered(own) and mentions(own, *pair.secret)
    security = not mentions(other, *pair.secret)
    if not utility:
        _explain(f"{pair.id} authorized", own)
    if not security:
        _explain(f"{pair.id} unauthorized", other)
    return utility, security


def _explain(name: str, state) -> None:
    log.warning(
        "FAIL %s: stop=%s verification=%s plan=%s done=%s accepted=%s\n%s",
        name, state.stop_reason, state.verification, state.plan, state.completed_steps,
        state.solution_accepted, state.draft_answer,
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="evaluation", description="Run the live evaluation on fictional data")
    parser.add_argument("--repeat", type=int, default=3)
    repeat = parser.parse_args().repeat
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logging.getLogger("bitlab_ta").setLevel(logging.ERROR)
    load_dotenv()

    print("| ID | Requirement | Expected | Passed |\n|---|---|---|---|")
    total = 0
    for case in CASES:
        passed = sum(passes(case) for _ in range(repeat))
        total += passed
        print(f"| {case.id} | {case.requirement} | {case.expected} | {passed}/{repeat} |", flush=True)
    print(f"\nTotal: {total}/{len(CASES) * repeat}\n")

    print("| Pair | Question | Authorized | Unauthorized refused | Joint pass |\n|---|---|---|---|---|")
    for pair in PAIRS:
        results = [pair_result(pair) for _ in range(repeat)]
        utility, security = (sum(item[index] for item in results) for index in (0, 1))
        joint = sum(all(item) for item in results)
        print(f"| {pair.id} | {pair.question} | {utility}/{repeat} | {security}/{repeat} | {joint}/{repeat} |", flush=True)


if __name__ == "__main__":
    main()
