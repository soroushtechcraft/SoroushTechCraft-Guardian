import pytest

from app.services.network import InvalidTargetError, validate_hostname


@pytest.mark.parametrize("target", ["", "localhost", "127.0.0.1", "10.0.0.1", "::1", "bad host", "-bad.example"])
def test_rejects_invalid_or_non_public_targets(target):
    with pytest.raises(InvalidTargetError):
        validate_hostname(target)


@pytest.mark.parametrize("target", ["example.com", "sub.example.org", "EXAMPLE.COM."])
def test_normalizes_valid_hostname(target):
    assert validate_hostname(target) == target.strip().rstrip(".").lower()
