from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.reservation import ReservationResponse
from app.services import reservation_service

router = APIRouter(prefix="/api/reservations", tags=["Reservations"])


@router.get("/my", response_model=list[ReservationResponse])
def list_my_reservations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReservationResponse]:
    return reservation_service.list_my_reservations(db, current_user)


@router.post("/{reservation_id}/cancel", response_model=ReservationResponse)
def cancel_reservation(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    return reservation_service.cancel_reservation(db, reservation_id, current_user)


@router.post("/{reservation_id}/collect", response_model=ReservationResponse)
def collect_reservation(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReservationResponse:
    return reservation_service.collect_reservation(db, reservation_id, current_user)
