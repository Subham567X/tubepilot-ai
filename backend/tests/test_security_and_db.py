from __future__ import annotations

import pytest

from app.security import TokenCipher, sign_oauth_state, verify_oauth_state


def test_fernet_token_encryption_roundtrip(isolated_env):
    cipher = TokenCipher()
    secret = "ya29.a0AfH6SMBx_real_style_token_payload"
    encrypted = cipher.encrypt(secret)
    assert encrypted != secret
    assert cipher.decrypt(encrypted) == secret


def test_oauth_state_signing_and_tamper_detection(isolated_env):
    state = sign_oauth_state({"provider": "google_combined"}, ttl_seconds=120)
    decoded = verify_oauth_state(state)
    assert decoded["provider"] == "google_combined"

    tampered = state[:-4] + "dead"
    with pytest.raises(ValueError):
        verify_oauth_state(tampered)

    expired = sign_oauth_state({"provider": "google_combined"}, ttl_seconds=-5)
    with pytest.raises(ValueError):
        verify_oauth_state(expired)
