from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_optional_user
from app.models.user import User
from app.schemas.offer import OfferCreate, OfferResponse, OfferUpdate
from app.schemas.reservation import ReservationCreate, ReservationResponse
from app.services import offer_service, reservation_service

router = APIRouter(prefix="/api/offers", tags=["Offers"])


@router.get("", response_model=list[OfferResponse])
def list_offers(
    active_only: bool = Query(default=False),
    available_only: bool = Query(default=False),
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    mine_only: bool = Query(default=False),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[OfferResponse]:
    return offer_service.list_offers(
        db,
        active_only=active_only,
        available_only=available_only,
        category=category,
        search=search,
        mine_only=mine_only,
        current_user=current_user,
    )


@router.post("", response_model=OfferResponse, status_code=status.HTTP_201_CREATED)
def create_offer(
    payload: OfferCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OfferResponse:
    return offer_service.create_offer(db, current_user, payload)


@router.get("/{offer_id}", response_model=OfferResponse)
def get_offer(offer_id: int, db: Session = Depends(get_db)) -> OfferResponse:
    return offer_service.get_offer_by_id(db, offer_id)


@router.patch("/{offer_id}", response_model=OfferResponse)
def update_offer(
    offer_id: int,
    payload: OfferUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OfferResponse:
    return offer_service.update_offer(db, offer_id, current_user, payload)


@router.delete("/{offer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_offer(
    offer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    offer_service.delete_offer(db, offer_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{offer_id}/reservations", response_model=list[ReservationResponse])
def list_offer_reservations(
    offer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReservationResponse]:
    return reservation_service.list_offer_reservations(db, offer_id, current_user)


@router.post(
    "/{offer_id}/reservations",
    response_model=ReservationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_reservation(
    offer_id: int,
    payload: ReservationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    return reservation_service.create_reservation(db, offer_id, current_user, payload)
