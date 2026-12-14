from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.offer import Offer


def test_reservation_and_overbooking_rejected(
    client: TestClient, auth_factory, future_deadline: str
) -> None:
    host = auth_factory("host_res@example.com", "Cafe Host")
    student1 = auth_factory("student_one@example.com", "Student One")
    student2 = auth_factory("student_two@example.com", "Student Two")

    offer = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Sandwiches Pack",
            "description": "Club sandwiches packaged for evening pickup.",
            "category": "Snacks",
            "pickup_location": "Student Lounge",
            "total_portions": 4,
            "pickup_deadline": future_deadline,
        },
    ).json()

    first_res = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student1["headers"],
        json={"portions": 3},
    )
    assert first_res.status_code == 201
    assert first_res.json()["portions"] == 3
    assert first_res.json()["status"] == "reserved"

    overbook = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student2["headers"],
        json={"portions": 2},
    )
    assert overbook.status_code == 409

    self_reserve = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=host["headers"],
        json={"portions": 1},
    )
    assert self_reserve.status_code == 400

    fractional_reserve = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student2["headers"],
        json={"portions": 0.5},
    )
    assert fractional_reserve.status_code == 422

    refreshed = client.get(f"/api/offers/{offer['id']}").json()
    assert refreshed["available_portions"] == 1
    assert refreshed["reserved_portions"] == 3


def test_expired_offer_reservation_rejected(
    client: TestClient, db_session: Session, auth_factory
) -> None:
    host = auth_factory("expired_host@example.com", "Expired Host")
    student = auth_factory("expired_student@example.com", "Late Student")

    expired_offer = Offer(
        owner_id=host["user"]["id"],
        title="Expired Soup Cups",
        description="Already past pickup window.",
        category="Meal",
        pickup_location="Main Canteen",
        total_portions=5,
        available_portions=5,
        pickup_deadline=datetime.now(timezone.utc) - timedelta(minutes=30),
    )
    db_session.add(expired_offer)
    db_session.commit()
    db_session.refresh(expired_offer)

    attempt = client.post(
        f"/api/offers/{expired_offer.id}/reservations",
        headers=student["headers"],
        json={"portions": 1},
    )
    assert attempt.status_code == 400
    assert "expired" in attempt.json()["detail"].lower()


def test_cancellation_restores_portions_and_enforces_ownership(
    client: TestClient, auth_factory, future_deadline: str
) -> None:
    host = auth_factory("cancel_host@example.com", "Cancel Host")
    student1 = auth_factory("cancel_s1@example.com", "Reserver One")
    student2 = auth_factory("cancel_s2@example.com", "Reserver Two")

    offer = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Fruit Cups",
            "description": "Fresh chopped fruit cups ready for pickup.",
            "category": "Produce",
            "pickup_location": "Atrium Desk",
            "total_portions": 5,
            "pickup_deadline": future_deadline,
        },
    ).json()

    reservation = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student1["headers"],
        json={"portions": 3},
    ).json()

    assert client.get(f"/api/offers/{offer['id']}").json()["available_portions"] == 2

    unauthorized_cancel = client.post(
        f"/api/reservations/{reservation['id']}/cancel",
        headers=student2["headers"],
    )
    assert unauthorized_cancel.status_code == 403

    cancelled = client.post(
        f"/api/reservations/{reservation['id']}/cancel",
        headers=student1["headers"],
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    restored = client.get(f"/api/offers/{offer['id']}").json()
    assert restored["available_portions"] == 5

    double_cancel = client.post(
        f"/api/reservations/{reservation['id']}/cancel",
        headers=student1["headers"],
    )
    assert double_cancel.status_code == 409

    rebook = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student2["headers"],
        json={"portions": 5},
    )
    assert rebook.status_code == 201


def test_collection_confirmation_workflow(
    client: TestClient, auth_factory, future_deadline: str
) -> None:
    host = auth_factory("collect_host@example.com", "Collection Host")
    student = auth_factory("collect_student@example.com", "Collection Student")

    offer = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Warm Cinnamon Rolls",
            "description": "Boxed bakery pastries for evening rescue.",
            "category": "Bakery",
            "pickup_location": "Building B Cafe",
            "total_portions": 4,
            "pickup_deadline": future_deadline,
        },
    ).json()

    reservation = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student["headers"],
        json={"portions": 2},
    ).json()

    student_collect = client.post(
        f"/api/reservations/{reservation['id']}/collect",
        headers=student["headers"],
    )
    assert student_collect.status_code == 403

    owner_collect = client.post(
        f"/api/reservations/{reservation['id']}/collect",
        headers=host["headers"],
    )
    assert owner_collect.status_code == 200
    assert owner_collect.json()["status"] == "collected"
    assert owner_collect.json()["collected_at"] is not None

    cancel_after_collect = client.post(
        f"/api/reservations/{reservation['id']}/cancel",
        headers=student["headers"],
    )
    assert cancel_after_collect.status_code == 409

    reduce_below_allocated = client.patch(
        f"/api/offers/{offer['id']}",
        headers=host["headers"],
        json={"total_portions": 1},
    )
    assert reduce_below_allocated.status_code == 400


def test_reservation_listings_and_static_entry(
    client: TestClient, auth_factory, future_deadline: str
) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    index_page = client.get("/")
    assert index_page.status_code == 200
    assert "Food Rescue Board" in index_page.text

    host = auth_factory("list_host@example.com", "List Host")
    student = auth_factory("list_student@example.com", "List Student")

    offer = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Demo Rice Bowls",
            "description": "Warm demo rice bowls ready for evening pickup.",
            "category": "Meal",
            "pickup_location": "Main Canteen",
            "total_portions": 3,
            "pickup_deadline": future_deadline,
        },
    ).json()

    created_res = client.post(
        f"/api/offers/{offer['id']}/reservations",
        headers=student["headers"],
        json={"portions": 2},
    )
    assert created_res.status_code == 201

    my_res = client.get("/api/reservations/my", headers=student["headers"])
    assert my_res.status_code == 200
    assert len(my_res.json()) == 1
    assert my_res.json()[0]["offer_title"] == "Demo Rice Bowls"

    owner_res = client.get(f"/api/offers/{offer['id']}/reservations", headers=host["headers"])
    assert owner_res.status_code == 200
    assert len(owner_res.json()) == 1
    assert owner_res.json()[0]["user_name"] == "List Student"

