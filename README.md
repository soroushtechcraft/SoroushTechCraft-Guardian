# SoroushTechCraft Guardian

**AI-assisted Telegram security, network intelligence, and infrastructure monitoring.**

Guardian is a modular Python service designed to expose safe, read-only network diagnostics through an API and (optionally) a Telegram bot.

## Current foundation

- FastAPI application with health and readiness endpoints
- Environment-based configuration with safe defaults
- Read-only DNS lookup and TLS certificate inspection
- Hostname validation, bounded timeouts, and structured error handling
- Pytest suite and GitHub Actions CI
- Docker-ready deployment

> Early-stage foundation, not a production security scanner. Use network checks only for domains you own or are authorized to assess.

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

## API

- `GET /health` — liveness check
- `GET /ready` — readiness check
- `GET /api/v1/network/dns/{hostname}` — resolve A/AAAA records
- `GET /api/v1/network/tls/{hostname}` — inspect the presented TLS certificate

Endpoints accept hostnames, not arbitrary URLs, reject local/private IP literals, and use bounded network timeouts.

## Development

```bash
pytest -q
```

## Roadmap

1. Harden API authentication, rate limiting, and audit logging.
2. Add Telegram adapter with an explicit user allow-list.
3. Add persistent storage and scheduled monitoring.
4. Add alerting and optional AI-assisted summaries with strict tool boundaries.

## Security

Never commit real tokens, passwords, or private keys. Report vulnerabilities privately to the repository owner.
