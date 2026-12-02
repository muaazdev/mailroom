# Reviewing a Mailroom pull request

Read AGENTS.md first. Cite the rule by its heading below when you flag something.
The checks (pytest, pyright, mailroom check) already ran; spend your attention on what they cannot see.

## Rules no test can catch (check these first)

1. **Expected answers never change to make a test pass.** In the diff, does any existing test's expected value change? If so, the PR must say why, and the author (not the code) must have decided it.
2. **Tests come first, one per behavior, named for it.** Does every new behavior have a test whose name says what it checks? Would the new test fail if the new code did nothing?
3. **Today's date is read only in `cli.py`.** No `date.today()`, `datetime.now()` or `time.time()` used as a date anywhere else.
4. **Only `cli.py` prints.** No `print(` in any other module.
5. **No real addresses, ever.** Every address in code, data, tests and docs is @example.com or @resend.dev. Sending works only against localhost. Both guards (`guard_server`, `guard_recipients`) stay in front of every request.
6. **The key and the server's address come from the environment.** No key, token or non-local URL written into the code.
7. **Outside data goes through a model.** CSV rows, plan.json and sent.json are validated with Pydantic before use. Our own rules (meaning) live outside the model (shape).
8. **Failures are handled on purpose.** No bare `except:` and no `except Exception` that hides an error. A user's mistake is one plain sentence and exit code 2, never a traceback. Never retry a 4xx.
9. **Retries are safe.** Every send carries an idempotency key made from the issue and the recipient; only no connection, a timeout, 429 and 5xx are retried, at most 3 tries.
10. **Objects, not raw rows.** Subscriber and Issue are passed around; column names appear only in the CSV reader.

## Rules the checks also cover (confirm, don't re-run)

11. Every function has type hints; pyright strict is clean.
12. Every file in `issues/` passes `mailroom check`.

## The pull request itself

13. **Evidence, not claims.** The template's Evidence section has real pasted output.
14. **One change.** Can the PR be described in one sentence? If it touches sending code, the Risk section says so.

## How to answer

- Lead with anything that breaks rules 1, 5, 6 or 9: those can send the wrong email or hide a wrong answer.
- For each finding: the rule number, the file and line, what is wrong, and a suggested fix.
- If nothing breaks a rule, say so in one line. Don't pad the review.
