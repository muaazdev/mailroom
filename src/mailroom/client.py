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

    def send(self, to: str, subject: str, text: str) -> Sent:
        guard_recipients([to])
        response = self.http.post("/emails", json=email_payload(to, subject, text))
        response.raise_for_status()
        return Sent(response.status_code, response.json()["id"])

    def get(self, email_id: str) -> dict[str, Any]:
        response = self.http.get(f"/emails/{email_id}")
        response.raise_for_status()
        return response.json()


def not_running(settings: ApiSettings) -> MailroomError:
    return MailroomError(
        f"The practice server is not running at {settings.url}. Start it in a second terminal: {PRACTICE_SERVER_HINT}"
    )
