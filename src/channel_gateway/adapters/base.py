from abc import ABC, abstractmethod

from channel_gateway.models import CommonMessage


class BaseAdapter(ABC):
    provider_name: str

    @abstractmethod
    def normalize(self, payload: dict) -> CommonMessage | None:
        """Normalize a raw webhook payload into a CommonMessage.

        Returns None for bot/self messages and ignored event types.
        """

    @abstractmethod
    async def send_message(self, channel_id: str, text: str) -> dict:
        """Send a message to the given channel."""

    @abstractmethod
    async def reply_message(
        self, channel_id: str, text: str, message_id: str | None = None
    ) -> dict:
        """Reply to a message in the given channel."""
