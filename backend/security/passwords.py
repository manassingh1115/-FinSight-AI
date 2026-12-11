
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

from backend.security.config import security_config


class PasswordService:

    def __init__(self):

        self.hasher = PasswordHash.recommended()

    def validate_password(self, password: str):

        if not isinstance(password, str):

            raise ValueError(
                "Password must be a string."
            )

        if len(password) < security_config.MIN_PASSWORD_LENGTH:

            raise ValueError(
                "Password must contain at least "
                f"{security_config.MIN_PASSWORD_LENGTH} characters."
            )

        if len(password) > security_config.MAX_PASSWORD_LENGTH:

            raise ValueError(
                "Password exceeds the maximum length."
            )

        if not password.strip():

            raise ValueError(
                "Password cannot contain only whitespace."
            )

        return True

    def hash_password(self, password: str):

        self.validate_password(password)

        return self.hasher.hash(password)

    def verify_password(
        self,
        password: str,
        password_hash: str
    ):

        if not isinstance(password, str):

            return False

        if len(password) > security_config.MAX_PASSWORD_LENGTH:

            return False

        try:

            return self.hasher.verify(
                password,
                password_hash
            )

        except (
            ValueError,
            TypeError,
            UnknownHashError
        ):

            return False

    def verify_and_update(
        self,
        password: str,
        password_hash: str
    ):

        if not isinstance(password, str):

            return False, None

        if len(password) > security_config.MAX_PASSWORD_LENGTH:

            return False, None

        try:

            return self.hasher.verify_and_update(
                password,
                password_hash
            )

        except (
            ValueError,
            TypeError,
            UnknownHashError
        ):

            return False, None


password_service = PasswordService()
