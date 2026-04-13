import hashlib
import hmac

import httpx
import pytest
import respx

from channel_gateway.adapters.slack import SlackAdapter, verify_slack_signature


SAMPLE_EVENT_PAYLOAD = {
    "type": "event_callback",
    "event": {
        "type": "message",
        "user": "U123",
        "channel": "C123",
        "ts": "1744452000.000001",
        "text": "hello slack",
    },
}


def test_normalize_message() -> None:
    adapter = SlackAdapter()
    msg = adapter.normalize(SAMPLE_EVENT_PAYLOAD)
    assert msg is not None
    assert msg.provider == "slack"
    assert msg.user_id == "U123"
    assert msg.channel_id == "C123"
    assert msg.text == "hello slack"


def test_normalize_ignores_bot_message() -> None:
    adapter = SlackAdapter()
    payload = {
        "type": "event_callback",
        "event": {**SAMPLE_EVENT_PAYLOAD["event"], "bot_id": "BABC"},
    }
    assert adapter.normalize(payload) is None


def test_normalize_ignores_message_subtype() -> None:
    adapter = SlackAdapter()
    payload = {
        "type": "event_callback",
        "event": {**SAMPLE_EVENT_PAYLOAD["event"], "subtype": "message_changed"},
    }
    assert adapter.normalize(payload) is None


def test_normalize_non_message_event() -> None:
    adapter = SlackAdapter()
    payload = {"type": "event_callback", "event": {"type": "reaction_added"}}
    assert adapter.normalize(payload) is None


def test_signature_verify_valid() -> None:
    secret = "my_secret"
    body = b'{"type":"event_callback"}'
    timestamp = "1744452000"
    base = f"v0:{timestamp}:{body.decode()}"
    sig = "v0=" + hmac.new(secret.encode(), base.encode(), hashlib.sha256).hexdigest()
    assert verify_slack_signature(body, timestamp, sig, secret) is True


def test_signature_verify_invalid() -> None:
    assert verify_slack_signature(b"body", "ts", "v0=badsig", "secret") is False


@respx.mock
async def test_send_message() -> None:
    respx.post("https://slack.com/api/chat.postMessage").mock(
        return_value=httpx.Response(200, json={"ok": True, "ts": "123"})
    )
    adapter = SlackAdapter(bot_token="xoxb-fake")
    result = await adapter.send_message("C123", "hello")
    assert result["ok"] is True


@respx.mock
async def test_reply_message_thread() -> None:
    route = respx.post("https://slack.com/api/chat.postMessage").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    adapter = SlackAdapter(bot_token="xoxb-fake")
    await adapter.reply_message("C123", "echo: hi", "1744452000.000001")
    import json
    body = json.loads(route.calls[0].request.content)
    assert body["thread_ts"] == "1744452000.000001"
