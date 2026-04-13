import pytest
import respx
import httpx
from nacl.signing import SigningKey

from channel_gateway.adapters.discord import DiscordAdapter, verify_discord_signature


SAMPLE_MESSAGE_PAYLOAD = {
    "id": "msg001",
    "channel_id": "chan001",
    "content": "hello world",
    "timestamp": "2026-04-12T10:00:00+00:00",
    "author": {"id": "user001", "bot": False},
}


def test_normalize_message() -> None:
    adapter = DiscordAdapter()
    msg = adapter.normalize(SAMPLE_MESSAGE_PAYLOAD)
    assert msg is not None
    assert msg.provider == "discord"
    assert msg.user_id == "user001"
    assert msg.channel_id == "chan001"
    assert msg.message_id == "msg001"
    assert msg.text == "hello world"


def test_normalize_ignores_bot_message() -> None:
    adapter = DiscordAdapter()
    payload = {**SAMPLE_MESSAGE_PAYLOAD, "author": {"id": "bot001", "bot": True}}
    assert adapter.normalize(payload) is None


def test_normalize_missing_content() -> None:
    adapter = DiscordAdapter()
    payload = {**SAMPLE_MESSAGE_PAYLOAD, "content": ""}
    msg = adapter.normalize(payload)
    assert msg is not None
    assert msg.text == ""


def test_normalize_no_timestamp() -> None:
    adapter = DiscordAdapter()
    payload = {k: v for k, v in SAMPLE_MESSAGE_PAYLOAD.items() if k != "timestamp"}
    msg = adapter.normalize(payload)
    assert msg is not None


def test_signature_verify_valid() -> None:
    signing_key = SigningKey.generate()
    public_key = signing_key.verify_key.encode().hex()
    timestamp = "1234567890"
    body = b'{"type":1}'
    signed = signing_key.sign(timestamp.encode() + body)
    signature = signed.signature.hex()
    assert verify_discord_signature(body, signature, timestamp, public_key) is True


def test_signature_verify_invalid() -> None:
    signing_key = SigningKey.generate()
    public_key = signing_key.verify_key.encode().hex()
    assert verify_discord_signature(b"body", "badsig", "ts", public_key) is False


@respx.mock
async def test_send_message() -> None:
    respx.post("https://discord.com/api/v10/channels/chan001/messages").mock(
        return_value=httpx.Response(200, json={"id": "resp001"})
    )
    adapter = DiscordAdapter(bot_token="fake-token")
    result = await adapter.send_message("chan001", "hello")
    assert result["id"] == "resp001"


@respx.mock
async def test_reply_message_with_reference() -> None:
    route = respx.post("https://discord.com/api/v10/channels/chan001/messages").mock(
        return_value=httpx.Response(200, json={"id": "resp002"})
    )
    adapter = DiscordAdapter(bot_token="fake-token")
    result = await adapter.reply_message("chan001", "echo: hello", "msg001")
    assert result["id"] == "resp002"
    sent_body = route.calls[0].request.content
    import json
    body = json.loads(sent_body)
    assert body["message_reference"]["message_id"] == "msg001"
