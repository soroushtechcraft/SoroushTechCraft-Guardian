import os

import pytest

from app.config import get_settings
from app.services import storage


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "guardian-test.sqlite3"))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_monitor_lifecycle_and_owner_isolation(isolated_db):
    first = storage.add_monitor(10, "example.com")
    duplicate = storage.add_monitor(10, "example.com")
    other_owner = storage.add_monitor(20, "example.com")
    assert first["created"] is True
    assert duplicate["created"] is False
    assert other_owner["created"] is True
    assert len(storage.list_monitors(10)) == 1
    assert storage.remove_monitor(10, "example.com") is True
    assert storage.list_monitors(10) == []
    assert len(storage.list_monitors(20)) == 1


def test_audit_events_are_recorded(isolated_db):
    storage.record_audit("10", "watch.add", "example.com", "success")
    events = storage.list_audit_events()
    assert events[0]["action"] == "watch.add"
    assert events[0]["target"] == "example.com"
