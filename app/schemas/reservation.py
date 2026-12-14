from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.offer import _validate_whole_int


class ReservationCreate(BaseModel):
    portions: int = Field(gt=0, le=500)

    @field_validator("portions", mode="before")
    @classmethod
    def check_whole_portions(cls, value: Any) -> int:
        return _validate_whole_int(value)


class ReservationResponse(BaseModel):
    id: int
    offer_id: int
    offer_title: str
    pickup_location: str
    pickup_deadline: datetime
    offer_owner_id: int
    offer_owner_name: str
    user_id: int
    user_name: str
    portions: int
    status: str
    created_at: datetime
    updated_at: datetime
    collected_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
