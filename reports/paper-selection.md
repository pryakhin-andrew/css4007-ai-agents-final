# Research Paper Selection — Semester Week 14 (A level)

## Title

SudoBench: A Contextual Authorization Benchmark for LLM Agents

## Authors

Vincent Siu, Tianneng Shi, Shangding Gu, Zhun Wang, Dawn Song, Chenguang Wang

## Original Public Release Date

26 November 2026 (arXiv v1), inside the required 22 June–22 December 2026 window.

## Paper Link

https://arxiv.org/abs/2611.35886

Code: https://github.com/wang-research-lab/SudoBench

## Relevance and Technical Contribution

LLM agents act for a user on content written by other parties, so the agent has to know who gave an instruction and what that party is allowed to do. The authors audit agent runtimes and find that they mostly check only whether a message may reach the agent, then pass every instruction to the model as plain text, leaving the model to make authorization decisions without enough evidence.

The contribution is a benchmark of 135 paired scenarios in three attack families: confused deputy, source-label indirect prompt injection, and scope-check indirect prompt injection. In each pair exactly one runtime field changes, and the same request must be executed in one half and refused in the other. A pair passes only when the model is right on both halves, so the metric punishes both over-refusal and over-compliance.

Results across ten frontier LLMs: without authorization context, models carry out both halves of 55% of pairs and the joint pass rate is 5.8%. Adding a source label to each tool result and a list of the user's capabilities raises joint pass to 49%, while models still fail 37% of authorized requests. An oracle that blocks every unauthorized call reaches only 63%, because blocking cannot make a model complete an authorized action. The authors conclude that authorization checks belong in the harness.

This is directly relevant to my project. My agent acts for a mentor on messages written by students, which is the confused-deputy setting: a student can ask for another student's progress or try to make the agent message others. My design already enforces tool permissions in the registry and gates sending behind human approval, which matches the paper's conclusion, and the paper gives me a framework to evaluate whether my agent refuses the right requests without blocking legitimate ones.

Backup choice: "Explicit authorization scope improves LLM-based permission checking in coding agents", Yang et al., arXiv 2611.39420, 29 November 2026.

## Figure, Algorithm, or Experiment to Explain

The paired-scenario experiment and its joint-pass metric. I will explain how one changed runtime field (for example who is the source of an instruction, or what scope the user granted) flips the correct decision between execute and refuse, why scoring a pair only when both halves are correct separates real authorization reasoning from a model that simply refuses more, and how the three settings compare: no authorization context, source labels plus user capabilities, and the oracle that blocks every unauthorized call. I will connect the gap between 49% and 63% to the paper's point that harness-level blocking fixes unauthorized actions but not failures on authorized ones.
