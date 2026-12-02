import httpx
import pytest

from mailroom.client import ApiError, MailClient
from mailroom.errors import MailroomError
from mailroom.settings import ApiSettings

LOCAL = ApiSettings(url="http://localhost:4000", key="re_practice")


def answering(status: int, name: str, message: str, calls: list[int]) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(status, json={"statusCode": status, "name": name, "message": message})

    return httpx.MockTransport(handle)


def test_a_422_shows_the_servers_message_and_is_never_retried() -> None:
    calls: list[int] = []
    client = MailClient(LOCAL, answering(422, "validation_error", "Missing required field: subject", calls))
    with pytest.raises(ApiError, match="Missing required field: subject"):
        client.send("delivered@resend.dev", "", "Hello")
    assert len(calls) == 1


def test_a_404_says_the_id_is_unknown() -> None:
    client = MailClient(LOCAL, answering(404, "not_found", "Email not found", []))
    with pytest.raises(ApiError, match="No email with id does-not-exist"):
        client.get("does-not-exist")


def test_a_401_says_the_key_was_refused_and_is_never_retried() -> None:
    calls: list[int] = []
    client = MailClient(LOCAL, answering(401, "missing_api_key", "API key is invalid", calls))
    with pytest.raises(ApiError, match="RESEND_API_KEY"):
        client.send("delivered@resend.dev", "Hi", "Hello")
    assert len(calls) == 1


def test_no_connection_says_the_practice_server_is_not_running() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    client = MailClient(LOCAL, httpx.MockTransport(refuse))
    with pytest.raises(MailroomError, match="practice server is not running"):
        client.send("delivered@resend.dev", "Hi", "Hello")
