from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32)
    display_name: str | None = Field(default=None, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Username cần có ít nhất 3 ký tự.")
        if not all(char.isalnum() or char in "_.-" for char in value):
            raise ValueError("Username chỉ được chứa chữ, số, dấu chấm, gạch dưới hoặc gạch ngang.")
        return value

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("confirm_password")
    @classmethod
    def passwords_must_match(cls, value: str, info) -> str:
        password = info.data.get("password")
        if password is not None and value != password:
            raise ValueError("Mật khẩu xác nhận không khớp.")
        return value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip()


class AccountResponse(BaseModel):
    user_id: int
    username: str
    display_name: str
    dino_name: str = "Dino"
    role: Literal["user", "admin"]
    status: Literal["active", "locked"]
    created_at: datetime
    avatar_url: str | None = None


class AuthResponse(BaseModel):
    message: str
    user: AccountResponse
    token_type: Literal["cookie"] = "cookie"
    expires_in: int | None = None


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=1, max_length=80)

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Display Name không được để trống.")
        return value


class CompanionNameUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dino_name: str = Field(min_length=1, max_length=32)

    @field_validator("dino_name")
    @classmethod
    def normalize_dino_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Tên khủng long không được để trống.")
        return value


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("confirm_password")
    @classmethod
    def passwords_must_match(cls, value: str, info) -> str:
        password = info.data.get("new_password")
        if password is not None and value != password:
            raise ValueError("Mật khẩu xác nhận không khớp.")
        return value
