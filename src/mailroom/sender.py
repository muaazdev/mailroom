"""Sending a whole plan: many requests at the same time, with a limit."""
import asyncio
from dataclasses import dataclass

import httpx

from mailroom.client import ApiError, check_response, email_payload, guard_recipients, guard_server, not_running
from mailroom.errors import MailroomError
from mailroom.plan import Plan, PlanEntry
from mailroom.settings import ApiSettings


@dataclass(frozen=True)
class Result:
    to: str
    id: str | None
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


async def send_entry(
    http: httpx.AsyncClient, entry: PlanEntry, limit: asyncio.Semaphore, latency: float
) -> Result:
    async with limit:
        await asyncio.sleep(latency)  # stands in for the internet
        response = await http.post("/emails", json=email_payload(entry.to, entry.subject, entry.text))
    try:
        check_response(response)
    except ApiError as error:
        return Result(entry.to, None, str(error))
    return Result(entry.to, response.json()["id"])


async def send_plan(
    plan: Plan,
    settings: ApiSettings,
    at_once: int = 1,
    latency: float = 0.0,
    transport: httpx.AsyncBaseTransport | None = None,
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
        try:
            return list(await asyncio.gather(*(send_entry(http, e, limit, latency) for e in plan.entries)))
        except httpx.ConnectError:
            raise not_running(settings) from None
