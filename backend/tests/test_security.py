"""
Unit tests for security.py. No HTTP, no database: just the functions.
Unit tests like these are fast and pinpoint exactly which piece is broken.
"""
from datetime import timedelta

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_the_password():
    hashed = hash_password("my-secret-pass")
    assert hashed != "my-secret-pass"
    assert "my-secret-pass" not in hashed


def test_same_password_gives_different_hashes():
    # Because of the random salt: two users with the same password still get
    # different hashes, so one cracked hash doesn't reveal the other.
    assert hash_password("same-pass-123") != hash_password("same-pass-123")


def test_verify_password():
    hashed = hash_password("my-secret-pass")
    assert verify_password("my-secret-pass", hashed) is True
    assert verify_password("wrong-pass", hashed) is False


def test_token_round_trip():
    token = create_access_token("42")
    assert decode_access_token(token) == "42"


def test_expired_token_is_rejected():
    token = create_access_token("42", expires_delta=timedelta(minutes=-1))
    assert decode_access_token(token) is None


def test_garbage_token_is_rejected():
    assert decode_access_token("not.a.token") is None
