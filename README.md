# SoroushTechCraft Guardian

**AI-assisted Telegram security, network intelligence, and infrastructure monitoring.**

Guardian is a modular Python service that exposes safe, read-only network diagnostics through a FastAPI API and an optional Telegram bot.

## Current features

- FastAPI health and readiness endpoints
- Read-only DNS A/AAAA lookup and TLS certificate inspection
- Hostname validation, bounded network timeouts, and structured errors
- Telegram commands: `/start`, `/help`, `/dns example.com`, and `/tls example.com`
- Telegram numeric user-ID allow-list (deny-by-default)
- Async Telegram handlers run blocking network checks in worker threads
- Pytest suite and GitHub Actions CI
- Docker-ready API deployment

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
2. Set `TELEGRAM_BOT_TOKEN` in your local `.env` file.
3. Set `TELEGRAM_ALLOWED_USER_IDS` to your numeric Telegram user ID (multiple IDs are comma-separated).
4. Start the bot in a separate process:

```bash
python -m app.bot
```

An empty allow-list denies all users. The bot does not accept arbitrary URLs or IP addresses; it accepts validated public hostnames only. Keep the token private and never commit `.env`.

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

1. Add durable user preferences, audit events, and rate limiting.
2. Add scheduled domain monitoring and alert delivery.
3. Add optional AI-assisted summaries with strict tool boundaries.
4. Add persistent storage and operational deployment profiles.

## Security

Never commit real tokens, passwords, or private keys. Report vulnerabilities privately to the repository owner.
