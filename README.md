# SoroushTechCraft Guardian

**AI-assisted Telegram security, network intelligence, and infrastructure monitoring.**

Guardian is a modular Python service that exposes safe, read-only network diagnostics through FastAPI and an optional Telegram bot.

## Current features

- FastAPI health and readiness endpoints
- Read-only DNS A/AAAA lookup and TLS certificate inspection
- Hostname validation and bounded network timeouts
- Telegram commands: `/start`, `/help`, `/dns`, and `/tls`
- Numeric Telegram user-ID allow-list; empty means deny all
- Persistent SQLite monitor subscriptions and audit events
- Telegram domain monitoring with change/error alerts
- Per-domain monitoring intervals from 5 minutes to 7 days
- Pytest suite and GitHub Actions CI

> Guardian is an early-stage diagnostic assistant, not a penetration-testing tool. Run checks only against domains you own or are authorized to assess.

## Quick start

Requires Python 3.11+ (Python 3.12 recommended).

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Telegram bot setup

1. Create a bot with Telegram's official BotFather and copy its token.
2. Set `TELEGRAM_BOT_TOKEN` in your local `.env`.
3. Set `TELEGRAM_ALLOWED_USER_IDS` to your numeric Telegram user ID. Multiple IDs are comma-separated.
4. Start the bot in a separate process:

```bash
python -m app.bot
```

Commands:

- `/dns example.com` — retrieve DNS A/AAAA records
- `/tls example.com` — inspect the TLS certificate
- `/watch example.com [minutes]` — monitor a domain (5–10080 minutes)
- `/unwatch example.com` — stop monitoring
- `/watches` — list your subscriptions

The bot checks due subscriptions in the background and sends a Telegram message when a previously observed DNS/TLS snapshot changes or a check starts failing. The first successful check establishes a baseline and does not send a change alert. SQLite data is stored at `DATABASE_PATH` (default `data/guardian.sqlite3`). Keep the token private and never commit `.env`.

## API

- `GET /health` — liveness check
- `GET /ready` — readiness check
- `GET /api/v1/network/dns/{hostname}` — resolve A/AAAA records
- `GET /api/v1/network/tls/{hostname}` — inspect the presented TLS certificate

## Development

```bash
python -m pytest -q
```

## Roadmap

1. API authentication, rate limiting, and operator dashboard.
2. More granular alert policies and monitoring health metrics.
3. Optional AI-assisted summaries with strict tool boundaries.
4. Production deployment profiles and backup/restore procedures.

## Security

Never commit real tokens, passwords, or private keys. Report vulnerabilities privately to the repository owner.
