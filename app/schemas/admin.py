from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AdminInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AccountStatusUpdate(AdminInput):
    locked: bool


class CategoryCreate(AdminInput):
    category_id: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=150)


class CategoryUpdate(AdminInput):
    name: str = Field(min_length=1, max_length=150)


class TagCreate(AdminInput):
    tag_id: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=150)
    tag_group: str | None = Field(default=None, max_length=100)
    description: str | None = None


class TagUpdate(AdminInput):
    name: str = Field(min_length=1, max_length=150)
    tag_group: str | None = Field(default=None, max_length=100)
    description: str | None = None


class PlaceFields(AdminInput):
    name: str = Field(min_length=1, max_length=255)
    category_id: str | None = Field(default=None, max_length=10)
    address: str | None = Field(default=None, max_length=255)
    ward: str | None = Field(default=None, max_length=150)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)
    open_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    close_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    opening_days: str | None = Field(default=None, max_length=255)
    description: str | None = None
    information_page: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=50)
    image_url: str | None = Field(default=None, max_length=500)


class PlaceCreate(PlaceFields):
    place_id: str = Field(min_length=1, max_length=10)


class EventFields(AdminInput):
    place_id: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=255)
    event_type: str | None = Field(default=None, max_length=150)
    description: str | None = None
    registration_url: str | None = Field(default=None, max_length=500)
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, ge=0)


class EventCreate(EventFields):
    event_id: str = Field(min_length=1, max_length=10)


AdminEntity = Literal["places", "categories", "tags", "events"]
