
import os

from pathlib import Path
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")


class SecurityConfig:

    JWT_ALGORITHM = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES = 15

    JWT_ISSUER = "finsight-ai"

    JWT_AUDIENCE = "finsight-api"

    MIN_PASSWORD_LENGTH = 12

    MAX_PASSWORD_LENGTH = 128

    def __init__(self):

        self.JWT_SECRET_KEY = os.getenv(
            "JWT_SECRET_KEY",
            ""
        )

        if len(self.JWT_SECRET_KEY) < 64:

            raise RuntimeError(
                "JWT_SECRET_KEY is missing or too short. "
                "Generate a secure secret in .env."
            )


security_config = SecurityConfig()
