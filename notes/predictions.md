# Predictions

Written before each run. Never changed afterwards.

## Step 0: the base
- Newsletter: **Kettlebird Tea's Steep Club**, a monthly box of three loose-leaf teas.
- Who it is for: people who joined the Kettlebird Tea waitlist, in three groups: tea-curious, gift-buyers, daily-drinkers.
- Prediction: `pyproject.toml` holds the Python version in `requires-python`; `uv run` makes the project's own environment, so a classmate who clones only needs uv.

## Step 1: count your subscribers
- 24 subscribers in total.
- 8 in each group: tea-curious 8, gift-buyers 8, daily-drinkers 8.
- All 24 gave consent (every consent cell says "waitlist form").
- A file ending in an empty line: csv.DictReader skips blank lines, so still 24.

## Step 2: who is new, and when do we send?
- Run date 2026-11-20. "The last 30 days" starts on 2026-10-21 and **includes** it: someone who joined on 21 October counts.
- By hand: Amara 10-21, Noah 10-28, Zainab 11-03, Mateo 11-09, Elif 11-14, Yusuf 11-17, Kwame 11-19 → **7**.
- First Monday of December 2026: **2026-12-07** (1 December is a Tuesday). The send after that: **2027-01-04**.

## Step 3: the 30th of February
- Yes, it crashes. Last line: `ValueError: day is out of range for month`.
- The lowest line in my file is in `joined_on_or_after`, on `date.fromisoformat(...)`.
- The error does **not** say which row it was. That is a problem for later (step 13).
- Fix the data, not the code: the code was right to refuse a day that does not exist.

## Step 4: real tests
- checks.py had 7 asserts, one per behavior → **7 tests** after the move.

## Step 5: is this subject line OK?
| Subject | Expected |
|---|---|
| "The Steep Club opens Monday" | no problems |
| "Your Steep Club box ships on Monday with new teas." (50) | no problems |
| "Your Steep Club box ships on Monday with fresh teas" (51) | one problem: too long |
| "" (empty) | one problem: empty |
| "   " (only spaces) | one problem: empty |
| no Subject line at all | one problem: missing |
- If check_subject always returned [], the two "no problems" tests would still pass. Green proves only the cases I wrote.

## Step 6: the rest of the rules
| Case | Expected |
|---|---|
| issues/issue-01.md | no problems |
| a preview of 91 characters | one problem |
| no `{{first_name}}` in the body | one problem |
| two links (one of them `http://`) | one problem: an http:// link still counts as a link |
| no footer, and no greeting | two problems |
- `{{unsubscribe_url}}` is not a link: a link is written `[text](http...)`.

## Step 7: how long is an emoji?
- A reader sees **20** characters in "👍🏽 Thanks for joining" (the thumb is one picture).
- Python's len() says **21**: 👍🏽 is two code points, the thumb and the skin tone.
- Decision: count what Python's len() counts. It is stricter, simple, and the same in every tool.

## Step 8: one file per job
- Every test file's import line breaks (3 files), because the functions move into modules. Nothing else in the tests should change.
- The send-date code goes in its own module too (schedule.py).

## Step 9: a date that was really text
- Prediction: a crash, `TypeError` on `run_date - timedelta(...)`. A crash is better than a wrong answer: a wrong answer goes out silently.
- Actual: `TypeError: unsupported operand type(s) for -: 'str' and 'datetime.timedelta'`. Before type hints pyright said 0 errors; after, it named the call.

## Step 10: a subscriber is a thing
- `print(subscriber)` will show `Subscriber(first_name='Ayesha', last_name='Khan', email='ayesha.khan@example.com', group='tea-curious', joined_on=datetime.date(2026, 9, 14), consent='waitlist form')`: @dataclass writes `__repr__` for me.
- issue-01 has one link, https://kettlebird.example/steep-club. personalize("Ayesha") fills only {{first_name}}.

## Step 11: marketing sent a messy file
- Accepted by the model: **Maria, Sara, Tom, Ines** (their fields have the right shape).
- Rejected: **Omar** (no email), **Lena** (empty consent), **Kofi** ("Gift Buyers" is not one of our groups), **Hana** (21/10/2026 is not an ISO date).
- Turning "Gift Buyers" into gift-buyers: no. Guessing what marketing meant hides the mistake; reject it and let them fix the file.

## Step 12: what the model let through
- "Only @example.com" can live in the model: it depends only on the field itself.
- "Not joined after the run date" cannot: the model sees one row, and the run date is not in the row. It is passed in at run time, so it is our own rule, checked after the model.
- After both rules, only **Maria and Ines** are accepted.
- sara.ali@gmail.com passes the model because it *is* a valid email address. Shape, not meaning.

## Step 13: one bad row, 999 good ones
| Problem | Decision |
|---|---|
| no file | stop everything (exit 2) |
| wrong columns | stop everything (exit 2): no row can be trusted |
| a bad date in one row | report and carry on (exit 1 at the end) |
| a Gmail address | report and carry on |
| an issue with two links | report and carry on (the check lists every problem) |
- new-signups.csv with run date 2026-11-20: **2 good, 6 problems**, each with its line.

## Step 14: see the send before it happens
- JSON has no dates: the run date will be text, `"2026-12-07"` (ISO format), and turned back into a date when read.
- {{company_address}} → `12 Leaf Lane, Portland, OR 97201`. {{unsubscribe_url}} → `https://kettlebird.example/unsubscribe`.
- 24 entries; the first goes to ayesha.khan@example.com and says "Hi Ayesha". An issue that fails the check writes no plan.
- json.dumps on a date raises `TypeError: Object of type date is not JSON serializable`.

## Step 15: send one email
- A good email: status **200**, and a body with one field, `{"id": "..."}`.
- The key goes in the `Authorization: Bearer ...` header, never in the address (addresses end up in logs).
- sara.ali@gmail.com and RESEND_API_URL=https://api.resend.com are both refused before any request is made.

## Step 16: when the server says no
- No subject: **422** `{"statusCode":422,"name":"validation_error","message":"Missing required field: subject"}`.
- An unknown id: **404** `{"statusCode":404,"name":"not_found","message":"Email not found"}`.
- Server switched off: no status code at all, `httpx.ConnectError` (connection refused).
- The real service with a wrong key: **401**. Never retried: the same key will fail the same way.

## Step 17: twenty-four at once, five at a time
- One by one, 0.3 s each: 24 × 0.3 = **about 7.2 s**.
- Five at a time: ceil(24 / 5) = 5 rounds × 0.3 = **about 1.5 s**.
- --at-once 1 is the same as one by one (~7.2 s). --at-once 24: one round, **about 0.3 s**.
- With no limit and 10,000 subscribers we would open 10,000 requests at once: the server (or our machine) says no.

## Step 18: the vendor's own library
- Prediction: the SDK does **not** retry, and waits **30 s** before giving up.
- Found in resend 2.56.2: no retry anywhere; `RequestsClient(timeout: int = 30)`. It reads RESEND_API_URL once, at import time, and has no localhost guard of its own.
- Without an idempotency key, a retry after a timeout can send twice: the first request may have reached the server even though we never saw the answer.
- Decision: Mailroom keeps **httpx**. We need async sending with a limit, our own retries, and our guards in one place; the SDK's send is synchronous and adds nothing we use.

## Step 19: your first pull request
- Files the report touches: src/mailroom/report.py (new), plan.py (each entry needs its group), cli.py (write sent.json, the report command), tests/test_report.py, AGENTS.md, notes/predictions.md.
- After a send to all 24, the report says 8 per group and no failures.

## Step 20: evidence, not "done"
- New rule: the preview must not repeat the subject.
- Tests catch: a preview equal to the subject, or one that starts with the whole subject. The type checker catches: nothing about this rule (both are `str | None`). Only a person catches: a preview that says the same thing in other words.

## Step 21: checks that block
- A PR that only gives the issue a 56-character subject: the `checks` job fails at "Check every issue" (`Subject: too long, 56 characters (limit 50).`), and with main protected GitHub will **not** allow the merge.

## Step 22: a reviewer that reads your rules
- Rules no test can catch: never change an expected answer; no real addresses in new data or docs; the key never in the code; only cli.py prints (a test could, but none does); evidence in the PR; one change per PR.

## Step 23: a person for risky changes
- Could do real harm if wrong: client.py (guards, the request), sender.py (who gets what, retries), settings.py (the address and the key), and later guard.py. Also .github/, which decides what may merge.
- Low risk: issues/, docs/, notes/.

## Step 24: after the merge
- The checks let issue-02 with an `http://` link through: rule 4 only counts links, and our link pattern accepts `https?://`. Nothing says the link must be https.
- When the https rule arrives, the older test "two links, one of them http://, is one problem" disagrees. That is **my** call, not the code's: an http:// link is a problem of its own, so that issue now has **two** problems. I change the expected answer, on purpose, and the PR says why.

## Step 25: a guard for Claude Code
- From the hook's JSON the guard needs `tool_name` (which tool; strip the `mcp__resend__` prefix) and `tool_input`: `to`, `cc`, `bcc` for send-email, and each email in `emails` for send-batch-emails. Addresses can be a list, a string, a comma list or `Name <a@b.com>`.
- sara.ali@gmail.com → exit 2 with a reason; delivered@resend.dev → exit 0; another tool → exit 0.
- Decision: a tool the guard does not know exits 0. The guard owns the recipient rule only; the studio's send-guard still blocks the list-wide tools itself. JSON it cannot read exits 2, to be safe.
