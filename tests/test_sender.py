import asyncio
import json

import httpx

from mailroom.plan import Plan, PlanEntry
from mailroom.sender import send_plan
from mailroom.settings import ApiSettings
from datetime import date

LOCAL = ApiSettings(url="http://localhost:4000", key="re_practice")


def plan_of(n: int) -> Plan:
    entries = [PlanEntry(to=f"person{i}@example.com", subject="Hi", text=f"Hello {i}") for i in range(n)]
    return Plan(issue="issues/issue-01.md", run_date=date(2026, 12, 7), entries=entries)


class Server:
    """A fake server that answers slowly and counts how many requests run at once."""

    def __init__(self) -> None:
        self.running = 0
        self.most = 0
        self.received: list[str] = []

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.running += 1
        self.most = max(self.most, self.running)
        await asyncio.sleep(0.01)
        self.running -= 1
        to = json.loads(request.content)["to"][0]
        self.received.append(to)
        return httpx.Response(200, json={"id": f"id-{to}"})


def test_results_come_back_in_the_plans_order() -> None:
    server = Server()
    results = asyncio.run(send_plan(plan_of(12), LOCAL, at_once=5, latency=0, transport=httpx.MockTransport(server.handle)))
    assert [r.to for r in results] == [f"person{i}@example.com" for i in range(12)]
    assert all(r.id == f"id-{r.to}" for r in results)


def test_never_more_than_5_requests_run_at_once() -> None:
    server = Server()
    asyncio.run(send_plan(plan_of(24), LOCAL, at_once=5, latency=0, transport=httpx.MockTransport(server.handle)))
    assert server.most == 5
    assert len(server.received) == 24


def test_at_once_1_sends_one_by_one() -> None:
    server = Server()
    asyncio.run(send_plan(plan_of(6), LOCAL, at_once=1, latency=0, transport=httpx.MockTransport(server.handle)))
    assert server.most == 1
