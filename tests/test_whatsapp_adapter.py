import httpx
import pytest
import respx

from channel_gateway.adapters.whatsapp import WhatsAppAdapter


SAMPLE_PAYLOAD = {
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
                                "text": {"body": "hello whatsapp"},
                                "timestamp": "1744452000",
                            }
                        ],
                    }
                }
            ]
        }
    ]
}

STATUS_PAYLOAD = {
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


def test_normalize_text_message() -> None:
    adapter = WhatsAppAdapter(phone_number_id="PN001")
    msg = adapter.normalize(SAMPLE_PAYLOAD)
    assert msg is not None
    assert msg.provider == "whatsapp"
    assert msg.user_id == "+1234567890"
    assert msg.message_id == "wamid.001"
    assert msg.text == "hello whatsapp"
    assert msg.channel_id == "PN001"


def test_normalize_ignores_status_update() -> None:
    adapter = WhatsAppAdapter()
    assert adapter.normalize(STATUS_PAYLOAD) is None


def test_normalize_ignores_non_text_message() -> None:
    adapter = WhatsAppAdapter()
    payload = {
        "entry": [{"changes": [{"value": {"messages": [{"type": "image", "from": "x", "id": "y", "timestamp": "0"}]}}]}]
    }
    assert adapter.normalize(payload) is None


def test_normalize_empty_payload() -> None:
    adapter = WhatsAppAdapter()
    assert adapter.normalize({}) is None


@respx.mock
async def test_send_message() -> None:
    respx.post("https://graph.facebook.com/v21.0/PN001/messages").mock(
        return_value=httpx.Response(200, json={"messages": [{"id": "wamid.002"}]})
    )
    adapter = WhatsAppAdapter(access_token="fake-token", phone_number_id="PN001")
    result = await adapter.send_message("+1234567890", "hello")
    assert result["messages"][0]["id"] == "wamid.002"


@respx.mock
async def test_reply_message_with_context() -> None:
    route = respx.post("https://graph.facebook.com/v21.0/PN001/messages").mock(
        return_value=httpx.Response(200, json={"messages": [{"id": "wamid.003"}]})
    )
    adapter = WhatsAppAdapter(access_token="fake-token", phone_number_id="PN001")
    await adapter.reply_message("+1234567890", "echo: hello", "wamid.001")
    import json
    body = json.loads(route.calls[0].request.content)
    assert body["context"]["message_id"] == "wamid.001"
