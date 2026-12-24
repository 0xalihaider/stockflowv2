---
name: stockflow-token-efficiency
description: Use for long or broad StockFlow sessions to cut context use without cutting engineering quality.
disable-model-invocation: true
---

# StockFlow token efficiency

Spend less context, not less care. When the two conflict, this order wins: correctness, security, data integrity, reliability, maintainability, verification, then tokens.

Applies to the rest of the session.

## Before reading

1. Start from `docs/plan/STATUS.md`. Do not re-read it if it is already in context and unchanged.
2. `docs/plan/ROADMAP.md`, `docs/prd/StockFlow-PRD-v3.md` and `OPEN_QUESTIONS.md` are large. Search for the step ID, rule ID or CC-ID, then read only that section.
3. Locate code by symbol or text search, then read the matching range. Read a whole file when you will change much of it or need its full control flow.
4. Never search or list `.claude/token-savior/`, `.venv/`, `build/`, `dist/` or `__pycache__/`.

## While working

- Do not re-read a file that has not changed. Re-read after a tool, a script or the user may have changed it.
- Reuse findings already verified in this session. Re-check them if the code under them changed.
- Trim command output: `pytest -q` on the relevant tests first, `git diff --stat` before a full diff, `git diff -- <path>` for the file you need.
- Load a skill only when the task needs it. Open its reference files one at a time, as needed.
- No subagents or parallel exploration unless the user or `CLAUDE.md` calls for them.
- No progress narration between routine calls.

## Never skip to save tokens

- Reading the code you are about to change, and its callers.
- The rule files that govern a change to stock, money, permissions or sync.
- Tests, the checks in `CLAUDE.md`, diff review, and evidence before marking a step DONE.
- A full error message or traceback when something fails.
- Security warnings and confirmation before irreversible actions.

## Reports and sessions

- Final report: what changed, what was checked with its result, what was not checked. No file dumps.
- When the next task is unrelated, suggest `/clear`. When the same task has grown long, suggest `/compact`.
