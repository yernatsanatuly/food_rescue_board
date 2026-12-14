from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.offer import Offer
from app.models.reservation import Reservation
from app.models.user import User
from app.schemas.reservation import ReservationCreate, ReservationResponse


def serialize_reservation(reservation: Reservation) -> ReservationResponse:
    offer = reservation.offer
    deadline = offer.pickup_deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    return ReservationResponse(
        id=reservation.id,
        offer_id=reservation.offer_id,
        offer_title=offer.title,
        pickup_location=offer.pickup_location,
        pickup_deadline=deadline,
        offer_owner_id=offer.owner_id,
        offer_owner_name=offer.owner.full_name if offer.owner else "",
        user_id=reservation.user_id,
        user_name=reservation.user.full_name if reservation.user else "",
        portions=reservation.portions,
        status=reservation.status,
        created_at=reservation.created_at,
        updated_at=reservation.updated_at,
        collected_at=reservation.collected_at,
    )


def create_reservation(
    db: Session,
    offer_id: int,
    user: User,
    payload: ReservationCreate,
) -> ReservationResponse:
    now = datetime.now(timezone.utc)
    offer = db.scalar(select(Offer).where(Offer.id == offer_id).with_for_update())
    if offer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food offer not found",
        )
    if offer.owner_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot reserve portions from your own offer",
        )

    deadline = offer.pickup_deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    if deadline <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot reserve an expired offer",
        )
    if payload.portions > offer.available_portions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only {offer.available_portions} portion(s) available",
        )

    offer.available_portions -= payload.portions
    reservation = Reservation(
        offer_id=offer.id,
        user_id=user.id,
        portions=payload.portions,
        status="reserved",
    )
    db.add(reservation)
    db.commit()

    loaded = db.scalar(
        select(Reservation)
        .options(
            joinedload(Reservation.offer).joinedload(Offer.owner),
            joinedload(Reservation.user),
        )
        .where(Reservation.id == reservation.id)
    )
    return serialize_reservation(loaded)


def list_my_reservations(db: Session, user: User) -> list[ReservationResponse]:
    stmt = (
        select(Reservation)
        .options(
            joinedload(Reservation.offer).joinedload(Offer.owner),
            joinedload(Reservation.user),
        )
        .where(Reservation.user_id == user.id)
        .order_by(Reservation.created_at.desc(), Reservation.id.desc())
    )
    reservations = db.scalars(stmt).unique().all()
    return [serialize_reservation(item) for item in reservations]


def list_offer_reservations(
    db: Session,
    offer_id: int,
    owner: User,
) -> list[ReservationResponse]:
    offer = db.get(Offer, offer_id)
    if offer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food offer not found",
        )
    if offer.owner_id != owner.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the offer owner can view reservations for this offer",
        )
    stmt = (
        select(Reservation)
        .options(
            joinedload(Reservation.offer).joinedload(Offer.owner),
            joinedload(Reservation.user),
        )
        .where(Reservation.offer_id == offer_id)
        .order_by(Reservation.created_at.desc(), Reservation.id.desc())
    )
    reservations = db.scalars(stmt).unique().all()
    return [serialize_reservation(item) for item in reservations]


def cancel_reservation(
    db: Session,
    reservation_id: int,
    user: User,
) -> ReservationResponse:
    reservation = db.scalar(
        select(Reservation).where(Reservation.id == reservation_id).with_for_update()
    )
    if reservation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reservation not found",
        )
    if reservation.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the user who made this reservation can cancel it",
        )
    if reservation.status != "reserved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot cancel a reservation with status '{reservation.status}'",
        )

    offer = db.scalar(
        select(Offer).where(Offer.id == reservation.offer_id).with_for_update()
    )
    if offer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated offer not found",
        )

    reservation.status = "cancelled"
    offer.available_portions += reservation.portions
    db.commit()

    loaded = db.scalar(
        select(Reservation)
        .options(
            joinedload(Reservation.offer).joinedload(Offer.owner),
            joinedload(Reservation.user),
        )
        .where(Reservation.id == reservation.id)
    )
    return serialize_reservation(loaded)


def collect_reservation(
    db: Session,
    reservation_id: int,
    owner: User,
) -> ReservationResponse:
    reservation = db.scalar(
        select(Reservation).where(Reservation.id == reservation_id).with_for_update()
    )
    if reservation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reservation not found",
        )

    offer = db.get(Offer, reservation.offer_id)
    if offer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated offer not found",
        )
    if offer.owner_id != owner.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the offer owner can confirm collection",
        )
    if reservation.status != "reserved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot confirm collection for status '{reservation.status}'",
        )

    reservation.status = "collected"
    reservation.collected_at = datetime.now(timezone.utc)
    db.commit()

    loaded = db.scalar(
        select(Reservation)
        .options(
            joinedload(Reservation.offer).joinedload(Offer.owner),
            joinedload(Reservation.user),
        )
        .where(Reservation.id == reservation.id)
    )
    return serialize_reservation(loaded)
