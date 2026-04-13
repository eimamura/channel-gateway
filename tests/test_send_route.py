import httpx
import respx
from fastapi.testclient import TestClient

from channel_gateway.main import app

client = TestClient(app)


@respx.mock
def test_send_discord() -> None:
    respx.post("https://discord.com/api/v10/channels/chan001/messages").mock(
        return_value=httpx.Response(200, json={"id": "sent001"})
    )
    import unittest.mock as mock
    with mock.patch("channel_gateway.routes.send._get_adapter_registry") as m:
        from channel_gateway.adapters.discord import DiscordAdapter
        adapter = DiscordAdapter(bot_token="fake")
        m.return_value = {"discord": adapter, "slack": mock.MagicMock(), "whatsapp": mock.MagicMock()}
        response = client.post(
            "/send",
            json={"provider": "discord", "channel_id": "chan001", "text": "hello"},
        )
    assert response.status_code == 200
    assert response.json()["result"]["id"] == "sent001"


def test_send_unknown_provider() -> None:
    response = client.post(
        "/send",
        json={"provider": "telegram", "channel_id": "x", "text": "hi"},
    )
    assert response.status_code == 400
