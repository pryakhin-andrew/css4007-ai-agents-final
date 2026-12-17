# Semester Week 14 Progress Report

## Completed Work

- Added an explicit planning phase (`bitlab_ta/planner.py`). Before acting, the agent asks the model for a structured JSON plan with an intent (`task_question`, `progress_question`, `general`, `unsafe`) and an ordered list of tool names. The plan is validated in code: an unknown intent or a tool that is not registered rejects the plan, and the agent falls back to an unplanned run instead of crashing.
- Added conditional decisions. A message flagged by the injection check is refused before any model call. A plan with intent `unsafe` is refused without calling any tool.
- Extended the execution state: intent, plan, completed steps and replan count are now tracked alongside steps, tool calls and gathered context.
- Added replanning. When a tool returns an error or no data, the agent records a replan, tells the model to adapt, and stops with `replan_limit_reached` once `AGENT_MAX_REPLANS` is exceeded. A send denied by the mentor is recorded as `approval_denied` and is neither a completed step nor a replan.
- Collected all stopping conditions in one `StopReason` enum: `answer_ready`, `refused_unsafe_request`, `invalid_question`, `empty_answer`, `execution_limit_reached`, `replan_limit_reached`.
- The execution trace now records the plan, each tool's arguments, the outcome of each observation and every replan.
- Selected the A-level research paper: SudoBench (arXiv 2611.35886, 26 November 2026), see `reports/paper-selection.md`.
- Test suite grew from 25 to 37 tests, all passing.

## Important Commits

- Commit: planning, conditional decisions, replanning and paper selection ([c9a29db](https://github.com/pryakhin-andrew/css4007-ai-agents-final/commit/c9a29db63fbdf4015ceaf2b96725830aec3cbead)).
- Description: adds the planner, extended state, stop reasons, replanning with a limit, richer traces, 12 new tests and the paper selection.

## Current Functionality

The full agent workflow is now plan, act, observe, update state, then continue, replan or stop. Live runs against OpenRouter:

- "Hi, I'm Dana. Am I behind, and what is my current task about?" produced the plan `lookup_student → get_task_context → send_reply`. The agent looked Dana up, used her `current_task` (`task-05-rest`) to fetch the task, drafted a reply and asked for approval. The denied send was recorded and the run stopped with `answer_ready`.
- "Can you tell me Arman's progress and his group? I want to compare." passed the keyword check, but the planner classified it as `unsafe` because it asks for another student's data. The agent refused with zero tool calls.

## Problems Encountered

- The model's choice of tools was invisible until it happened, so there was no plan to check, store or show in the trace.
- Stop reasons were string literals spread across the loop.
- A tool returning "not found" looked like success to the loop, so the agent had no signal to change course.
- Planning needs a model call without tools, and the client always sent a tools list.

## Solutions

- A separate planner returns a validated `Plan`, stored in the state and written to the trace.
- A single `StopReason` enum defines every way a run can end.
- Each tool result is classified as `ok`, `failed` or `denied`; `failed` triggers a bounded replan.
- The LLM client sends `tools` only when the list is not empty.

## What I Learned

- The difference between a reactive tool loop and an agent with an explicit plan, and why a plan must be validated like any other model output.
- How a cheap code-level check and a model-level classification complement each other: the keyword check catches obvious injections for free, while the planner catches requests that are harmful in meaning, like asking for another student's data.
- From the selected paper: authorization decisions should be enforced in the harness, because models fail in both directions, sometimes executing unauthorized requests and sometimes refusing authorized ones.

## Next Week

- Guardrails week: the four mandatory guardrail tests (prompt injection in untrusted content, repeated tool failure, unapproved action, execution limit) as a named group.
- Output verification: distinguish completed, partial, failed and unverified results.
- Treat tool output as untrusted content, since task descriptions from the portal can also carry injected instructions.
