"""Talking to the mail server's REST API. Sending works only against localhost."""
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx

from mailroom.errors import MailroomError
from mailroom.settings import FROM_ADDRESS, PRACTICE_DOMAINS, PRACTICE_SERVER_HINT, ApiSettings

LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def is_practice_address(address: str) -> bool:
    """The recipient rule: only made-up and practice addresses may ever receive mail."""
    return address.strip().lower().endswith(PRACTICE_DOMAINS)


def guard_recipients(addresses: list[str]) -> None:
    for address in addresses:
        if not is_practice_address(address):
            raise MailroomError(
                f"Refused to send to {address}: only {' and '.join(PRACTICE_DOMAINS)} addresses may get practice mail."
            )


def guard_server(url: str) -> None:
    host = urlparse(url).hostname or ""
    if host not in LOCAL_HOSTS:
        raise MailroomError(f"Refused to send through {url}: sending works only against localhost.")


class ApiError(MailroomError):
    """The server answered, and said no. Never retried: the same request fails the same way."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def server_message(response: httpx.Response) -> str:
    """The error body has statusCode, name and message. Show the name and the message."""
    try:
        body = response.json()
        return f"{body.get('name', 'error')}: {body.get('message', response.text)}"
    except ValueError:
        return response.text or response.reason_phrase


def check_response(response: httpx.Response, email_id: str | None = None) -> None:
    """Handle each status on purpose."""
    status = response.status_code
    if status < 400:
        return
    if status == 401:
        raise ApiError(status, f"The server refused the key (401, {server_message(response)}). Check RESEND_API_KEY.")
    if status == 404:
        raise ApiError(status, f"No email with id {email_id} (404).")
    if status == 409:
        raise ApiError(status, f"The idempotency key was already used for a different email (409, {server_message(response)}).")
    if status == 422:
        raise ApiError(status, f"The server refused the email (422, {server_message(response)}).")
    raise ApiError(status, f"The server answered {status} ({server_message(response)}).")


@dataclass(frozen=True)
class Sent:
    status_code: int
    id: str


def email_payload(to: str, subject: str, text: str) -> dict[str, Any]:
    """Python data that httpx turns into the JSON request body."""
    return {"from": FROM_ADDRESS, "to": [to], "subject": subject, "text": text}


class MailClient:
    """A small client for POST /emails and GET /emails/{id}."""

    def __init__(self, settings: ApiSettings, transport: httpx.BaseTransport | None = None) -> None:
        guard_server(settings.url)
        self.settings = settings
        self.http = httpx.Client(
            base_url=settings.url,
            headers={"Authorization": f"Bearer {settings.key}"},
            timeout=10.0,
            transport=transport,
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            return self.http.request(method, path, **kwargs)
        except httpx.ConnectError:
            raise not_running(self.settings) from None

    def send(self, to: str, subject: str, text: str, idempotency_key: str | None = None) -> Sent:
        guard_recipients([to])
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        response = self._request("POST", "/emails", json=email_payload(to, subject, text), headers=headers)
        check_response(response)
        return Sent(response.status_code, response.json()["id"])

    def get(self, email_id: str) -> dict[str, Any]:
        response = self._request("GET", f"/emails/{email_id}")
        check_response(response, email_id)
        return response.json()


def not_running(settings: ApiSettings) -> MailroomError:
    return MailroomError(
        f"The practice server is not running at {settings.url}. Start it in a second terminal: {PRACTICE_SERVER_HINT}"
    )
