from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class CommonMessage(BaseModel):
    provider: Literal["discord", "slack", "whatsapp"]
    user_id: str
    channel_id: str
    conversation_id: str | None = None
    message_id: str
    text: str
    timestamp: datetime
    raw: dict
