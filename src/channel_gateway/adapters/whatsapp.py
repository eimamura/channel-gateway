import logging
from datetime import datetime, timezone

import httpx

from channel_gateway.adapters.base import BaseAdapter
from channel_gateway.models import CommonMessage

logger = logging.getLogger(__name__)

GRAPH_API_BASE = "https://graph.facebook.com/v21.0"


class WhatsAppAdapter(BaseAdapter):
    provider_name = "whatsapp"

    def __init__(
        self,
        access_token: str | None = None,
        phone_number_id: str | None = None,
    ) -> None:
        self._token = access_token
        self._phone_number_id = phone_number_id

    def normalize(self, payload: dict) -> CommonMessage | None:
        try:
            value = payload["entry"][0]["changes"][0]["value"]
        except (KeyError, IndexError):
            return None

        messages = value.get("messages")
        if not messages:
            # Status update or other non-message event — ignore silently
            return None

        msg = messages[0]
        if msg.get("type") != "text":
            return None

        user_id = msg.get("from", "")
        message_id = msg.get("id", "")
        text = msg.get("text", {}).get("body", "")
        channel_id = value.get("metadata", {}).get("phone_number_id", self._phone_number_id or "")

        raw_ts = msg.get("timestamp", "")
        try:
            timestamp = datetime.fromtimestamp(int(raw_ts), tz=timezone.utc)
        except (ValueError, TypeError):
            timestamp = datetime.now(timezone.utc)

        return CommonMessage(
            provider="whatsapp",
            user_id=user_id,
            channel_id=channel_id,
            message_id=message_id,
            text=text,
            timestamp=timestamp,
            raw=payload,
        )

    async def send_message(self, channel_id: str, text: str) -> dict:
        phone_number_id = self._phone_number_id or channel_id
        logger.info("WhatsApp send_message to=%s", channel_id)
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{GRAPH_API_BASE}/{phone_number_id}/messages",
                headers={"Authorization": f"Bearer {self._token}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": channel_id,
                    "type": "text",
                    "text": {"body": text},
                },
            )
        logger.info("WhatsApp send_message status=%s", response.status_code)
        return response.json()

    async def reply_message(
        self, channel_id: str, text: str, message_id: str | None = None
    ) -> dict:
        phone_number_id = self._phone_number_id or channel_id
        logger.info("WhatsApp reply_message to=%s message_id=%s", channel_id, message_id)
        body: dict = {
            "messaging_product": "whatsapp",
            "to": channel_id,
            "type": "text",
            "text": {"body": text},
        }
        if message_id:
            body["context"] = {"message_id": message_id}
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{GRAPH_API_BASE}/{phone_number_id}/messages",
                headers={"Authorization": f"Bearer {self._token}"},
                json=body,
            )
        logger.info("WhatsApp reply_message status=%s", response.status_code)
        return response.json()
