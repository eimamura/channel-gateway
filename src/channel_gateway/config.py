from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    discord_bot_token: str | None = None
    discord_public_key: str | None = None

    slack_bot_token: str | None = None
    slack_signing_secret: str | None = None

    whatsapp_access_token: str | None = None
    whatsapp_verify_token: str | None = None
    whatsapp_phone_number_id: str | None = None

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
