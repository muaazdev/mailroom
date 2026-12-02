# Mailroom

A small command-line tool for one newsletter: **Kettlebird Tea's Steep Club**.
It reads the subscribers, checks an issue before it goes out, and sends it to a practice mail server.
Built step by step through the Mailroom Lab (The AI Agent Factory, chapters 13 to 15).

No real emails are ever sent: every address is made up, and sending works only against localhost,
only to `@example.com` and `@resend.dev`.

## Use it

```bash
uv sync
uv run mailroom --help

uv run mailroom subscribers --since-days 30 --run-date 2026-11-20
uv run mailroom next-send --run-date 2026-11-20
uv run mailroom check issues/issue-01.md
uv run mailroom import data/new-signups.csv --run-date 2026-11-20

# in a second terminal: npx emulate@0.12.3 start --service resend
uv run mailroom send issues/issue-01.md --dry-run --run-date 2026-12-07     # writes outbox/plan.json
uv run mailroom send issues/issue-01.md --run-date 2026-12-07 --latency 0.3 --at-once 5
uv run mailroom report
uv run mailroom send-one issues/issue-01.md --to delivered@resend.dev

echo '{"tool_name":"mcp__resend__send-email","tool_input":{"to":"sara.ali@gmail.com"}}' | uv run mailroom guard
```

Exit codes: `0` fine, `1` problems found (all reported, with their lines), `2` stopped (a missing file,
wrong columns, a refused send, or the guard blocking a tool call).

## Settings

| Variable | Default |
|---|---|
| `RESEND_API_URL` | `http://localhost:4000` (anything not on localhost is refused) |
| `RESEND_API_KEY` | `re_practice` |

## Layout

```
src/mailroom/   subscribers  issue  checks  schedule  plan  client  sender  report  guard  cli
tests/          one test per behavior
docs/           email-rules.md, sdk-notes.md, releasing.md, releases/
notes/          predictions.md
studio/         step 26: hooks for the Email Studio
.github/        checks, Claude review, PR template, CODEOWNERS
```

## Develop

```bash
uv run pytest
uv run pyright
```

Rules for people and agents: AGENTS.md. What a reviewer checks: REVIEW.md.

## Step 26: Mailroom guards the Email Studio

Saving an email with a 56-character subject in the studio: Mailroom's PostToolUse hook reports it, and Claude stops to ask.

![Mailroom's hook catching a 56-character subject](docs/step-26-hook.png)
