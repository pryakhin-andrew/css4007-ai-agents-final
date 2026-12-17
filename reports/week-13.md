# Semester Week 13 Progress Report

## Completed Work

- Added a data layer (`bitlab_ta/data/`) behind repository interfaces, so tools no longer know where data comes from.
- Implemented `GoogleSheetsStudentRepository`: reads the student roster through the Google Sheets API with a read-only scope and indexes students by name and Discord handle.
- Implemented `BitlabTaskRepository`: fetches task title, requirements and deadline from the Bitlab portal over HTTP with a bearer token and a timeout; a 404 means the task does not exist.
- The factory picks the real repository when its configuration is present and falls back to in-memory mock data otherwise.
- Tools now receive their repository through the constructor (dependency injection).
- Added a tool permission policy enforced in code: every tool declares `read` or `write`, and the registry refuses to run a tool whose permission is not allowed, before validation or execution.
- Split tool errors into non-retryable (invalid arguments, permission denied, unknown tool) and retryable (timeouts, network), so the agent does not waste retries on errors that cannot succeed.
- Added stricter `task_id` validation to block path-like input before it reaches the HTTP request.
- Test suite grew from 19 to 25 tests, all passing.

## Important Commits

- Commit: tool integration layer and permission policy ([e5fe3b9](https://github.com/pryakhin-andrew/css4007-ai-agents-final/commit/e5fe3b9fe6e014ad87a0a1992827d733d18c7645)).
- Description: adds Google Sheets and Bitlab repositories, dependency injection into tools, the read/write permission policy, non-retryable error handling and new tests.

## Current Functionality

The agent completes a dependent multi-step task on its own. For "Hi, I'm Arman. What do I need to do for my current task and when is it due?" it called `lookup_student`, took `current_task` from the result, called `get_task_context` with it, drafted the answer and called `send_reply`. The approval step denied the send, so nothing was delivered, and the agent finished with stop reason `answer_ready` after 4 steps and 3 tool calls.

The Sheets and Bitlab code paths are written but not yet run against real services: no service account file or sheet id is configured, and the Bitlab API contract (`GET /tasks/{id}`) is an assumption that still needs confirming. Until then the factory uses the mock repositories.

## Problems Encountered

- Tools were tied to hard-coded mock dictionaries, so swapping in a real data source would have meant rewriting them.
- Every tool error was retried, including errors that can never succeed, such as an unknown tool name.
- The structure of the Bitlab portal API is not documented publicly.

## Solutions

- Introduced repository interfaces with in-memory, Google Sheets and Bitlab implementations, selected in the factory from configuration.
- Non-retryable errors return immediately as `tool_rejected`; only other errors are retried up to `AGENT_MAX_RETRIES` and then reported as `tool_failed`.
- The Bitlab client is isolated in one class with a minimal response mapping, so adjusting it to the real API changes one file.

## What I Learned

- How the repository pattern and dependency injection make a tool testable and its data source replaceable.
- How a service account with a read-only scope limits what the agent can do with Google Sheets, independent of the prompt.
- Why permission checks must sit in the dispatcher, so a model's tool request cannot bypass them.

## Next Week

- Complete the multi-step workflow: explicit planning, conditional decisions and stopping conditions.
- Connect the real Google Sheet and confirm the Bitlab API.
- Select and submit the A-level research paper.
