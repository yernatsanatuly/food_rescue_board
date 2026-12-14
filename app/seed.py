from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.offer import Offer
from app.models.reservation import Reservation
from app.models.user import User


def seed_demo_data() -> None:
    db = SessionLocal()
    try:
        demo_users = [
            ("cafeteria@example.com", "Campus Cafeteria Demo", "DemoPass123!"),
            ("bakery@example.com", "Student Bakery Demo", "DemoPass123!"),
            ("student1@example.com", "Amina Demo", "DemoPass123!"),
            ("student2@example.com", "Timur Demo", "DemoPass123!"),
        ]

        users_by_email: dict[str, User] = {}
        for email, full_name, password in demo_users:
            user = db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(password),
                )
                db.add(user)
                db.flush()
            users_by_email[email] = user

        existing_offers = db.scalars(select(Offer)).all()
        if not existing_offers:
            now = datetime.now(timezone.utc)
            cafeteria = users_by_email["cafeteria@example.com"]
            bakery = users_by_email["bakery@example.com"]
            student1 = users_by_email["student1@example.com"]
            student2 = users_by_email["student2@example.com"]

            offer_plov = Offer(
                owner_id=cafeteria.id,
                title="Evening Plov Portions",
                description="Fresh demo cafeteria lunch trays packaged in sealed takeaway boxes.",
                category="Meal",
                pickup_location="Main Canteen, Counter B",
                total_portions=10,
                available_portions=7,
                pickup_deadline=now + timedelta(hours=6),
            )
            offer_croissants = Offer(
                owner_id=bakery.id,
                title="Assorted Croissants & Buns",
                description="Unsold afternoon pastries from the campus coffee corner (demo item).",
                category="Bakery",
                pickup_location="Library Cafe, Ground Floor",
                total_portions=8,
                available_portions=6,
                pickup_deadline=now + timedelta(hours=4),
            )
            offer_salads = Offer(
                owner_id=cafeteria.id,
                title="Greek Salad Bowls",
                description="Chilled vegetable salad containers prepared for today's event (demo).",
                category="Produce",
                pickup_location="Student Center, Room 104",
                total_portions=6,
                available_portions=6,
                pickup_deadline=now + timedelta(hours=12),
            )
            offer_wraps = Offer(
                owner_id=bakery.id,
                title="Grilled Chicken Wraps",
                description="Individually wrapped snack portions left after seminar break (demo).",
                category="Snacks",
                pickup_location="Engineering Block, Lobby Desk",
                total_portions=5,
                available_portions=5,
                pickup_deadline=now + timedelta(hours=24),
            )
            offer_expired = Offer(
                owner_id=cafeteria.id,
                title="Morning Oatmeal Cups (Expired Demo)",
                description="Past-deadline sample offer to demonstrate expired booking rejection.",
                category="Dairy",
                pickup_location="Main Canteen, Counter A",
                total_portions=4,
                available_portions=4,
                pickup_deadline=now - timedelta(hours=2),
            )

            db.add_all([offer_plov, offer_croissants, offer_salads, offer_wraps, offer_expired])
            db.flush()

            res_active = Reservation(
                offer_id=offer_plov.id,
                user_id=student1.id,
                portions=3,
                status="reserved",
            )
            res_collected = Reservation(
                offer_id=offer_croissants.id,
                user_id=student2.id,
                portions=2,
                status="collected",
                collected_at=now - timedelta(minutes=25),
            )
            db.add_all([res_active, res_collected])

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
    print("Demo data seeded successfully.")
