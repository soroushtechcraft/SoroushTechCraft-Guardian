# Security Policy

## Supported versions
Reports are accepted for the latest code on `main`.

## Reporting
Do not publish exploit details or credentials in public issues. Use GitHub private vulnerability reporting when available, or contact the maintainer through the profile. Include affected commit, Python/dependency versions, impact, and reproduction steps.

## Scope
DNS and TLS observations can be stale or incomplete. Validate domain ownership before monitoring or acting, protect bot/API credentials, rate-limit external lookups, and never scan systems without authorization.

Never commit secrets. No independent security audit is claimed.