from pydantic import SecretStr
from fastapi.testclient import TestClient

import app.main as main

client = TestClient(main.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_dns_endpoint(monkeypatch):
    monkeypatch.setattr(main, "lookup_dns", lambda *args: {"A": ["203.0.113.10"], "AAAA": []})
    main._rate_windows.clear()
    response = client.get("/api/v1/network/dns/example.com")
    assert response.status_code == 200
    assert response.json()["records"]["A"] == ["203.0.113.10"]


def test_dns_rejects_invalid_target():
    main._rate_windows.clear()
    response = client.get("/api/v1/network/dns/127.0.0.1")
    assert response.status_code == 400


def test_tls_endpoint(monkeypatch):
    monkeypatch.setattr(main, "inspect_tls", lambda *args: {
        "hostname": "example.com", "subject": "example.com", "issuer": "Test CA",
        "not_before": None, "not_after": None, "serial_number": "123",
    })
    main._rate_windows.clear()
    response = client.get("/api/v1/network/tls/example.com")
    assert response.status_code == 200
    assert response.json()["issuer"] == "Test CA"


def test_api_key_is_enforced_when_configured(monkeypatch):
    monkeypatch.setattr(main.settings, "api_key", SecretStr("test-secret"))
    monkeypatch.setattr(main, "lookup_dns", lambda *args: {"A": [], "AAAA": []})
    main._rate_windows.clear()
    denied = client.get("/api/v1/network/dns/example.com")
    allowed = client.get(
        "/api/v1/network/dns/example.com", headers={"X-API-Key": "test-secret"}
    )
    assert denied.status_code == 401
    assert allowed.status_code == 200


def test_rate_limit_returns_429(monkeypatch):
    monkeypatch.setattr(main.settings, "api_key", None)
    monkeypatch.setattr(main.settings, "rate_limit_per_minute", 1)
    monkeypatch.setattr(main, "lookup_dns", lambda *args: {"A": [], "AAAA": []})
    main._rate_windows.clear()
    first = client.get("/api/v1/network/dns/example.com")
    second = client.get("/api/v1/network/dns/example.com")
    assert first.status_code == 200
    assert second.status_code == 429
    assert second.headers["retry-after"] == "60"
