import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from channel_gateway.adapters.base import BaseAdapter
from channel_gateway.config import get_settings
from channel_gateway.logic import handle_message

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_adapters() -> dict[str, BaseAdapter]:
    from channel_gateway.adapters.discord import DiscordAdapter
    from channel_gateway.adapters.slack import SlackAdapter
    from channel_gateway.adapters.whatsapp import WhatsAppAdapter

    s = get_settings()
    return {
        "discord": DiscordAdapter(bot_token=s.discord_bot_token),
        "slack": SlackAdapter(bot_token=s.slack_bot_token),
        "whatsapp": WhatsAppAdapter(
            access_token=s.whatsapp_access_token,
            phone_number_id=s.whatsapp_phone_number_id,
        ),
    }


@router.get("/webhook/whatsapp")
async def whatsapp_verify(request: Request) -> PlainTextResponse:
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    settings = get_settings()

    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        logger.info("WhatsApp hub verification successful")
        return PlainTextResponse(challenge or "")
    logger.warning("WhatsApp hub verification failed")
    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook/discord")
async def webhook_discord(request: Request) -> JSONResponse:
    from channel_gateway.adapters.discord import verify_discord_signature

    body = await request.body()
    settings = get_settings()
    signature = request.headers.get("X-Signature-Ed25519", "")
    timestamp = request.headers.get("X-Signature-Timestamp", "")

    if settings.discord_public_key and not verify_discord_signature(
        body, signature, timestamp, settings.discord_public_key
    ):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()

    # Handle Discord PING (interaction endpoint verification)
    if payload.get("type") == 1:
        return JSONResponse({"type": 1})

    adapters = _get_adapters()
    adapter = adapters["discord"]
    message = adapter.normalize(payload)
    if message is None:
        logger.debug("Discord: ignored event")
        return JSONResponse({"status": "ignored"})

    logger.info("Discord: received message from user=%s channel=%s", message.user_id, message.channel_id)
    await handle_message(message, adapter)
    return JSONResponse({"status": "ok"})


@router.post("/webhook/slack")
async def webhook_slack(request: Request) -> JSONResponse:
    from channel_gateway.adapters.slack import verify_slack_signature

    body = await request.body()
    settings = get_settings()
    timestamp = request.headers.get("X-Slack-Request-Timestamp", "")
    signature = request.headers.get("X-Slack-Signature", "")

    payload = await request.json()

    # Handle URL verification challenge BEFORE signature check
    if payload.get("type") == "url_verification":
        logger.info("Slack URL verification challenge")
        return JSONResponse({"challenge": payload.get("challenge")})

    if settings.slack_signing_secret and not verify_slack_signature(
        body, timestamp, signature, settings.slack_signing_secret
    ):
        raise HTTPException(status_code=401, detail="Invalid signature")

    adapters = _get_adapters()
    adapter = adapters["slack"]
    message = adapter.normalize(payload)
    if message is None:
        logger.debug("Slack: ignored event")
        return JSONResponse({"status": "ignored"})

    logger.info("Slack: received message from user=%s channel=%s", message.user_id, message.channel_id)
    await handle_message(message, adapter)
    return JSONResponse({"status": "ok"})


@router.post("/webhook/whatsapp")
async def webhook_whatsapp(request: Request) -> JSONResponse:
    payload = await request.json()
    adapters = _get_adapters()
    adapter = adapters["whatsapp"]
    message = adapter.normalize(payload)
    if message is None:
        logger.debug("WhatsApp: ignored event (status update or unsupported type)")
        return JSONResponse({"status": "ignored"})

    logger.info("WhatsApp: received message from user=%s", message.user_id)
    await handle_message(message, adapter)
    return JSONResponse({"status": "ok"})
