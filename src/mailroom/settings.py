"""Fixed values for the Steep Club, and the settings that come from the environment."""
import os
from dataclasses import dataclass

FROM_ADDRESS = "Kettlebird Tea <onboarding@resend.dev>"
COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://kettlebird.example/unsubscribe"
PRACTICE_DOMAINS = ("@example.com", "@resend.dev")
PRACTICE_SERVER_HINT = "npx emulate@0.12.3 start --service resend"


@dataclass(frozen=True)
class ApiSettings:
    url: str
    key: str


def api_settings() -> ApiSettings:
    """The server's address and the key come from the environment, never from the code."""
    return ApiSettings(
        url=os.environ.get("RESEND_API_URL", "http://localhost:4000").rstrip("/"),
        key=os.environ.get("RESEND_API_KEY", "re_practice"),
    )
