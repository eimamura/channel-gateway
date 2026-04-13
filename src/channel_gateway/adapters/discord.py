import logging
from datetime import datetime, timezone

import httpx
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

from channel_gateway.adapters.base import BaseAdapter
from channel_gateway.models import CommonMessage

logger = logging.getLogger(__name__)

DISCORD_API_BASE = "https://discord.com/api/v10"


def verify_discord_signature(
    body: bytes, signature: str, timestamp: str, public_key: str
) -> bool:
    try:
        key = VerifyKey(bytes.fromhex(public_key))
        key.verify(timestamp.encode() + body, bytes.fromhex(signature))
        return True
    except (BadSignatureError, Exception):
        return False


class DiscordAdapter(BaseAdapter):
    provider_name = "discord"

    def __init__(self, bot_token: str | None = None) -> None:
        self._token = bot_token

    def normalize(self, payload: dict) -> CommonMessage | None:
        # Ignore non-MESSAGE_CREATE events (interaction PING handled separately)
        if payload.get("type") not in (None, 0):
            return None

        author = payload.get("author", {})
        # Ignore bot messages to prevent echo loops
        if author.get("bot"):
            return None

        channel_id = payload.get("channel_id", "")
        user_id = author.get("id", "")
        message_id = payload.get("id", "")
        text = payload.get("content", "")

        raw_ts = payload.get("timestamp")
        if raw_ts:
            timestamp = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        else:
            timestamp = datetime.now(timezone.utc)

        return CommonMessage(
            provider="discord",
            user_id=user_id,
            channel_id=channel_id,
            message_id=message_id,
            text=text,
            timestamp=timestamp,
            raw=payload,
        )

    async def send_message(self, channel_id: str, text: str) -> dict:
        logger.info("Discord send_message channel=%s", channel_id)
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{DISCORD_API_BASE}/channels/{channel_id}/messages",
                headers={"Authorization": f"Bot {self._token}"},
                json={"content": text},
            )
        logger.info("Discord send_message status=%s", response.status_code)
        return response.json()

    async def reply_message(
        self, channel_id: str, text: str, message_id: str | None = None
    ) -> dict:
        logger.info("Discord reply_message channel=%s message_id=%s", channel_id, message_id)
        body: dict = {"content": text}
        if message_id:
            body["message_reference"] = {"message_id": message_id}
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{DISCORD_API_BASE}/channels/{channel_id}/messages",
                headers={"Authorization": f"Bot {self._token}"},
                json=body,
            )
        logger.info("Discord reply_message status=%s", response.status_code)
        return response.json()
