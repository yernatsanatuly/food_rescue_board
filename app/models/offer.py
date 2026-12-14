from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.reservation import Reservation
    from app.models.user import User


class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = (
        CheckConstraint("total_portions > 0", name="ck_offers_total_portions_positive"),
        CheckConstraint("available_portions >= 0", name="ck_offers_available_non_negative"),
        CheckConstraint("available_portions <= total_portions", name="ck_offers_available_lte_total"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="Meal")
    pickup_location: Mapped[str] = mapped_column(String(200), nullable=False)
    total_portions: Mapped[int] = mapped_column(Integer, nullable=False)
    available_portions: Mapped[int] = mapped_column(Integer, nullable=False)
    pickup_deadline: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="offers")
    reservations: Mapped[list["Reservation"]] = relationship(
        back_populates="offer", cascade="all, delete-orphan"
    )
