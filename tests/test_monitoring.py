from datetime import datetime, timedelta, timezone

from app.services import monitoring


def test_monitoring_skips_checks_until_interval(monkeypatch):
    checked = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(sep=" ")
    monkeypatch.setattr(monitoring, "list_monitors", lambda: [{
        "id": 1, "owner_id": 7, "hostname": "example.com",
        "interval_seconds": 3600, "last_checked_at": checked,
        "last_fingerprint": "old", "last_status": "ok",
    }])
    monkeypatch.setattr(
        monitoring, "inspect_domain",
        lambda hostname: (_ for _ in ()).throw(AssertionError("must not check early")),
    )
    assert monitoring.check_all_monitors() == []


def test_monitoring_reports_changed_snapshot(monkeypatch):
    old = (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=2)).isoformat(sep=" ")
    monkeypatch.setattr(monitoring, "list_monitors", lambda: [{
        "id": 2, "owner_id": 8, "hostname": "example.org",
        "interval_seconds": 300, "last_checked_at": old,
        "last_fingerprint": "old", "last_status": "ok",
    }])
    monkeypatch.setattr(monitoring, "inspect_domain", lambda hostname: {
        "fingerprint": "new", "snapshot": {"hostname": hostname},
    })
    updates = []
    monkeypatch.setattr(
        monitoring, "update_monitor_result",
        lambda monitor_id, fingerprint, status: updates.append((monitor_id, fingerprint, status)),
    )
    changes = monitoring.check_all_monitors()
    assert changes[0]["kind"] == "changed"
    assert changes[0]["owner_id"] == 8
    assert updates == [(2, "new", "ok")]
