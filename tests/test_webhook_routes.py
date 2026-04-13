import hashlib
import hmac
import json

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from nacl.signing import SigningKey

from channel_gateway.main import app

client = TestClient(app)


# --- Discord ---

def test_discord_ping() -> None:
    signing_key = SigningKey.generate()
    public_key_hex = signing_key.verify_key.encode().hex()
    timestamp = "1744452000"
    body = json.dumps({"type": 1}).encode()
    sig = signing_key.sign(timestamp.encode() + body).signature.hex()

    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.discord_public_key = public_key_hex
        m.return_value = settings
        response = client.post(
            "/webhook/discord",
            content=body,
            headers={
                "X-Signature-Ed25519": sig,
                "X-Signature-Timestamp": timestamp,
                "Content-Type": "application/json",
            },
        )
    assert response.status_code == 200
    assert response.json() == {"type": 1}


def test_discord_invalid_signature() -> None:
    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.discord_public_key = "a" * 64
        m.return_value = settings
        response = client.post(
            "/webhook/discord",
            json={"type": 1},
            headers={
                "X-Signature-Ed25519": "bad",
                "X-Signature-Timestamp": "ts",
            },
        )
    assert response.status_code == 401


@respx.mock
def test_discord_echo_message() -> None:
    respx.post("https://discord.com/api/v10/channels/chan001/messages").mock(
        return_value=httpx.Response(200, json={"id": "r1"})
    )
    signing_key = SigningKey.generate()
    public_key_hex = signing_key.verify_key.encode().hex()
    timestamp = "1744452000"
    payload = {
        "id": "msg001",
        "channel_id": "chan001",
        "content": "hi",
        "timestamp": "2026-04-12T10:00:00+00:00",
        "author": {"id": "user001", "bot": False},
    }
    body = json.dumps(payload).encode()
    sig = signing_key.sign(timestamp.encode() + body).signature.hex()

    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.discord_public_key = public_key_hex
        settings.discord_bot_token = "fake"
        settings.slack_bot_token = None
        settings.slack_signing_secret = None
        settings.whatsapp_access_token = None
        settings.whatsapp_phone_number_id = None
        settings.whatsapp_verify_token = None
        m.return_value = settings
        response = client.post(
            "/webhook/discord",
            content=body,
            headers={
                "X-Signature-Ed25519": sig,
                "X-Signature-Timestamp": timestamp,
                "Content-Type": "application/json",
            },
        )
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- Slack ---

def test_slack_url_verification() -> None:
    response = client.post(
        "/webhook/slack",
        json={"type": "url_verification", "challenge": "abc123"},
    )
    assert response.status_code == 200
    assert response.json()["challenge"] == "abc123"


@respx.mock
def test_slack_echo_message() -> None:
    respx.post("https://slack.com/api/chat.postMessage").mock(
        return_value=httpx.Response(200, json={"ok": True})
    )
    payload = {
        "type": "event_callback",
        "event": {
            "type": "message",
            "user": "U123",
            "channel": "C123",
            "ts": "1744452000.000001",
            "text": "hello",
        },
    }
    secret = "test_secret"
    body = json.dumps(payload).encode()
    timestamp = "1744452000"
    base = f"v0:{timestamp}:{body.decode()}"
    sig = "v0=" + hmac.new(secret.encode(), base.encode(), hashlib.sha256).hexdigest()

    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.slack_signing_secret = secret
        settings.slack_bot_token = "xoxb-fake"
        settings.discord_public_key = None
        settings.discord_bot_token = None
        settings.whatsapp_access_token = None
        settings.whatsapp_phone_number_id = None
        settings.whatsapp_verify_token = None
        m.return_value = settings
        response = client.post(
            "/webhook/slack",
            content=body,
            headers={
                "X-Slack-Request-Timestamp": timestamp,
                "X-Slack-Signature": sig,
                "Content-Type": "application/json",
            },
        )
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- WhatsApp ---

def test_whatsapp_hub_verification() -> None:
    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.whatsapp_verify_token = "my_token"
        m.return_value = settings
        response = client.get(
            "/webhook/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "my_token",
                "hub.challenge": "challenge_xyz",
            },
        )
    assert response.status_code == 200
    assert response.text == "challenge_xyz"


def test_whatsapp_hub_verification_wrong_token() -> None:
    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.whatsapp_verify_token = "correct_token"
        m.return_value = settings
        response = client.get(
            "/webhook/whatsapp",
            params={
                "hub.mode": "subscribe",
                "hub.verify_token": "wrong_token",
                "hub.challenge": "xyz",
            },
        )
    assert response.status_code == 403


@respx.mock
def test_whatsapp_echo_message() -> None:
    respx.post("https://graph.facebook.com/v21.0/PN001/messages").mock(
        return_value=httpx.Response(200, json={"messages": [{"id": "wamid.r1"}]})
    )
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "metadata": {"phone_number_id": "PN001"},
                            "messages": [
                                {
                                    "id": "wamid.001",
                                    "from": "+1234567890",
                                    "type": "text",
                                    "text": {"body": "hi"},
                                    "timestamp": "1744452000",
                                }
                            ],
                        }
                    }
                ]
            }
        ]
    }
    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.whatsapp_access_token = "fake-token"
        settings.whatsapp_phone_number_id = "PN001"
        settings.whatsapp_verify_token = None
        settings.discord_public_key = None
        settings.discord_bot_token = None
        settings.slack_bot_token = None
        settings.slack_signing_secret = None
        m.return_value = settings
        response = client.post("/webhook/whatsapp", json=payload)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_whatsapp_status_update_ignored() -> None:
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "metadata": {"phone_number_id": "PN001"},
                            "statuses": [{"id": "wamid.001", "status": "delivered"}],
                        }
                    }
                ]
            }
        ]
    }
    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.webhook.get_settings") as m:
        settings = mock.MagicMock()
        settings.whatsapp_access_token = None
        settings.whatsapp_phone_number_id = None
        settings.whatsapp_verify_token = None
        settings.discord_public_key = None
        settings.discord_bot_token = None
        settings.slack_bot_token = None
        settings.slack_signing_secret = None
        m.return_value = settings
        response = client.post("/webhook/whatsapp", json=payload)
    assert response.status_code == 200
    assert response.json() == {"status": "ignored"}
