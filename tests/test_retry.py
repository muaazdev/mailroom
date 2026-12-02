import asyncio
from datetime import date

import httpx

from mailroom.plan import Plan, PlanEntry
from mailroom.sender import idempotency_key, send_plan
from mailroom.settings import ApiSettings

LOCAL = ApiSettings(url="http://localhost:4000", key="re_practice")
ONE = Plan(
    issue="issues/issue-01.md",
    run_date=date(2026, 12, 7),
    entries=[PlanEntry(to="delivered@resend.dev", subject="Hi", text="Hello")],
)


def answers(*statuses: int) -> tuple[httpx.MockTransport, list[httpx.Request]]:
    """A fake server that gives these answers in turn. 0 means: refuse the connection."""
    seen: list[httpx.Request] = []
    queue = list(statuses)

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        status = queue.pop(0)
        if status == 0:
            raise httpx.ConnectError("refused", request=request)
        if status >= 400:
            return httpx.Response(status, json={"statusCode": status, "name": "x", "message": "no"})
        return httpx.Response(200, json={"id": "ok-1"})

    return httpx.MockTransport(handle), seen


def send(transport: httpx.MockTransport) -> list[str | None]:
    results = asyncio.run(send_plan(ONE, LOCAL, transport=transport, retry_wait=0))
    return [r.id for r in results]


def test_a_503_then_success_is_retried() -> None:
    transport, seen = answers(503, 200)
    assert send(transport) == ["ok-1"]
    assert len(seen) == 2


def test_no_connection_and_a_429_are_retried() -> None:
    transport, seen = answers(0, 429, 200)
    assert send(transport) == ["ok-1"]
    assert len(seen) == 3


def test_at_most_3_tries() -> None:
    transport, seen = answers(500, 500, 500, 200)
    assert send(transport) == [None]
    assert len(seen) == 3


def test_a_4xx_is_never_retried() -> None:
    for status in (400, 401, 404, 409, 422):
        transport, seen = answers(status, 200)
        assert send(transport) == [None]
        assert len(seen) == 1


def test_every_try_carries_the_same_idempotency_key() -> None:
    transport, seen = answers(503, 200)
    send(transport)
    keys = {request.headers["Idempotency-Key"] for request in seen}
    assert keys == {idempotency_key("issues/issue-01.md", "delivered@resend.dev")}


def test_the_key_is_made_from_the_issue_and_the_recipient() -> None:
    assert idempotency_key("issues/issue-01.md", "a@example.com") != idempotency_key("issues/issue-01.md", "b@example.com")
    assert idempotency_key("issues/issue-01.md", "a@example.com") != idempotency_key("issues/issue-02.md", "a@example.com")
