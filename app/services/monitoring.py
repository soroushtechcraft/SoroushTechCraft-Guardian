"""Read-only DNS/TLS monitoring and change fingerprints."""
import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from app.config import get_settings
from app.services.network import inspect_tls, lookup_dns
from app.services.storage import list_monitors, update_monitor_result


def inspect_domain(hostname: str) -> dict[str, Any]:
    settings = get_settings()
    dns = lookup_dns(hostname, settings.network_timeout_seconds, settings.max_dns_records)
    tls = inspect_tls(hostname, settings.network_timeout_seconds)
    snapshot = {"hostname": hostname, "dns": dns, "tls": tls}
    encoded = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode()
    return {"snapshot": snapshot, "fingerprint": hashlib.sha256(encoded).hexdigest()}


def check_all_monitors() -> list[dict[str, Any]]:
    """Check due subscriptions and report only changes or newly observed failures."""
    changes: list[dict[str, Any]] = []
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for monitor in list_monitors():
        last_checked = monitor.get("last_checked_at")
        if last_checked:
            try:
                checked_at = datetime.fromisoformat(last_checked)
                elapsed = (now - checked_at).total_seconds()
                if elapsed < monitor["interval_seconds"]:
                    continue
            except ValueError:
                pass
        try:
            result = inspect_domain(monitor["hostname"])
            old_fingerprint = monitor.get("last_fingerprint")
            update_monitor_result(monitor["id"], result["fingerprint"], "ok")
            if old_fingerprint and old_fingerprint != result["fingerprint"]:
                changes.append({
                    "owner_id": monitor["owner_id"],
                    "hostname": monitor["hostname"],
                    "snapshot": result["snapshot"],
                    "kind": "changed",
                })
        except Exception as exc:
            update_monitor_result(monitor["id"], f"error:{type(exc).__name__}", "error")
            if monitor.get("last_status") != "error":
                changes.append({
                    "owner_id": monitor["owner_id"],
                    "hostname": monitor["hostname"],
                    "kind": "error",
                    "message": "بررسی دامنه با خطا مواجه شد.",
                })
    return changes
