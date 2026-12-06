"""Telegram interface for Guardian's read-only network diagnostics."""
import asyncio
import logging
from collections.abc import Sequence

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from app.config import get_settings
from app.services.monitoring import check_all_monitors
from app.services.network import InvalidTargetError, inspect_tls, lookup_dns, validate_hostname
from app.services.storage import add_monitor, initialize_storage, list_monitors, record_audit, remove_monitor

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


def _allowed(update: Update) -> bool:
    settings = get_settings()
    return _authorized(update, parse_allowed_user_ids(settings.telegram_allowed_user_ids))


async def _deny(update: Update) -> None:
    if update.effective_message:
        await update.effective_message.reply_text("⛔ دسترسی شما به Guardian مجاز نیست.")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    if update.effective_message:
        await update.effective_message.reply_text(
            "🛡️ به SoroushTechCraft Guardian خوش آمدید.\n"
            "/help راهنمای دستورات\n"
            "/dns example.com بررسی DNS\n"
            "/tls example.com بررسی TLS\n"
            "/watch example.com [minutes] افزودن پایش\n"
            "/unwatch example.com حذف پایش\n"
            "/watches فهرست دامنه‌های تحت پایش"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    if update.effective_message:
        await update.effective_message.reply_text(
            "دستورات Guardian:\n"
            "/dns example.com — دریافت رکوردهای A و AAAA\n"
            "/tls example.com — مشاهده گواهی TLS\n"
            "/watch example.com [minutes] — پایش تغییرات (حداقل ۵ دقیقه)\n"
            "/unwatch example.com — توقف پایش\n"
            "/watches — فهرست دامنه‌های شما\n\n"
            "فقط دامنه‌هایی را پایش کنید که مالک آن هستید یا مجوز بررسی‌شان را دارید."
        )


async def dns_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    message = update.effective_message
    if message is None:
        return
    if len(context.args) != 1:
        await message.reply_text("نحوه استفاده: /dns example.com")
        return
    hostname = context.args[0]
    try:
        records = await asyncio.to_thread(
            lookup_dns, hostname, get_settings().network_timeout_seconds, get_settings().max_dns_records
        )
        record_a = ", ".join(records["A"]) or "موردی یافت نشد"
        record_aaaa = ", ".join(records["AAAA"]) or "موردی یافت نشد"
        await message.reply_text(f"DNS برای {hostname}\nA: {record_a}\nAAAA: {record_aaaa}")
        record_audit(str(update.effective_user.id), "dns.lookup", hostname, "success")
    except InvalidTargetError as exc:
        record_audit(str(update.effective_user.id), "dns.lookup", hostname, "rejected")
        await message.reply_text(f"دامنه نامعتبر است: {exc}")
    except Exception:
        logger.exception("Telegram DNS command failed")
        record_audit(str(update.effective_user.id), "dns.lookup", hostname, "error")
        await message.reply_text("بررسی DNS ناموفق بود؛ بعداً دوباره تلاش کنید.")


async def tls_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    message = update.effective_message
    if message is None:
        return
    if len(context.args) != 1:
        await message.reply_text("نحوه استفاده: /tls example.com")
        return
    hostname = context.args[0]
    try:
        result = await asyncio.to_thread(
            inspect_tls, hostname, get_settings().network_timeout_seconds
        )
        await message.reply_text(
            f"گواهی TLS برای {result['hostname']}\n"
            f"Issuer: {result['issuer'] or 'نامشخص'}\n"
            f"Valid from: {result['not_before'] or 'نامشخص'}\n"
            f"Valid until: {result['not_after'] or 'نامشخص'}"
        )
        record_audit(str(update.effective_user.id), "tls.inspect", hostname, "success")
    except InvalidTargetError as exc:
        record_audit(str(update.effective_user.id), "tls.inspect", hostname, "rejected")
        await message.reply_text(f"دامنه نامعتبر است: {exc}")
    except (OSError, TimeoutError):
        record_audit(str(update.effective_user.id), "tls.inspect", hostname, "error")
        await message.reply_text("اتصال TLS برقرار نشد یا مهلت اتصال به پایان رسید.")
    except Exception:
        logger.exception("Telegram TLS command failed")
        record_audit(str(update.effective_user.id), "tls.inspect", hostname, "error")
        await message.reply_text("بررسی TLS ناموفق بود؛ بعداً دوباره تلاش کنید.")


async def watch_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    message = update.effective_message
    user = update.effective_user
    if message is None or user is None:
        return
    if len(context.args) not in (1, 2):
        await message.reply_text("نحوه استفاده: /watch example.com [minutes]")
        return
    try:
        hostname = validate_hostname(context.args[0])
        minutes = int(context.args[1]) if len(context.args) == 2 else 60
        if not 5 <= minutes <= 10080:
            raise ValueError("interval")
        result = await asyncio.to_thread(add_monitor, user.id, hostname, minutes * 60)
        record_audit(str(user.id), "watch.add", hostname, "success")
        status = "به فهرست اضافه شد" if result["created"] else "از قبل در فهرست شما بود"
        await message.reply_text(
            f"✅ {hostname} {status}.\nفاصله بررسی: {minutes} دقیقه."
        )
    except (InvalidTargetError, ValueError) as exc:
        await message.reply_text(
            f"ورودی نامعتبر است: {exc}\nفاصله مجاز: ۵ تا ۱۰۰۸۰ دقیقه."
        )
    except Exception:
        logger.exception("Could not add monitor")
        await message.reply_text("ثبت دامنه برای پایش ناموفق بود.")


async def unwatch_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    message = update.effective_message
    user = update.effective_user
    if message is None or user is None:
        return
    if len(context.args) != 1:
        await message.reply_text("نحوه استفاده: /unwatch example.com")
        return
    try:
        hostname = validate_hostname(context.args[0])
        removed = await asyncio.to_thread(remove_monitor, user.id, hostname)
        record_audit(str(user.id), "watch.remove", hostname, "success" if removed else "not_found")
        await message.reply_text(
            f"🗑️ پایش {hostname} حذف شد." if removed else "این دامنه در فهرست شما نیست."
        )
    except InvalidTargetError as exc:
        await message.reply_text(f"دامنه نامعتبر است: {exc}")


async def watches_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _allowed(update):
        await _deny(update)
        return
    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return
    monitors = await asyncio.to_thread(list_monitors, user.id)
    if not monitors:
        await message.reply_text("هنوز دامنه‌ای برای پایش ثبت نکرده‌اید.")
        return
    lines = ["📡 دامنه‌های تحت پایش شما:"]
    lines.extend(
        f"• {item['hostname']} — هر {item['interval_seconds'] // 60} دقیقه"
        for item in monitors
    )
    await message.reply_text("\n".join(lines))


async def scheduled_monitor_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    changes = await asyncio.to_thread(check_all_monitors)
    for change in changes:
        if change["kind"] == "changed":
            message = f"⚠️ تغییر در وضعیت دامنه {change['hostname']} شناسایی شد."
        else:
            message = f"🚨 بررسی دامنه {change['hostname']} با خطا مواجه شده است."
        try:
            await context.bot.send_message(chat_id=change["owner_id"], text=message)
            record_audit(str(change["owner_id"]), "monitor.alert", change["hostname"], "sent")
        except Exception:
            logger.exception("Could not deliver monitor alert")
            record_audit(str(change["owner_id"]), "monitor.alert", change["hostname"], "failed")


def build_application() -> Application:
    settings = get_settings()
    if settings.telegram_bot_token is None or not settings.telegram_bot_token.get_secret_value():
        raise RuntimeError("TELEGRAM_BOT_TOKEN is required to start the Telegram bot.")
    parse_allowed_user_ids(settings.telegram_allowed_user_ids)
    initialize_storage()
    application = Application.builder().token(settings.telegram_bot_token.get_secret_value()).build()
    for command, handler in (
        ("start", start), ("help", help_command), ("dns", dns_command), ("tls", tls_command),
        ("watch", watch_command), ("unwatch", unwatch_command), ("watches", watches_command),
    ):
        application.add_handler(CommandHandler(command, handler))
    if application.job_queue is None:
        raise RuntimeError("Telegram JobQueue is unavailable; install python-telegram-bot[job-queue].")
    application.job_queue.run_repeating(scheduled_monitor_job, interval=60, first=30)
    return application


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    build_application().run_polling()


if __name__ == "__main__":
    main()
