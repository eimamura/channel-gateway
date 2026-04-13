# channel-gateway

Multi-channel messaging gateway MVP that connects Discord, Slack, and WhatsApp through a unified adapter layer.

## Architecture

```
[Discord / Slack / WhatsApp]
          ↓
    Webhook Receiver
          ↓
       Adapter.normalize()
          ↓
     CommonMessage
          ↓
    Application Logic  (echo: {text})
          ↓
    Adapter.reply_message()
          ↓
[Discord API / Slack API / WhatsApp API]
```

Each provider's specifics are isolated in its adapter. The application logic never touches provider details.

## Setup

```bash
uv sync
```

Copy `.env.example` to `.env` and fill in the values for the providers you want to use.

```bash
cp .env.example .env
```

## Running

```bash
uv run uvicorn channel_gateway.main:app --reload
```

## Environment Variables

| Variable | Provider | Required for |
|---|---|---|
| `DISCORD_BOT_TOKEN` | Discord | Sending messages |
| `DISCORD_PUBLIC_KEY` | Discord | Webhook signature verification |
| `SLACK_BOT_TOKEN` | Slack | Sending messages |
| `SLACK_SIGNING_SECRET` | Slack | Webhook signature verification |
| `WHATSAPP_ACCESS_TOKEN` | WhatsApp | Sending messages |
| `WHATSAPP_VERIFY_TOKEN` | WhatsApp | Hub verification |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp | Sending messages |

The app starts with any subset of providers configured — unconfigured providers are available but will fail at send time without credentials.

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/webhook/discord` | Discord event receiver |
| `POST` | `/webhook/slack` | Slack event receiver |
| `POST` | `/webhook/whatsapp` | WhatsApp event receiver |
| `GET` | `/webhook/whatsapp` | WhatsApp hub verification |
| `POST` | `/send` | Manual send for testing |

### Manual send

```bash
curl -X POST http://localhost:8000/send \
  -H "Content-Type: application/json" \
  -d '{"provider": "discord", "channel_id": "YOUR_CHANNEL_ID", "text": "hello"}'
```

## Provider Setup

### Discord

1. Create a bot at [discord.com/developers](https://discord.com/developers/applications)
2. Enable the **Message Content** intent
3. Set `DISCORD_BOT_TOKEN` and `DISCORD_PUBLIC_KEY`
4. Point the Interactions Endpoint URL to `https://your-host/webhook/discord`

### Slack

1. Create a Slack app at [api.slack.com/apps](https://api.slack.com/apps)
2. Enable **Event Subscriptions** and subscribe to `message.channels`
3. Set the Request URL to `https://your-host/webhook/slack` (Slack will send a challenge — the app handles it automatically)
4. Set `SLACK_BOT_TOKEN` (xoxb-…) and `SLACK_SIGNING_SECRET`

### WhatsApp

1. Set up a WhatsApp Business app in [Meta for Developers](https://developers.facebook.com)
2. Configure the webhook URL to `https://your-host/webhook/whatsapp`
3. Set `WHATSAPP_VERIFY_TOKEN` to any string, enter the same in Meta's webhook config
4. Set `WHATSAPP_ACCESS_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID`

> WhatsApp test mode only — requires a test number and pre-approved recipient list.

## Testing

```bash
uv run pytest
uv run pytest --cov=channel_gateway --cov-report=term-missing
```

## Deployment

Render / Railway — set env vars in the dashboard, then deploy. The `Procfile` is included:

```
web: uvicorn channel_gateway.main:app --host 0.0.0.0 --port $PORT
```
