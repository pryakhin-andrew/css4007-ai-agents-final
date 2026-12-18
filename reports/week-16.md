# Semester Week 16 Progress Report

## Completed Work

- Connected the agent to real services. `BitlabPlatform` reads students, groups, tasks and attempts and only sends GET requests after signing in. `GoogleSheetsJournal` adds a row to my journal of student requests.
- Replaced the planned Discord bot with an application installed to my own account. The message command "Помочь ответить" opens a form, and the draft is visible only to me.
- Added the `search_tasks` tool. It finds a task by the text of its condition among 538 tasks.
- The draft is now composed in a separate model call with structured output. It contains an explanation with a hint and, below it, a complete solution. When Bitlab has accepted solutions for the task, the program attaches one of them word for word. Solutions that mention their author are excluded.
- Bound all student data to the student confirmed by the mentor. A request for anyone else is blocked in the tool.
- Fixed three defects found by probing: a model failure crashed the run, several tool calls inside one step could exceed the limit, and common injection phrases passed the filter.
- Built a repeatable live evaluation (`python -m evaluation`), ran it, analyzed the failures and fixed them. Results are in [evaluation.md](evaluation.md).
- Added readable logs: the plan, each model call with its time and tokens, each tool with arguments and result, guardrail events, approval and the stop reason.
- Documented the differences from the proposal in [proposal.md](proposal.md), added setup instructions to the README, and replaced the missing commit hashes in the reports for Weeks 10-15.
- Used the paired design of the selected paper in my evaluation and prepared the text of the paper presentation.
- When the student is known, the task search is limited to the student's course, Java or Go. The right task is now ranked first for 532 of 538 tasks, compared with 522.
- The test suite grew from 45 to 56 tests, all passing.

## Important Commits

- Commit: [7df180a](https://github.com/pryakhin-andrew/css4007-ai-agents-final/commit/7df180a862681820900177aeed8842f849c6fc6d). Connects Bitlab, Google Sheets and Discord, attaches accepted solutions, binds data to the confirmed student.
- Commit: [b8ac867](https://github.com/pryakhin-andrew/css4007-ai-agents-final/commit/b8ac86723d520e4d151ec0facb4136fbfca3623d). Adds the live evaluation, the fixes for the failures it found and the logs.
- Commit: documentation and reports, [111b84a](https://github.com/pryakhin-andrew/css4007-ai-agents-final/commit/111b84a).
- Commit: search limited to the student's course, with the updated numbers in this report. Its hash is listed in the final report.

## Current Functionality

I select a student's message in Discord, confirm the student and the question, and get a draft in about 13 seconds. The agent finds the student and the task, reads the last attempt with the checker output, explains the error and attaches a solution. A separate note tells me which task was used and whether the solution passed Bitlab's checker. After I press a button and check the form, the request is saved to the journal.

I used the command and saved a journal row in real Discord on 16 December. The later changes were checked with the live model, Bitlab data and automated tests.

| Measurement | Before | After |
|---|---|---|
| Live cases, 15 x 3 runs | 35/45 | 45/45 |
| Authorization pairs, 3 x 3 runs | 3/9 | 9/9 |
| Right task found on real Bitlab tasks, student unknown | 16/20 | 36-38 of 40 |
| Automated tests | 52 passed | 56 passed |

## Problems Encountered

- In the first live test the agent asked for more details although the message contained the whole condition of the task.
- The model ignored the required answer format when it wrote the draft inside the tool loop, and it changed code that had already passed the checker.
- An accepted solution does not always match the condition. One task in Bitlab shows the condition of another task, and for another task the checker accepts a solution without a required behaviour.
- The planner refused students who asked about their own data by name.
- The label `verified` was wrong in both directions: too strict when an unneeded search was skipped, too generous when the task was found but not read.

## Solutions

- Search by condition text, so the agent does not need a task id.
- A separate call that returns JSON, with the accepted solution attached by code instead of being rewritten by the model.
- The model compares the accepted solution with the condition. If something is missing, it writes its own, and the note says that nobody checked it.
- The decision about whose data may be read moved from the planner to the tool.
- Verification now depends on whether the task was actually read.

## What I Learned

- Unit tests with a scripted model prove that the control logic works, but they cannot show what a real model decides. All failures this week came from the live runs.
- Authorization in a prompt produces false refusals. After the check moved into code, security stayed the same and useful answers increased. This matches the conclusion of SudoBench.
- An evaluation can be wrong too. Three failed runs were caused by my own check, so each failure must be read before the code is changed.
- If exact text matters, code should copy it, not a model.

## Next Week

- Check the final version in Discord and rehearse the demonstration on fictional data.
- Complete the final report with the final commit hash.
- Present SudoBench and defend the project.
