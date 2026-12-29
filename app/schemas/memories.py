from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DiaryEmotion = Literal["Bình yên", "Vui vẻ", "Hoài niệm", "Bất ngờ", "Hứng thú", "Khác"]


class PersonalPlaceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    visit_date: date | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    personal_note: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Tên địa điểm không được để trống.")
        return value


class DiaryEntryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=10000)
    entry_date: date
    emotion: DiaryEmotion = "Khác"
    place_id: str | None = Field(default=None, min_length=1, max_length=10)
    personal_place_id: int | None = Field(default=None, gt=0)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Nội dung nhật ký không được để trống.")
        return value

    @model_validator(mode="after")
    def require_one_place(self):
        if (self.place_id is None) == (self.personal_place_id is None):
            raise ValueError("Chọn một địa điểm văn hóa hoặc địa điểm cá nhân.")
        return self
