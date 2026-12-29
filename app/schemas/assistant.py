from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Tin nhắn không được để trống.")
        return value


class AssistantChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=12)
    selected_place_id: str | None = Field(default=None, max_length=10)
    allow_personal_context: bool = False

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Tin nhắn không được để trống.")
        return value


class AssistantPlaceTag(BaseModel):
    tag_id: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=120)


class AssistantPlaceCard(BaseModel):
    place_id: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=255)
    address: str | None = Field(default=None, max_length=500)
    image_url: str | None = Field(default=None, max_length=500)
    tags: list[AssistantPlaceTag] = Field(default_factory=list, max_length=3)
    reason: str = Field(min_length=1, max_length=500)


class AssistantChatResponse(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)
    places: list[AssistantPlaceCard] = Field(default_factory=list, max_length=3)
