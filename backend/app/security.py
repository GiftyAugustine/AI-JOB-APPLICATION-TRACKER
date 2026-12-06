"""
Password hashing and JWT tokens. Small, pure functions, so they are easy to test.

PASSWORD HASHING
A hash is a one-way function: easy to compute hash("secret"), practically
impossible to get "secret" back from the hash. At login we hash what the user
typed and compare. If the database ever leaks, attackers get hashes, not passwords.
We use Argon2 (via the pwdlib library), a modern algorithm that is slow on
purpose and adds a random "salt", so identical passwords get different hashes.

JWT (JSON Web Token)
After login we give the client a token like  xxxxx.yyyyy.zzzzz
  xxxxx = header (algorithm), yyyyy = payload (user id, expiry), zzzzz = signature.
The signature is made with our secret key. If anyone changes the payload (e.g.
to another user id), the signature no longer matches and we reject the token.
The payload is only encoded, NOT encrypted: never put secrets in it.
Because the token carries everything we need, the server does not have to store
sessions: this is called "stateless" authentication.
"""
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import get_settings

ALGORITHM = "HS256"  # HMAC with SHA-256: one shared secret both signs and verifies

# recommended() = Argon2 with sensible default settings
password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a signed token for `subject` (the user's id, as a string).

    expires_delta is optional so tests can create an already-expired token.
    """
    settings = get_settings()
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    payload = {
        "sub": subject,  # "subject" = who this token is about (standard JWT field)
        "exp": datetime.now(timezone.utc) + expires_delta,  # standard expiry field
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Return the user id inside a valid token, or None if the token is bad.

    jwt.decode checks the signature AND the expiry for us. Any problem
    (tampered, expired, garbage) raises InvalidTokenError.
    """
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret_key,
            # Pass a LIST of allowed algorithms: this blocks a known attack
            # where a forged token claims a different (weaker) algorithm.
            algorithms=[ALGORITHM],
        )
    except jwt.InvalidTokenError:
        return None
    return payload.get("sub")
