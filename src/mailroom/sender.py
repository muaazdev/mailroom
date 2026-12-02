"""Sending a whole plan: many requests at the same time, with a limit, safe retries and keys."""
import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import PurePosixPath

import httpx

from mailroom.client import ApiError, check_response, email_payload, guard_recipients, guard_server, not_running
from mailroom.errors import MailroomError
from mailroom.plan import Plan, PlanEntry
from mailroom.settings import ApiSettings

MAX_TRIES = 3
RETRY_STATUSES = {429, 500, 502, 503, 504}

OnRetry = Callable[[str, int, float, str], None]  # recipient, next try number, wait, why


@dataclass(frozen=True)
class Result:
    to: str
    id: str | None
    error: str | None = None
    tries: int = 1

    @property
    def ok(self) -> bool:
        return self.error is None


def idempotency_key(issue: str, recipient: str) -> str:
    """Made from the issue and the recipient: the same email always has the same key."""
    return f"mailroom/{PurePosixPath(issue).stem}/{recipient.lower()}"


def can_succeed_later(status: int) -> bool:
    return status in RETRY_STATUSES or status >= 500


async def send_entry(
    http: httpx.AsyncClient,
    plan: Plan,
    entry: PlanEntry,
    limit: asyncio.Semaphore,
    latency: float,
    retry_wait: float,
    on_retry: OnRetry | None,
) -> Result:
    key = idempotency_key(plan.issue, entry.to)
    payload = email_payload(entry.to, entry.subject, entry.text)
    why = ""
    for attempt in range(1, MAX_TRIES + 1):
        async with limit:
            await asyncio.sleep(latency)  # stands in for the internet
            try:
                response = await http.post("/emails", json=payload, headers={"Idempotency-Key": key})
            except (httpx.ConnectError, httpx.TimeoutException) as error:
                response = None
                why = "no connection" if isinstance(error, httpx.ConnectError) else "timeout"
        if response is not None:
            if not can_succeed_later(response.status_code):
                try:
                    check_response(response)
                except ApiError as error:
                    return Result(entry.to, None, str(error), attempt)
                return Result(entry.to, response.json()["id"], None, attempt)
            why = f"status {response.status_code}"
        if attempt < MAX_TRIES:
            wait = retry_wait * 2 ** (attempt - 1)  # growing waits: 1x, 2x
            if on_retry:
                on_retry(entry.to, attempt + 1, wait, why)
            await asyncio.sleep(wait)
    return Result(entry.to, None, f"gave up after {MAX_TRIES} tries ({why})", MAX_TRIES)


async def send_plan(
    plan: Plan,
    settings: ApiSettings,
    at_once: int = 1,
    latency: float = 0.0,
    transport: httpx.AsyncBaseTransport | None = None,
    retry_wait: float = 0.5,
    on_retry: OnRetry | None = None,
) -> list[Result]:
    """Send every entry, at most `at_once` at a time. Results come back in the plan's order."""
    guard_server(settings.url)
    guard_recipients([entry.to for entry in plan.entries])  # before any request
    if at_once < 1:
        raise MailroomError("--at-once must be 1 or more.")
    limit = asyncio.Semaphore(at_once)
    async with httpx.AsyncClient(
        base_url=settings.url,
        headers={"Authorization": f"Bearer {settings.key}"},
        timeout=10.0,
        transport=transport,
    ) as http:
        results = await asyncio.gather(
            *(send_entry(http, plan, e, limit, latency, retry_wait, on_retry) for e in plan.entries)
        )
    if results and all(r.error and "no connection" in r.error for r in results):
        raise not_running(settings)
    return list(results)
