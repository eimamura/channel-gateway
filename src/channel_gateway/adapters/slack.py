import hashlib
import hmac
import logging
from datetime import datetime, timezone

import httpx

from channel_gateway.adapters.base import BaseAdapter
from channel_gateway.models import CommonMessage

logger = logging.getLogger(__name__)

SLACK_API_BASE = "https://slack.com/api"


def verify_slack_signature(
    body: bytes, timestamp: str, signature: str, signing_secret: str
) -> bool:
    base = f"v0:{timestamp}:{body.decode()}"
    expected = "v0=" + hmac.new(  # type: ignore[attr-defined]
        signing_secret.encode(), base.encode(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


class SlackAdapter(BaseAdapter):
    provider_name = "slack"

    def __init__(self, bot_token: str | None = None) -> None:
        self._token = bot_token

    def normalize(self, payload: dict) -> CommonMessage | None:
        event = payload.get("event", {})
        # Only handle plain user messages
        if event.get("type") != "message":
            return None
        if event.get("bot_id") or event.get("subtype"):
            return None

        user_id = event.get("user", "")
        channel_id = event.get("channel", "")
        message_id = event.get("ts", "")
        thread_ts = event.get("thread_ts")
        text = event.get("text", "")

        raw_ts = event.get("ts", "")
        try:
            timestamp = datetime.fromtimestamp(float(raw_ts), tz=timezone.utc)
        except (ValueError, TypeError):
            timestamp = datetime.now(timezone.utc)

        return CommonMessage(
            provider="slack",
            user_id=user_id,
            channel_id=channel_id,
            conversation_id=thread_ts,
            message_id=message_id,
            text=text,
            timestamp=timestamp,
            raw=payload,
        )

    async def send_message(self, channel_id: str, text: str) -> dict:
        logger.info("Slack send_message channel=%s", channel_id)
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{SLACK_API_BASE}/chat.postMessage",
                headers={"Authorization": f"Bearer {self._token}"},
                json={"channel": channel_id, "text": text},
            )
        logger.info("Slack send_message status=%s", response.status_code)
        return response.json()

    async def reply_message(
        self, channel_id: str, text: str, message_id: str | None = None
    ) -> dict:
        logger.info("Slack reply_message channel=%s thread_ts=%s", channel_id, message_id)
        body: dict = {"channel": channel_id, "text": text}
        if message_id:
            body["thread_ts"] = message_id
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{SLACK_API_BASE}/chat.postMessage",
                headers={"Authorization": f"Bearer {self._token}"},
                json=body,
            )
        logger.info("Slack reply_message status=%s", response.status_code)
        return response.json()
