<div align="center">

# SoroushTechCraft Guardian

**AI-assisted Telegram security, network intelligence, and infrastructure monitoring.**

[🇬🇧 English](README.md) · [🇮🇷 فارسی](README.fa.md) · [🇷🇺 Русский](README.ru.md)

</div>

Guardian provides read-only network checks through a Python service built with FastAPI. You can use its API directly or enable the Telegram bot for the same checks and monitoring alerts.

## Current features

- FastAPI health and readiness endpoints
- Read-only DNS A/AAAA lookup and TLS certificate inspection
- Hostname validation and bounded network timeouts
- Optional API-key authentication using the `X-API-Key` header
- Per-client API rate limiting with configurable request budget
- SQLite persistence for per-user monitoring subscriptions and audit events
- Telegram bot with a deny-by-default numeric user-ID allow-list
- Telegram commands: `/dns`, `/tls`, `/watch`, `/unwatch`, and `/watches`
- Scheduled monitoring with DNS/TLS change and failure alerts
- Docker volume for persistent SQLite data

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

## API security

Set a long, random `API_KEY` in `.env` to require the `X-API-Key` header on all API routes except `/health` and `/ready`. Set `RATE_LIMIT_PER_MINUTE` to tune the per-client request limit (default 60). The current limiter is process-local; use a shared Redis-backed limiter before running multiple API workers or replicas. Keep API keys private and never commit `.env`.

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

The bot checks due subscriptions in the background and sends a Telegram message when a previously observed DNS/TLS snapshot changes or a check starts failing. The first successful check establishes a baseline and does not send a change alert. SQLite data is stored at `DATABASE_PATH` (default `data/guardian.sqlite3`).

## API endpoints

- `GET /health` — liveness check
- `GET /ready` — readiness check
- `GET /api/v1/network/dns/{hostname}` — resolve DNS A/AAAA records
- `GET /api/v1/network/tls/{hostname}` — inspect the presented TLS certificate

## Development

```bash
python -m pytest -q
```

## Roadmap

1. Redis-backed distributed rate limiting and multi-worker scheduling.
2. Operator dashboard, alert policies, and monitoring health metrics.
3. Optional AI-assisted summaries with strict tool boundaries.
4. Production deployment profiles and backup/restore procedures.

## Security

Never commit real tokens, passwords, or private keys. Report vulnerabilities privately to the repository owner.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
