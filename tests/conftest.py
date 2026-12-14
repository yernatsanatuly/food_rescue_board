from collections.abc import Generator
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import Offer, Reservation, User

settings = get_settings()

if settings.test_database_url == settings.database_url:
    raise RuntimeError("TEST_DATABASE_URL must be different from DATABASE_URL")

test_engine = create_engine(settings.test_database_url, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(
    bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables() -> Generator[None, None, None]:
    yield
    with test_engine.begin() as connection:
        connection.execute(text("TRUNCATE TABLE reservations, offers, users RESTART IDENTITY CASCADE"))


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_factory(client: TestClient):
    def _create_user(email: str, full_name: str, password: str = "StrongPass123!") -> dict:
        response = client.post(
            "/api/auth/register",
            json={"email": email, "full_name": full_name, "password": password},
        )
        assert response.status_code == 201
        data = response.json()
        return {
            "token": data["access_token"],
            "headers": {"Authorization": f"Bearer {data['access_token']}"},
            "user": data["user"],
        }

    return _create_user


@pytest.fixture
def future_deadline() -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat()
