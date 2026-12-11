
from datetime import datetime, timedelta, timezone

import jwt

from backend.security.config import security_config

from backend.security.passwords import password_service

from backend.security.tokens import (
    token_service,
    TokenError
)


def expect_rejection(token):

    try:

        token_service.decode_access_token(token)

    except TokenError:

        return

    raise AssertionError(
        "Invalid token was accepted."
    )


def run_security_checks():

    print("=" * 60)
    print("FINSIGHT AI - AUTHENTICATION SECURITY CHECK")
    print("=" * 60)

    password = "FinSight-Test-Password-2026!"

    first_hash = password_service.hash_password(
        password
    )

    second_hash = password_service.hash_password(
        password
    )

    assert first_hash.startswith("$argon2id$")

    print("[OK] Argon2id password hashing")

    assert first_hash != second_hash

    print("[OK] Unique password salts")

    assert password_service.verify_password(
        password,
        first_hash
    )

    print("[OK] Correct password accepted")

    assert not password_service.verify_password(
        "IncorrectPassword123!",
        first_hash
    )

    print("[OK] Incorrect password rejected")

    try:

        password_service.hash_password("123")

    except ValueError:

        print("[OK] Short password rejected")

    else:

        raise AssertionError(
            "Short password accepted."
        )

    token = token_service.create_access_token(1)

    payload = token_service.decode_access_token(
        token
    )

    assert payload["sub"] == "1"

    assert payload["type"] == "access"

    assert token_service.get_user_id(token) == 1

    print("[OK] JWT creation and validation")

    header, body, signature = token.split(".")

    replacement = (
        "A" if signature[0] != "A" else "B"
    )

    tampered = (
        f"{header}.{body}."
        f"{replacement}{signature[1:]}"
    )

    expect_rejection(tampered)

    print("[OK] Tampered token rejected")

    now = datetime.now(timezone.utc)

    expired_payload = dict(payload)

    expired_payload["iat"] = now - timedelta(
        minutes=30
    )

    expired_payload["nbf"] = now - timedelta(
        minutes=30
    )

    expired_payload["exp"] = now - timedelta(
        minutes=15
    )

    expired_token = jwt.encode(

        expired_payload,

        security_config.JWT_SECRET_KEY,

        algorithm=security_config.JWT_ALGORITHM

    )

    expect_rejection(expired_token)

    print("[OK] Expired token rejected")

    wrong_audience = dict(payload)

    wrong_audience["aud"] = "invalid-api"

    wrong_audience_token = jwt.encode(

        wrong_audience,

        security_config.JWT_SECRET_KEY,

        algorithm=security_config.JWT_ALGORITHM

    )

    expect_rejection(wrong_audience_token)

    print("[OK] Incorrect token audience rejected")

    wrong_type = dict(payload)

    wrong_type["type"] = "refresh"

    wrong_type_token = jwt.encode(

        wrong_type,

        security_config.JWT_SECRET_KEY,

        algorithm=security_config.JWT_ALGORITHM

    )

    expect_rejection(wrong_type_token)

    print("[OK] Incorrect token type rejected")

    unsigned_token = jwt.encode(

        payload,

        key="",

        algorithm="none"

    )

    expect_rejection(unsigned_token)

    print("[OK] Unsigned token rejected")

    print("\nALL AUTHENTICATION SECURITY CHECKS PASSED")


if __name__ == "__main__":

    run_security_checks()

