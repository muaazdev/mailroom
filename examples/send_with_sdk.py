"""Step 18: the same single send, written with the official resend SDK, for comparison.

Run against the practice server:  uv run python examples/send_with_sdk.py
Mailroom itself sends with httpx (see src/mailroom/client.py); docs/sdk-notes.md says why.
"""
import os
import sys

from mailroom.client import guard_recipients, guard_server
from mailroom.settings import FROM_ADDRESS, api_settings

settings = api_settings()
guard_server(settings.url)  # the SDK has no such guard: it would send to api.resend.com
os.environ["RESEND_API_URL"] = settings.url  # the SDK reads this once, when it is imported

import resend  # noqa: E402

resend.api_key = settings.key
to = sys.argv[1] if len(sys.argv) > 1 else "delivered@resend.dev"
guard_recipients([to])
sent = resend.Emails.send(
    {"from": FROM_ADDRESS, "to": [to], "subject": "Sent with the SDK", "text": "Hello from the resend SDK."}
)
print(f"Sent with the SDK: id {sent['id']}")
