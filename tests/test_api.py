from fastapi.testclient import TestClient

from app.main import app
from app.services import network

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_dns_endpoint(monkeypatch):
    monkeypatch.setattr(network, "lookup_dns", lambda *args: {"A": ["203.0.113.10"], "AAAA": []})
    response = client.get("/api/v1/network/dns/example.com")
    assert response.status_code == 200
    assert response.json()["records"]["A"] == ["203.0.113.10"]


def test_dns_rejects_invalid_target():
    response = client.get("/api/v1/network/dns/127.0.0.1")
    assert response.status_code == 400


def test_tls_endpoint(monkeypatch):
    monkeypatch.setattr(network, "inspect_tls", lambda *args: {
        "hostname": "example.com", "subject": "example.com", "issuer": "Test CA",
        "not_before": None, "not_after": None, "serial_number": "123",
    })
    response = client.get("/api/v1/network/tls/example.com")
    assert response.status_code == 200
    assert response.json()["issuer"] == "Test CA"
