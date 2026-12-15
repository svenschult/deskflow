from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
)

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=64,
        pattern=r"^[a-zA-Z0-9._-]+$",
    ),
]


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Login(Form):
    username: Username
    password: SecretStr = Field(min_length=1, max_length=256)


class Reset(Form):
    password: SecretStr = Field(min_length=15, max_length=256)

    @field_validator("password")
    @classmethod
    def valid(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("Leeres Passwort")
        return value


class Change(Reset):
    current: SecretStr = Field(min_length=1, max_length=256)


class Profile(Form):
    display: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=100,
            pattern=r"^[^<>\p{Cc}]+$",
        ),
    ]
    email: EmailStr | None = None


class Account(Profile):
    username: Username
    roles: list[str] = Field(min_length=1, max_length=5)
    active: bool


class Create(Account, Reset):
    pass


class Rights(Form):
    permissions: list[str] = Field(max_length=100)


class Settings(Form):
    title: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=60,
            pattern=r"^[^<>\p{Cc}]+$",
        ),
    ]
    hours: int = Field(ge=1, le=8)
