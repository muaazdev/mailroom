import asyncio
import json
from pathlib import Path

import httpx

from mailroom.cli import build_plan_for
from mailroom.report import read_sent, summarize, write_sent
from mailroom.sender import send_plan
from mailroom.settings import ApiSettings

LOCAL = ApiSettings(url="http://localhost:4000", key="re_practice")


def ok_server() -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": "id-" + json.loads(request.content)["to"][0]})

    return httpx.MockTransport(handle)


def test_after_a_send_to_all_24_the_report_says_8_per_group_and_no_failures(tmp_path: Path) -> None:
    plan = build_plan_for("issues/issue-01.md", "data/subscribers.csv", "2026-12-07")
    results = asyncio.run(send_plan(plan, LOCAL, at_once=5, transport=ok_server()))
    sent = tmp_path / "sent.json"
    write_sent(plan, results, sent)
    report = summarize(read_sent(sent))
    assert report.by_group == {"tea-curious": 8, "gift-buyers": 8, "daily-drinkers": 8}
    assert report.failures == []


def test_a_failed_email_shows_up_in_the_report(tmp_path: Path) -> None:
    plan = build_plan_for("issues/issue-01.md", "data/subscribers.csv", "2026-12-07")

    def handle(request: httpx.Request) -> httpx.Response:
        to = json.loads(request.content)["to"][0]
        if to == "ayesha.khan@example.com":
            return httpx.Response(422, json={"statusCode": 422, "name": "validation_error", "message": "bad"})
        return httpx.Response(200, json={"id": "id-" + to})

    results = asyncio.run(send_plan(plan, LOCAL, at_once=5, transport=httpx.MockTransport(handle)))
    sent = tmp_path / "sent.json"
    write_sent(plan, results, sent)
    report = summarize(read_sent(sent))
    assert report.by_group["tea-curious"] == 7
    assert [f.to for f in report.failures] == ["ayesha.khan@example.com"]
