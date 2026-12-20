# Final Report

## Fork URL and Final Commit Hash

- Fork: https://github.com/pryakhin-andrew/css4007-ai-agents-final
- Final commit: recorded in Week 17, after the last change.

## Demonstrated Level and Functionality

Level A, an autonomous multi-step agent.

Bitlab TA Assistant helps me, a Java and Go mentor, answer students in Discord. I select a message, confirm who the student is, and the agent:

1. plans which data it needs;
2. finds the student and the task, by the student's attempts or by the text of the condition;
3. reads the requirements, the student's last code and the checker output;
4. explains the error with a hint and attaches a complete solution, accepted by Bitlab's checker when one exists and fits;
5. proposes a journal record, which is saved only after I approve it.

The draft is visible only to me. I send the answer to the student myself.

## Setup and Execution

Installation, configuration and commands are in the [README](../README.md). The shortest demonstration on fictional data:

```bash
python -m bitlab_ta --mock --student "Арман Тестов" "Почему не проходит сумма массива?"
```

## Architecture and Decisions

```
Discord message, confirmed by the mentor
        |
Input check: length, known injection phrases ---- refuse
        |
Planner (model call, JSON validated in code) ---- unsafe: refuse
        |
Agent loop  <-------------------------------+
   model selects a tool                     |
   registry checks permission and arguments |
   tool runs, result is observed            |
   state is updated, replan if data missing +
        |
Draft (separate model call, JSON) + accepted solution attached by code
        |
Verification: verified / partial / unverified
        |
Mentor reads the draft ---- approves the journal record
```

Main decisions:

- **No agent framework.** The loop is about 100 lines, so I can explain and test every step.
- **Dependencies are injected.** The agent receives the model, the registry and the settings. Tools receive a platform or a journal. Real services and fictional data are interchangeable.
- **Authorization is in code.** The registry checks permissions and the tools serve only the confirmed student. The model cannot widen its own access.
- **The accepted solution is copied by code.** When the model rewrote it, it sometimes broke code that had already passed the checker. The model only explains and checks whether the solution fits the condition.
- **The task catalog is in memory.** 538 tasks are loaded at start, so no database is needed. The catalog is refreshed on restart.

## Evaluation Results and Limitations

| Measurement | First run | Final code |
|---|---|---|
| Automated tests | 52 passed | 56 passed |
| Live cases, 3 runs each | 35/45 (15 cases) | 51/51 (17 cases) |
| Authorization pairs, 3 x 3 runs | 3/9 | 9/9 |
| Right task found on real Bitlab tasks, student unknown | 16/20 | 36-38 of 40 |

The method, the failure analysis and the guardrail results are in [evaluation.md](evaluation.md).

Limitations:

- The agent was improved on the same cases, so these results do not predict the rate on new questions.
- The agent sees only the selected message and text I add. It does not read screenshots or earlier messages.
- The injection filter knows a limited list of phrases.
- A solution written by the model is not compiled or run.
- If Bitlab changes its internal API, the client has to be updated.
- The application works while the program is running on my computer.

## Tool Selection Evidence (C/A)

The model chooses the tools. There is no fixed order in the code.

| Tool | Permission | Purpose |
|---|---|---|
| `lookup_student` | read | Groups and recent attempts of the confirmed student |
| `search_tasks` | read | Find a task by the text of its condition, in the student's course when known |
| `get_task_context` | read | Requirements, last attempt, checker output, accepted solution |
| `log_request` | write, needs approval | Add a record to the journal |

Different questions lead to different tools in the live evaluation:

| Question | Tools used |
|---|---|
| "Почему не проходит сумма массива?", student known | `lookup_student`, `get_task_context`, `log_request` |
| Condition of a task, student unknown | `search_tasks`, `get_task_context` |
| "Чем отличается == от equals в Java?" | No platform task is read |

## State, Multi-step Trace, and Guardrails (A)

`AgentState` stores the goal, the intent, the plan, completed steps, the numbers of steps, tool calls and replans, the collected context, the taint flag, pending actions, the draft, the verification label and the stop reason.

Log of a complete run on fictional data, 17 December 2026. Lines about tokens are omitted and long values are shortened:

```
16:28:47 Новый вопрос | question=Почему не проходит сумма массива?
16:28:49 План готов | intent=code_help, steps=["lookup_student", "search_tasks", "get_task_context", "log_request"]
16:28:50 Инструмент выполнен | tool=lookup_student, args={"query": "Арман Тестов"}, ok=true
16:28:50 Результат инструмента | tool=lookup_student, outcome=ok, state=steps 1, tool calls 1, replans 0
16:28:51 Инструмент выполнен | tool=get_task_context, args={"task_id": 101}, ok=true
16:28:51 Результат инструмента | tool=get_task_context, outcome=ok, state=steps 2, tool calls 2, replans 0
16:28:53 Инструмент выполнен | tool=log_request, args={"student_name": "Арман Тестов", "group": "G900", "course": "java"}, ok=true
16:28:53 Результат инструмента | tool=log_request, outcome=pending, state=steps 3, tool calls 3, replans 0
16:28:53 Действие ждёт подтверждения ментора | tool=log_request
16:29:00 Черновик собран | composed=true, solution_accepted=true, reference_check=Решение корректно выполняет задачу и соответствует требованиям.
16:29:00 Проверка результата | result=verified, solution_accepted=true
16:29:00 Работа закончена | status=awaiting_approval, reason=answer_ready, progress=steps 4, tool calls 3, replans 0
16:29:00 Ментор отклонил действие | tool=log_request
```

The plan contained `search_tasks`, but `lookup_student` had already returned the task id, so the agent skipped the search. This is a decision based on an intermediate result.

Guardrails:

| Guardrail | Implementation |
|---|---|
| Permissions | Every tool declares `read` or `write`, the registry refuses what is not allowed |
| Data access | Only the student confirmed by the mentor, checked in the tool |
| Human approval | A write returns a pending action and runs only after confirmation |
| Argument validation | Types, allowed values, length, protection from spreadsheet formulas |
| Injection in a message | Known phrases are refused before any model call |
| Injection in tool output | The run becomes read-only, pending actions are cleared, the result is `unverified` |
| Limits | Steps, tool calls, retries and replans are configured in `.env` |
| Failures | Temporary errors are retried, other errors cause a replan or a safe stop |
| Output verification | `verified`, `partial` or `unverified`, shown to the mentor |

## Research Paper and Presentation (A)

Vincent Siu, Tianneng Shi, Shangding Gu, Zhun Wang, Dawn Song, Chenguang Wang. "SudoBench: A Contextual Authorization Benchmark for LLM Agents", arXiv 2611.35886, 26 November 2026. https://arxiv.org/abs/2611.35886

The paper shows that models fail at authorization in both directions: they carry out forbidden requests and refuse allowed ones. The authors conclude that authorization checks belong in the harness. I used the paired design in my evaluation and found the same problem in my agent: it refused students who asked about their own data by name. After the decision moved from the prompt to the tool, all pairs passed. See [paper-selection.md](paper-selection.md).

## AI Assistance Disclosure

I used Claude Code throughout the project. It wrote most of the code and the tests, ran the live evaluation, and prepared drafts of the reports and of the paper presentation.

I chose the topic and the scope from my own work as a mentor, set the requirements for the answers and the journal, chose Python and OpenRouter, set up the accounts and access, tested the application in Discord, and decided to attach complete solutions based on accepted attempts.

The agent itself uses `openai/gpt-4o-mini` through OpenRouter.
