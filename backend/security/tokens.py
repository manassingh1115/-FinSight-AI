
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt

from backend.security.config import security_config


class TokenError(Exception):

    pass


class TokenService:

    def create_access_token(self, user_id: int):

        if (
            not isinstance(user_id, int)
            or isinstance(user_id, bool)
            or user_id <= 0
        ):

            raise ValueError(
                "Invalid user ID."
            )

        now = datetime.now(timezone.utc)

        expires_at = now + timedelta(
            minutes=security_config.ACCESS_TOKEN_EXPIRE_MINUTES
        )

        payload = {

            "sub": str(user_id),

            "type": "access",

            "iat": now,

            "nbf": now,

            "exp": expires_at,

            "jti": str(uuid4()),

            "iss": security_config.JWT_ISSUER,

            "aud": security_config.JWT_AUDIENCE

        }

        return jwt.encode(

            payload,

            security_config.JWT_SECRET_KEY,

            algorithm=security_config.JWT_ALGORITHM

        )

    def decode_access_token(self, token: str):

        try:

            payload = jwt.decode(

                token,

                security_config.JWT_SECRET_KEY,

                algorithms=[
                    security_config.JWT_ALGORITHM
                ],

                issuer=security_config.JWT_ISSUER,

                audience=security_config.JWT_AUDIENCE,

                options={

                    "require": [
                        "sub",
                        "type",
                        "iat",
                        "nbf",
                        "exp",
                        "jti",
                        "iss",
                        "aud"
                    ]

                }

            )

            if payload.get("type") != "access":

                raise TokenError(
                    "Invalid token type."
                )

            subject = payload.get("sub")

            if (
                not isinstance(subject, str)
                or not subject.isascii()
                or not subject.isdigit()
                or int(subject) <= 0
            ):

                raise TokenError(
                    "Invalid token subject."
                )

            return payload

        except jwt.ExpiredSignatureError as exc:

            raise TokenError(
                "Access token expired."
            ) from exc

        except jwt.InvalidTokenError as exc:

            raise TokenError(
                "Invalid access token."
            ) from exc

    def get_user_id(self, token: str):

        payload = self.decode_access_token(token)

        return int(payload["sub"])


token_service = TokenService()
