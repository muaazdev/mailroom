import json

import httpx
import pytest

from mailroom.client import MailClient, guard_recipients, guard_server
from mailroom.errors import MailroomError
from mailroom.settings import ApiSettings

LOCAL = ApiSettings(url="http://localhost:4000", key="re_practice")


def fake_server(seen: list[httpx.Request]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.method == "POST":
            return httpx.Response(200, json={"id": "abc-123"})
        return httpx.Response(200, json={"id": "abc-123", "last_event": "email.delivered"})

    return httpx.MockTransport(handle)


def test_send_posts_the_email_with_the_key_as_a_bearer_header() -> None:
    seen: list[httpx.Request] = []
    sent = MailClient(LOCAL, fake_server(seen)).send("delivered@resend.dev", "Hi", "Hello")
    assert (sent.status_code, sent.id) == (200, "abc-123")
    request = seen[0]
    assert request.url.path == "/emails"
    assert request.headers["Authorization"] == "Bearer re_practice"
    assert json.loads(request.content)["to"] == ["delivered@resend.dev"]


def test_a_gmail_recipient_is_refused_before_any_request() -> None:
    seen: list[httpx.Request] = []
    with pytest.raises(MailroomError, match="sara.ali@gmail.com"):
        MailClient(LOCAL, fake_server(seen)).send("sara.ali@gmail.com", "Hi", "Hello")
    assert seen == []


def test_the_real_service_is_refused() -> None:
    with pytest.raises(MailroomError, match="only against localhost"):
        guard_server("https://api.resend.com")


def test_practice_addresses_pass_the_recipient_rule() -> None:
    guard_recipients(["delivered@resend.dev", "ayesha.khan@example.com"])
