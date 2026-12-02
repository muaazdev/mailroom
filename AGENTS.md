# Mailroom

## What this is
- Mailroom is a command-line tool for one newsletter: Kettlebird Tea's Steep Club. It reads the subscribers, checks an issue, and sends it to a practice mail server.

## Rules
- Use uv for everything: `uv run`, `uv add`, `uv sync`. Never call pip or a bare python.
- Never use a real person's email address. Use @example.com, and @resend.dev for practice sends.
- Commit and push after every step.
- Keep every change small enough to explain in one sentence.

## How I learn
- I am new to Python. I have completed up to 15.10 of https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/ chapter 14 (https://agentfactory.panaversity.org/building-ai-workers/structuring-programs/) and chapter 15 (https://agentfactory.panaversity.org/building-ai-workers/code-review/) and I update this number as I learn.
- Write only with what I have learned. If something new would really help, stop and tell me its name in one line. I decide.
- When the code uses something new, show me that piece first and ask me to predict what it does. Stay quiet while I guess. Then run it, and explain a line only when I ask.

## How we build
- Behaviors first. I give the expected answers, you write them as pytest tests (one per behavior, named for it), show them failing, then write the code. Run them with `uv run pytest`.
- Never read today's date inside the logic. Pass the run date in. Only the command line reads today's date.
- When something breaks, show me the full error before changing anything.
- I decide the test cases and their answers. Never change an expected answer to make a test pass. If you think one is wrong, stop and tell me.
- Subject and preview length count what Python's len() counts (a skin-tone emoji like 👍🏽 is 2).
- One module per job, under src/mailroom. Only the commands module (cli.py) prints.
- Run the tool with `uv run mailroom <command>`.
- Every function has type hints, and pyright (strict) must be clean: `uv run pyright`. Fix the call, not the hint.
- Pass Subscriber and Issue objects around, never raw rows or raw text. Only the CSV reader knows the column names.
- Data from outside goes through the Subscriber model before any code uses it.
- The model checks the shape. Our own rules check the meaning (only @example.com, never joined after the run date).
- Report every problem with its line. No traceback for a user's mistake: a missing file or wrong columns is one plain sentence and exit code 2; bad rows are a report and exit code 1.
- JSON read from a file is outside data: it goes through a model too. outbox/ stays out of git.
- The key and the server's address come from the environment (RESEND_API_KEY, RESEND_API_URL). Sending works only against localhost, and only to @example.com and @resend.dev.
- Handle each status on purpose. Never retry a 4xx.
- Send with a limit on how many at once (`--at-once`). Results keep the plan's order.
- Retry only what can succeed later (no connection, a timeout, 429, 5xx), at most 3 tries with growing waits. Every send has an idempotency key made from the issue and the recipient.
- Mailroom sends with httpx, not the resend SDK: we need async with a limit, our own retries and our guards in one place (docs/sdk-notes.md).

## How we ship
- Every change goes on a branch and arrives as a pull request. Nothing is pushed straight to main.
- A pull request shows its evidence: the real output of pytest, pyright and mailroom check, pasted into the template.
- The checks must pass before a merge (.github/workflows/checks.yml: pytest, pyright, mailroom check on every issue).
- Reviewers, people and Claude, read REVIEW.md.
- Undo a bad merge with a revert pull request, then add the test that would have caught it.
