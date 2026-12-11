
from pydantic import BaseModel, Field, field_validator


class ProfileUpdate(BaseModel):

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    @field_validator("full_name")
    @classmethod
    def validate_name(cls, value):

        value = value.strip()

        if len(value) < 2:
            raise ValueError("Full name is required.")

        return value


class PasswordChange(BaseModel):

    current_password: str = Field(
        min_length=1,
        max_length=128
    )

    new_password: str = Field(
        min_length=12,
        max_length=128
    )


class SessionRevokeRequest(BaseModel):

    password: str = Field(
        min_length=1,
        max_length=128
    )
