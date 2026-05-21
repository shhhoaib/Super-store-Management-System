import hashlib

_SALT = b"SuperStore2024!@#$SecureSalt"


def hash_password(password: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), _SALT, 600000
    ).hex()


def _old_hash(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def check_password(password: str, stored_hash: str):
    """Returns 'new' for PBKDF2 match, 'old' for SHA-256 match, None otherwise."""
    if hash_password(password) == stored_hash:
        return "new"
    if _old_hash(password) == stored_hash:
        return "old"
    return None
