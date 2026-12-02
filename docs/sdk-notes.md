# Reading the resend SDK (step 18)

Version read: `resend` 2.56.2. Paths are inside `.venv/lib/python3.12/site-packages/resend/`.

| Question | Where | What it does |
|---|---|---|
| Where is the request built? | `request.py:39` `Request.perform` → `request.py:92` `make_request`, URL from `request.py:41` `f"{resend.api_url}{self.path}"` | Headers (key as Bearer, `Idempotency-Key` at `request.py:85`) and JSON body, then the HTTP client. |
| Where does an error become an exception? | `exceptions.py:229` `raise_for_code_and_type` | Maps the body's `statusCode` and `name` to `ValidationError`, `MissingApiKeyError`, `RateLimitError`, ... |
| What is its timeout? | `http_client_requests.py:13` `timeout: int = 30` | 30 seconds per request. |
| Does it retry? | nowhere | **No.** A timeout, a 429 or a 5xx goes straight to the caller. |
| Where does the address come from? | `__init__.py:160` `api_url = os.environ.get("RESEND_API_URL", ...)` | Read **once, at import**. Set it before `import resend`. No localhost guard. |

## Side by side

```python
# httpx (src/mailroom/client.py)
http.post("/emails", json={"from": ..., "to": [to], "subject": s, "text": t},
          headers={"Idempotency-Key": key})

# the SDK (examples/send_with_sdk.py)
resend.Emails.send({"from": ..., "to": [to], "subject": s, "text": t},
                   {"idempotency_key": key})
```

## What it leaves to us
- Retries, and only for what can succeed later: no connection, a timeout, 429, 5xx.
- Idempotency keys, so a retry can never send twice.
- Our guards: localhost only, practice recipients only.
- Sending many at once with a limit.

**Decision:** Mailroom keeps httpx. The SDK stays a dev dependency for this comparison.
