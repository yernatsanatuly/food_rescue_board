# Food Rescue Board

**Course:** CSS 225 — Web Programming Fundamentals  
**Team:** T15  
**Assigned Topic:** #17 — Food Rescue Board  

Food Rescue Board is a full-stack web application built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2.x**, **Alembic**, and **vanilla HTML/CSS/JavaScript**. It allows campus hosts to publish surplus food offers with whole portion counts and pickup deadlines, while other users can reserve portions, cancel active reservations to restore availability, and have hosts confirm collection.

> All data used in this project is **demonstration data only**.

---

## Key Features & Business Rules

- **Authentication & Authorization:**
  - User registration, login, JWT verification (`HS256`), frontend logout, and **Argon2** password hashing.
  - Strict backend ownership checks: never trusts user IDs supplied by the frontend.
- **Food-Offer CRUD (`offers`):**
  - Create, browse/filter (search, category, hide expired, available only), inspect, update, and delete offers.
  - Only the offer owner can edit, delete, or view reservations for an offer.
  - Updating `total_portions` below already allocated portions is rejected.
- **Reservation Workflow (`reservations`):**
  - **Whole portions only:** rejects `<= 0`, floats, and booleans.
  - **Deadline enforcement:** rejects expired offers (`pickup_deadline <= now`) on both creation and reservation.
  - **Overbooking protection:** uses PostgreSQL `CHECK` constraints and row-level locking (`SELECT ... FOR UPDATE`) inside transactions to reject requests exceeding `available_portions`.
  - **No self-reservation:** offer owners cannot reserve their own offers.
  - **Cancellation:** only the reserving user can cancel an active (`reserved`) booking, atomically restoring `available_portions`.
  - **Collection confirmation:** only the offer owner can mark an active reservation as `collected` (recording `collected_at`).

---

## Tech Stack & Project Structure

| Layer | Technology |
| :--- | :--- |
| Frontend | HTML5, CSS3, vanilla JavaScript (`Fetch API`, `async`/`await`), responsive layout, WCAG-oriented accessibility |
| Backend | Python 3.12, FastAPI, Pydantic v2, Argon2 (`argon2-cffi`), JWT (`PyJWT`) |
| Database | PostgreSQL, SQLAlchemy 2.x, Alembic migrations |
| Testing | `pytest`, `httpx` / `TestClient`, separate PostgreSQL test database |

```text
food-rescue-board/
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 20261214_0001_initial_schema.py
├── alembic.ini
├── app/
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── deps.py
│   │   └── security.py
│   ├── models/
│   │   ├── offer.py
│   │   ├── reservation.py
│   │   └── user.py
│   ├── routers/
│   │   ├── auth.py
│   │   ├── offers.py
│   │   └── reservations.py
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── offer.py
│   │   └── reservation.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── offer_service.py
│   │   └── reservation_service.py
│   ├── main.py
│   └── seed.py
├── docker/
│   └── init-db.sql
├── docker-compose.yml
├── docs/
│   └── er-diagram.md
├── frontend/
│   ├── app.js
│   ├── index.html
│   └── styles.css
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_offers.py
│   └── test_reservations.py
├── .env.example
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## ER Diagram

See [docs/er-diagram.md](docs/er-diagram.md) for constraint details.

```mermaid
erDiagram
    USERS ||--o{ OFFERS : owns
    USERS ||--o{ RESERVATIONS : creates
    OFFERS ||--o{ RESERVATIONS : receives

    USERS {
        int id PK
        varchar email UK
        varchar full_name
        varchar password_hash
        timestamptz created_at
    }

    OFFERS {
        int id PK
        int owner_id FK
        varchar title
        text description
        varchar category
        varchar pickup_location
        int total_portions
        int available_portions
        timestamptz pickup_deadline
        timestamptz created_at
        timestamptz updated_at
    }

    RESERVATIONS {
        int id PK
        int offer_id FK
        int user_id FK
        int portions
        varchar status
        timestamptz created_at
        timestamptz updated_at
        timestamptz collected_at
    }
```

---

## Setup & Running Locally

### 1. Clone and create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and replace `JWT_SECRET_KEY` with a strong random string:

```bash
cp .env.example .env
```

Never commit `.env` or real database credentials to Git.

### 3. Start PostgreSQL (main DB + separate test DB)

**Option A — Docker Compose (recommended, creates both `food_rescue_db` and `food_rescue_test_db` on port `5435`):**

```bash
docker compose up -d
```

**Option B — Local PostgreSQL installation:**

Create two separate databases and update `DATABASE_URL` and `TEST_DATABASE_URL` in `.env`:

```bash
createdb food_rescue_db
createdb food_rescue_test_db
```

### 4. Run Alembic database migrations

```bash
alembic upgrade head
```

To test rolling back a migration:

```bash
alembic downgrade -1
alembic upgrade head
```

### 5. Seed demonstration data (optional, recommended for live demo)

```bash
python -m app.seed
```

Prepared demo accounts (password for all: `DemoPass123!`):
- `cafeteria@example.com` — Campus Cafeteria Demo (offer host)
- `bakery@example.com` — Student Bakery Demo (offer host)
- `student1@example.com` — Amina Demo (student with active reservation)
- `student2@example.com` — Timur Demo (student with collected reservation)

### 6. Start the FastAPI server

```bash
uvicorn app.main:app --reload
```

- Web application: `http://localhost:8000`
- Interactive OpenAPI docs: `http://localhost:8000/docs`

---

## Running Automated Tests

Automated backend tests run against the separate PostgreSQL database defined by `TEST_DATABASE_URL` (a guard in `tests/conftest.py` prevents running against `DATABASE_URL`).

```bash
pytest
```

### Covered Test Scenarios (11 tests)
1. Successful registration and duplicate email rejection (`409`).
2. Successful login with JWT verification (`/api/auth/me`) and invalid password rejection (`401`).
3. Protected endpoints rejected without valid authentication (`401`).
4. Full offer CRUD lifecycle (`POST`, `GET`, `PATCH`, `DELETE`).
5. Unauthorized modification, deletion, and reservation listing by another user rejected (`403`).
6. Invalid offer inputs rejected (zero portions, fractional portions, past pickup deadline).
7. Portion reservation and overbooking / self-reservation / fractional reservation rejection (`409`, `400`, `422`).
8. Expired offer reservation rejection (`400`).
9. Reservation cancellation ownership enforcement (`403`), double-cancel rejection (`409`), and restoration of `available_portions` allowing rebooking.
10. Collection confirmation restricted to offer owner (`403` for student), blocking cancellation after collection (`409`), and preventing reduction of `total_portions` below allocated portions (`400`).
11. Reservation listing endpoints (`/api/reservations/my`, `/api/offers/{id}/reservations`), health check, and frontend root entry.

---

## API Overview

| Method | Endpoint | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | Public | Health check |
| `POST` | `/api/auth/register` | Public | Register a new user and return JWT |
| `POST` | `/api/auth/login` | Public | Authenticate user and return JWT |
| `GET` | `/api/auth/me` | Bearer JWT | Get authenticated user profile |
| `GET` | `/api/offers` | Optional JWT | List offers (`active_only`, `available_only`, `category`, `search`, `mine_only`) |
| `POST` | `/api/offers` | Bearer JWT | Create a new food offer |
| `GET` | `/api/offers/{offer_id}` | Public | Get offer details |
| `PATCH` | `/api/offers/{offer_id}` | Owner JWT | Update an existing offer |
| `DELETE` | `/api/offers/{offer_id}` | Owner JWT | Delete an offer |
| `GET` | `/api/offers/{offer_id}/reservations` | Owner JWT | List reservations for an owned offer |
| `POST` | `/api/offers/{offer_id}/reservations` | Bearer JWT | Reserve whole portions on an active offer |
| `GET` | `/api/reservations/my` | Bearer JWT | List current user's reservations |
| `POST` | `/api/reservations/{reservation_id}/cancel` | Reserver JWT | Cancel active reservation and restore portions |
| `POST` | `/api/reservations/{reservation_id}/collect` | Offer Owner JWT | Confirm pickup collection |

---

## Security & Reliability Practices

- Passwords are stored exclusively as **Argon2** hashes; plaintext passwords are never persisted or returned.
- Real database credentials and JWT secrets live only in `.env` (excluded via `.gitignore`).
- Unhandled server errors return a generic JSON error (`500`) without exposing internal tracebacks.
- All user-generated text in the frontend is rendered with `textContent` / `document.createTextNode` (no raw `innerHTML` interpolation) to prevent XSS.

---

## Team T15 Contribution Table

| Member | Student ID | Primary Responsibility |
| :--- | :--- | :--- |
| Yernat Sanatuly | 250107016 | Backend architecture, FastAPI services/routers, JWT + Argon2 auth, automated tests |
| Arlan Auan | 250107003 | PostgreSQL schema, SQLAlchemy 2.x models, Alembic migrations, ER diagram, demo seed data |
| Yerassyl Nurlanbay | 250107025 | Responsive HTML/CSS layout, accessibility, offer and reservation modals |
| Yesdaulet Omirzak | 250107012 | Vanilla JS Fetch API integration, UI states (loading/empty/error/toast), documentation |

---

## AI-Use Statement

AI coding assistants were used during project development to help scaffold FastAPI layered modules, database migrations, responsive CSS/vanilla JS components, automated pytest cases, and documentation drafts. No private personal data, real production secrets, or confidential credentials were shared with AI tools. All team members reviewed, tested, verified against PostgreSQL, and understand the full request–response lifecycle of every submitted file.
