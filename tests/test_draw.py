"""Tests for the draw and token logic (fictional names only)."""

import base64
import os
import sys
from collections import Counter

import pytest
from cryptography.fernet import Fernet

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import clean_names, derangement, make_token, read_token, validate_names  # noqa: E402

NAMES = ["Alice", "Bob", "Charlie", "Diana", "Eve"]
KEY = Fernet.generate_key()


@pytest.mark.parametrize("names", [NAMES[:2], NAMES[:3], NAMES])
def test_derangement_is_valid(names):
    for _ in range(200):  # repeat: the draw is random
        pairs = derangement(names)
        assert all(giver != receiver for giver, receiver in pairs.items())
        assert sorted(pairs) == sorted(names)  # everyone gives exactly once
        assert Counter(pairs.values()) == Counter(names)  # everyone receives exactly once


def test_token_round_trip():
    token = make_token("Alice", "Bob", key=KEY)
    assert read_token(token, key=KEY) == ("Alice", "Bob")
    assert b"Bob" not in base64.urlsafe_b64decode(token + "==")  # encrypted
    assert len(token) < 60  # short link
    assert token != make_token("Alice", "Bob", key=KEY)  # random nonce
    # Names with accents and spaces survive the round trip.
    assert read_token(make_token("Zoé Martin", "Chloé", key=KEY), key=KEY) == ("Zoé Martin", "Chloé")


def test_invalid_tokens():
    token = make_token("Alice", "Bob", key=KEY)
    assert read_token(token, key=Fernet.generate_key()) is None  # wrong key
    assert read_token(token[:-5] + "xxxxx", key=KEY) is None  # corrupted
    assert read_token("garbage", key=KEY) is None
    assert read_token("", key=KEY) is None


def test_clean_and_validate_names():
    assert clean_names("  Alice \n\n Bob  Smith\n   \nCharlie ") == ["Alice", "Bob Smith", "Charlie"]
    assert validate_names(["Alice", "Bob"]) is not None  # too few
    assert validate_names(["Alice", "Bob", "alice"]) is not None  # duplicate
    assert validate_names(["Alice", "Bob", "Charlie"]) is None
