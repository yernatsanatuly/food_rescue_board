# Entity-Relationship Diagram — Food Rescue Board

```mermaid
erDiagram
    USERS ||--o{ OFFERS : owns
    USERS ||--o{ RESERVATIONS : creates
    OFFERS ||--o{ RESERVATIONS : receives

    USERS {
        int id PK
        varchar email UK "NOT NULL, unique index"
        varchar full_name "NOT NULL"
        varchar password_hash "NOT NULL, Argon2"
        timestamptz created_at "NOT NULL, default now()"
    }

    OFFERS {
        int id PK
        int owner_id FK "REFERENCES users(id) ON DELETE CASCADE"
        varchar title "NOT NULL"
        text description "NOT NULL"
        varchar category "NOT NULL"
        varchar pickup_location "NOT NULL"
        int total_portions "NOT NULL, CHECK (> 0)"
        int available_portions "NOT NULL, CHECK (>= 0 AND <= total_portions)"
        timestamptz pickup_deadline "NOT NULL, indexed"
        timestamptz created_at "NOT NULL, default now()"
        timestamptz updated_at "NOT NULL, default now()"
    }

    RESERVATIONS {
        int id PK
        int offer_id FK "REFERENCES offers(id) ON DELETE CASCADE"
        int user_id FK "REFERENCES users(id) ON DELETE CASCADE"
        int portions "NOT NULL, CHECK (> 0)"
        varchar status "NOT NULL, CHECK IN (reserved, cancelled, collected)"
        timestamptz created_at "NOT NULL, default now()"
        timestamptz updated_at "NOT NULL, default now()"
        timestamptz collected_at "NULLABLE"
    }
```

## Database Integrity & Concurrency Rules

- **`users.email`**: Unique index; normalized to lowercase on backend registration/login.
- **`offers.total_portions > 0`**, **`offers.available_portions >= 0`**, **`offers.available_portions <= offers.total_portions`**: Enforced at both Pydantic validation and PostgreSQL `CHECK` constraint levels.
- **`reservations.portions > 0`** and **`reservations.status IN ('reserved', 'cancelled', 'collected')`**: Enforced via PostgreSQL `CHECK` constraints.
- **Row-level locking (`SELECT ... FOR UPDATE`)**: Used inside single database transactions when creating reservations, cancelling reservations, confirming collection, or adjusting `total_portions`, preventing overbooking under concurrent requests.
