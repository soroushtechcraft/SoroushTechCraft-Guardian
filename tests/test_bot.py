import pytest

from app.bot import is_authorized, parse_allowed_user_ids


def test_parse_allowed_user_ids():
    assert parse_allowed_user_ids("123, 456,789") == frozenset({123, 456, 789})


def test_empty_allow_list_denies_everyone():
    allowed = parse_allowed_user_ids("")
    assert allowed == frozenset()
    assert not is_authorized(123, allowed)


def test_authorization_requires_exact_user_id():
    allowed = parse_allowed_user_ids("123,456")
    assert is_authorized(123, allowed)
    assert not is_authorized(789, allowed)
    assert not is_authorized(None, allowed)


def test_invalid_allow_list_fails_closed():
    with pytest.raises(ValueError):
        parse_allowed_user_ids("123,not-a-number")
