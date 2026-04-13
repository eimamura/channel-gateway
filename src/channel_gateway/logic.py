from channel_gateway.adapters.base import BaseAdapter
from channel_gateway.models import CommonMessage


async def handle_message(message: CommonMessage, adapter: BaseAdapter) -> None:
    await adapter.reply_message(
        message.channel_id, f"echo: {message.text}", message.message_id
    )
