from datetime import datetime, timezone

import pytest

from channel_gateway.models import CommonMessage


def test_common_message_valid() -> None:
    msg = CommonMessage(
        provider="discord",
        user_id="u1",
        channel_id="c1",
        message_id="m1",
        text="hello",
        timestamp=datetime(2026, 4, 12, 10, 0, 0, tzinfo=timezone.utc),
        raw={"key": "value"},
    )
    assert msg.provider == "discord"
    assert msg.conversation_id is None


def test_common_message_with_conversation_id() -> None:
    msg = CommonMessage(
        provider="slack",
        user_id="U123",
        channel_id="C123",
        conversation_id="thread_001",
        message_id="m1",
        text="hi",
        timestamp=datetime(2026, 4, 12, 10, 0, 0, tzinfo=timezone.utc),
        raw={},
    )
    assert msg.conversation_id == "thread_001"


def test_common_message_invalid_provider() -> None:
    with pytest.raises(Exception):
        CommonMessage(
            provider="telegram",  # type: ignore[arg-type]
            user_id="u1",
            channel_id="c1",
            message_id="m1",
            text="hi",
            timestamp=datetime.now(timezone.utc),
            raw={},
        )


def test_common_message_timestamp_coercion() -> None:
    msg = CommonMessage(
        provider="whatsapp",
        user_id="u1",
        channel_id="c1",
        message_id="m1",
        text="hi",
        timestamp="2026-04-12T10:00:00Z",  # type: ignore[arg-type]
        raw={},
    )
    assert isinstance(msg.timestamp, datetime)


def test_health(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
