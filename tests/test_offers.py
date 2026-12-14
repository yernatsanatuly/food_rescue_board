from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient


def test_offer_crud_lifecycle(client: TestClient, auth_factory, future_deadline: str) -> None:
    host = auth_factory("host@example.com", "Host User")

    created = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Evening Pasta Boxes",
            "description": "Sealed vegetarian pasta trays from campus canteen.",
            "category": "Meal",
            "pickup_location": "Canteen Counter 2",
            "total_portions": 6,
            "pickup_deadline": future_deadline,
        },
    )
    assert created.status_code == 201
    offer = created.json()
    assert offer["owner_id"] == host["user"]["id"]
    assert offer["total_portions"] == 6
    assert offer["available_portions"] == 6
    assert offer["is_expired"] is False

    listed = client.get("/api/offers")
    assert listed.status_code == 200
    assert any(item["id"] == offer["id"] for item in listed.json())

    updated = client.patch(
        f"/api/offers/{offer['id']}",
        headers=host["headers"],
        json={"title": "Updated Pasta Boxes", "total_portions": 8},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated Pasta Boxes"
    assert updated.json()["total_portions"] == 8
    assert updated.json()["available_portions"] == 8

    deleted = client.delete(f"/api/offers/{offer['id']}", headers=host["headers"])
    assert deleted.status_code == 204

    after_delete = client.get(f"/api/offers/{offer['id']}")
    assert after_delete.status_code == 404


def test_another_user_unauthorized_modification_rejected(
    client: TestClient, auth_factory, future_deadline: str
) -> None:
    owner = auth_factory("owner@example.com", "Offer Owner")
    intruder = auth_factory("intruder@example.com", "Other Student")

    created = client.post(
        "/api/offers",
        headers=owner["headers"],
        json={
            "title": "Bakery Bagels",
            "description": "Fresh plain and sesame bagels in paper bags.",
            "category": "Bakery",
            "pickup_location": "Library Cafe",
            "total_portions": 5,
            "pickup_deadline": future_deadline,
        },
    )
    offer_id = created.json()["id"]

    patch_resp = client.patch(
        f"/api/offers/{offer_id}",
        headers=intruder["headers"],
        json={"title": "Hijacked Title"},
    )
    assert patch_resp.status_code == 403

    delete_resp = client.delete(
        f"/api/offers/{offer_id}",
        headers=intruder["headers"],
    )
    assert delete_resp.status_code == 403

    res_list_resp = client.get(
        f"/api/offers/{offer_id}/reservations",
        headers=intruder["headers"],
    )
    assert res_list_resp.status_code == 403


def test_invalid_offer_input_rejected(client: TestClient, auth_factory, future_deadline: str) -> None:
    host = auth_factory("validator@example.com", "Validation Host")

    zero_portions = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Zero Portions",
            "description": "Invalid zero portion offer.",
            "category": "Meal",
            "pickup_location": "Main Hall",
            "total_portions": 0,
            "pickup_deadline": future_deadline,
        },
    )
    assert zero_portions.status_code == 422

    fractional_portions = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Fractional Portions",
            "description": "Invalid fractional portion offer.",
            "category": "Meal",
            "pickup_location": "Main Hall",
            "total_portions": 2.5,
            "pickup_deadline": future_deadline,
        },
    )
    assert fractional_portions.status_code == 422

    past_deadline = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    expired_create = client.post(
        "/api/offers",
        headers=host["headers"],
        json={
            "title": "Past Offer",
            "description": "Cannot publish with a past deadline.",
            "category": "Snacks",
            "pickup_location": "Block C",
            "total_portions": 4,
            "pickup_deadline": past_deadline,
        },
    )
    assert expired_create.status_code == 400
