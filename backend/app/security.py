from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from .config import get_settings


class TokenCipher:
    """Encrypts and decrypts sensitive OAuth tokens at rest using Fernet."""

    def __init__(self, key_material: str | None = None, key_file: Path | None = None) -> None:
        settings = get_settings()
        raw_key = (key_material or settings.token_encryption_key or "").strip()
        if not raw_key:
            target_file = key_file or (Path(settings.local_storage_dir).parent / ".fernet.key")
            target_file.parent.mkdir(parents=True, exist_ok=True)
            if target_file.exists():
                raw_key = target_file.read_text(encoding="utf-8").strip()
            else:
                raw_key = Fernet.generate_key().decode("utf-8")
                target_file.write_text(raw_key, encoding="utf-8")
        try:
            self._fernet = Fernet(raw_key.encode("utf-8"))
        except Exception:
            # Derive a valid 32-byte urlsafe key if caller provided an arbitrary passphrase
            digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
            self._fernet = Fernet(base64.urlsafe_b64encode(digest))

    def encrypt(self, plaintext: str | None) -> str:
        if not plaintext:
            return ""
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: str | None) -> str:
        if not ciphertext:
            return ""
        try:
            return self._fernet.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise ValueError("Unable to decrypt stored token: encryption key mismatch or corrupted payload") from exc


def sign_oauth_state(payload: dict[str, Any], ttl_seconds: int = 900) -> str:
    """Creates an HMAC-SHA256 signed OAuth2 state token to prevent CSRF."""
    settings = get_settings()
    body = {**payload, "exp": int(time.time()) + ttl_seconds}
    encoded = base64.urlsafe_b64encode(json.dumps(body, separators=(",", ":")).encode("utf-8")).decode("utf-8")
    sig = hmac.new(
        settings.oauth_state_secret.encode("utf-8"),
        encoded.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{encoded}.{sig}"


def verify_oauth_state(state_token: str) -> dict[str, Any]:
    """Verifies an HMAC-SHA256 signed OAuth2 state token and checks expiration."""
    settings = get_settings()
    if "." not in state_token:
        raise ValueError("Malformed OAuth state parameter")
    encoded, sig = state_token.rsplit(".", 1)
    expected = hmac.new(
        settings.oauth_state_secret.encode("utf-8"),
        encoded.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Invalid OAuth state signature")
    data = json.loads(base64.urlsafe_b64decode(encoded.encode("utf-8")).decode("utf-8"))
    if int(data.get("exp", 0)) < int(time.time()):
        raise ValueError("OAuth state expired; please restart authorization")
    return data


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt, expected_hex = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(user_id: str, email: str, device_type: str = "web", ttl_seconds: int = 86400 * 7) -> str:
    return sign_oauth_state({"sub": user_id, "email": email, "device": device_type}, ttl_seconds=ttl_seconds)


def verify_access_token(token: str) -> dict[str, Any]:
    return verify_oauth_state(token)
