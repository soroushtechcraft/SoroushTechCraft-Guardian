"""Telegram interface for Guardian's read-only network diagnostics.

Run with: python -m app.bot
Only Telegram user IDs explicitly listed in TELEGRAM_ALLOWED_USER_IDS are accepted.
"""
import asyncio
import logging
from collections.abc import Sequence

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from app.config import get_settings
from app.services.network import InvalidTargetError, inspect_tls, lookup_dns

logger = logging.getLogger("guardian.telegram")


def parse_allowed_user_ids(raw: str) -> frozenset[int]:
    """Parse a comma-separated allow-list; an empty value denies everyone."""
    values = [item.strip() for item in raw.split(",") if item.strip()]
    try:
        return frozenset(int(item) for item in values)
    except ValueError as exc:
        raise ValueError("TELEGRAM_ALLOWED_USER_IDS must contain comma-separated integers.") from exc


def is_authorized(user_id: int | None, allowed_user_ids: Sequence[int] | set[int] | frozenset[int]) -> bool:
    return user_id is not None and user_id in allowed_user_ids


def _authorized(update: Update, allowed_ids: frozenset[int]) -> bool:
    user = update.effective_user
    return is_authorized(user.id if user else None, allowed_ids)


async def _deny(update: Update) -> None:
    if update.effective_message:
        await update.effective_message.reply_text("⛔ دسترسی شما به Guardian مجاز نیست.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = get_settings()
    allowed_ids = parse_allowed_user_ids(settings.telegram_allowed_user_ids)
    if not _authorized(update, allowed_ids):
        await _deny(update)
        return
    if update.effective_message:
        await update.effective_message.reply_text(
            "🛡️ به SoroushTechCraft Guardian خوش آمدید.\n"
            "/help راهنمای دستورات\n"
            "/dns example.com بررسی رکوردهای DNS\n"
            "/tls example.com بررسی گواهی TLS"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = get_settings()
    if not _authorized(update, parse_allowed_user_ids(settings.telegram_allowed_user_ids)):
        await _deny(update)
        return
    if update.effective_message:
        await update.effective_message.reply_text(
            "دستورات Guardian (فقط برای کاربران مجاز):\n"
            "/dns example.com — دریافت رکوردهای A و AAAA\n"
            "/tls example.com — مشاهده اطلاعات گواهی TLS\n\n"
            "فقط دامنه‌هایی را بررسی کنید که مالک آن هستید یا مجوز بررسی‌شان را دارید."
        )


async def dns_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = get_settings()
    if not _authorized(update, parse_allowed_user_ids(settings.telegram_allowed_user_ids)):
        await _deny(update)
        return
    message = update.effective_message
    if message is None:
        return
    if len(context.args) != 1:
        await message.reply_text("نحوه استفاده: /dns example.com")
        return
    hostname = context.args[0]
    await message.reply_text(f"در حال بررسی DNS دامنه {hostname} ...")
    try:
        records = await asyncio.to_thread(
            lookup_dns, hostname, settings.network_timeout_seconds, settings.max_dns_records
        )
        lines = [f"نتیجه DNS برای {hostname}:"]
        for record_type, values in records.items():
            lines.append(f"{record_type}: {', '.join(values) if values else 'موردی یافت نشد'}")
        await message.reply_text("\n".join(lines))
    except InvalidTargetError as exc:
        await message.reply_text(f"دامنه نامعتبر است: {exc}")
    except Exception:
        logger.exception("Telegram DNS command failed")
        await message.reply_text("بررسی DNS ناموفق بود؛ بعداً دوباره تلاش کنید.")


async def tls_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    settings = get_settings()
    if not _authorized(update, parse_allowed_user_ids(settings.telegram_allowed_user_ids)):
        await _deny(update)
        return
    message = update.effective_message
    if message is None:
        return
    if len(context.args) != 1:
        await message.reply_text("نحوه استفاده: /tls example.com")
        return
    hostname = context.args[0]
    await message.reply_text(f"در حال بررسی گواهی TLS دامنه {hostname} ...")
    try:
        result = await asyncio.to_thread(inspect_tls, hostname, settings.network_timeout_seconds)
        lines = [
            f"گواهی TLS برای {result['hostname']}",
            f"Subject: {result['subject'] or 'نامشخص'}",
            f"Issuer: {result['issuer'] or 'نامشخص'}",
            f"Valid from: {result['not_before'] or 'نامشخص'}",
            f"Valid until: {result['not_after'] or 'نامشخص'}",
            f"Serial: {result['serial_number'] or 'نامشخص'}",
        ]
        await message.reply_text("\n".join(lines))
    except InvalidTargetError as exc:
        await message.reply_text(f"دامنه نامعتبر است: {exc}")
    except (OSError, TimeoutError):
        await message.reply_text("اتصال TLS برقرار نشد یا مهلت اتصال به پایان رسید.")
    except Exception:
        logger.exception("Telegram TLS command failed")
        await message.reply_text("بررسی TLS ناموفق بود؛ بعداً دوباره تلاش کنید.")


def build_application() -> Application:
    settings = get_settings()
    if settings.telegram_bot_token is None or not settings.telegram_bot_token.get_secret_value():
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to start the Telegram bot.")
    # Validate configuration before opening a polling connection.
    parse_allowed_user_ids(settings.telegram_allowed_user_ids)
    application = Application.builder().token(settings.telegram_bot_token.get_secret_value()).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("dns", dns_command))
    application.add_handler(CommandHandler("tls", tls_command))
    return application


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    build_application().run_polling()


if __name__ == "__main__":
    main()
