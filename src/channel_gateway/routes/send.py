import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from channel_gateway.adapters.base import BaseAdapter

logger = logging.getLogger(__name__)

router = APIRouter()


class SendRequest(BaseModel):
    provider: str
    channel_id: str
    text: str


def _get_adapter_registry() -> dict[str, BaseAdapter]:
    from channel_gateway.adapters.discord import DiscordAdapter
    from channel_gateway.adapters.slack import SlackAdapter
    from channel_gateway.adapters.whatsapp import WhatsAppAdapter
    from channel_gateway.config import get_settings

    s = get_settings()
    return {
        "discord": DiscordAdapter(bot_token=s.discord_bot_token),
        "slack": SlackAdapter(bot_token=s.slack_bot_token),
        "whatsapp": WhatsAppAdapter(
            access_token=s.whatsapp_access_token,
            phone_number_id=s.whatsapp_phone_number_id,
        ),
    }


@router.post("/send")
async def send(request: SendRequest) -> dict:
    registry = _get_adapter_registry()
    adapter = registry.get(request.provider)
    if adapter is None:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {request.provider}")
    logger.info("Manual send provider=%s channel=%s", request.provider, request.channel_id)
    result = await adapter.send_message(request.channel_id, request.text)
    return {"result": result}
