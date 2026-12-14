from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_CATEGORIES = (
    "Meal",
    "Bakery",
    "Produce",
    "Snacks",
    "Dairy",
    "Beverages",
    "Other",
)


def _validate_whole_int(value: Any) -> int:
    if isinstance(value, bool) or isinstance(value, float):
        raise ValueError("Portions must be a whole integer")
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped.lstrip("+-").isdigit():
            raise ValueError("Portions must be a whole integer")
        return int(stripped)
    if isinstance(value, int):
        return value
    raise ValueError("Portions must be a whole integer")


def _normalize_deadline(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _validate_category(value: str) -> str:
    cleaned = value.strip()
    if cleaned not in ALLOWED_CATEGORIES:
        allowed = ", ".join(ALLOWED_CATEGORIES)
        raise ValueError(f"Category must be one of: {allowed}")
    return cleaned


class OfferCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=5, max_length=1000)
    category: str = Field(default="Meal", max_length=50)
    pickup_location: str = Field(min_length=2, max_length=200)
    total_portions: int = Field(gt=0, le=500)
    pickup_deadline: datetime

    @field_validator("title", "description", "pickup_location")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned

    @field_validator("category")
    @classmethod
    def check_category(cls, value: str) -> str:
        return _validate_category(value)

    @field_validator("total_portions", mode="before")
    @classmethod
    def check_whole_portions(cls, value: Any) -> int:
        return _validate_whole_int(value)

    @field_validator("pickup_deadline")
    @classmethod
    def check_deadline(cls, value: datetime) -> datetime:
        return _normalize_deadline(value)


class OfferUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=150)
    description: str | None = Field(default=None, min_length=5, max_length=1000)
    category: str | None = Field(default=None, max_length=50)
    pickup_location: str | None = Field(default=None, min_length=2, max_length=200)
    total_portions: int | None = Field(default=None, gt=0, le=500)
    pickup_deadline: datetime | None = None

    @field_validator("title", "description", "pickup_location")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned

    @field_validator("category")
    @classmethod
    def check_optional_category(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _validate_category(value)

    @field_validator("total_portions", mode="before")
    @classmethod
    def check_optional_whole_portions(cls, value: Any) -> int | None:
        if value is None:
            return None
        return _validate_whole_int(value)

    @field_validator("pickup_deadline")
    @classmethod
    def check_optional_deadline(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return _normalize_deadline(value)


class OfferResponse(BaseModel):
    id: int
    owner_id: int
    owner_name: str
    title: str
    description: str
    category: str
    pickup_location: str
    total_portions: int
    available_portions: int
    reserved_portions: int
    pickup_deadline: datetime
    is_expired: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
