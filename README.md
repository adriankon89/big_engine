# Bid Engine API

Minimal API built with FastAPI and run with Docker. The application uses SQLAlchemy 2, Pydantic 2, and Alembic. PostgreSQL is used as the Compose database, according to the application configuration; SQLite is available as a local fallback through `DATABASE_URL`.

## Seller accounts and plans

Users are identities; seller accounts own auctions and plans. Creating a user does not create a seller account. A user can create one with `POST /seller-accounts` and list their accounts with `GET /seller-accounts`. Seller-scoped requests use the `X-Seller-Account-ID` header when the user belongs to more than one account. Memberships are modeled separately from platform roles, so a user can act as a seller without changing their moderator or admin role.

Existing users are migrated to a seller account with their current plan. New accounts start on Brown. The image limit per auction is:

| Plan | Maximum number of images |
| --- | ---: |
| Brown | 5 |
| Silver | 10 |
| Gold | 15 |
| Platinum | 20 |

Plan entitlements are defined in the application. Changing plans, inviting additional members, and payments are not currently supported. Plan and status are returned in seller-account responses, not user responses.

## Startup

```bash
docker compose up --build
```

The application will be available at `http://localhost:8000`. Compose also starts Redis, accessible from the host on port `6380`, and a Celery worker. Inside the Compose network, Redis still listens on port `6379`. OpenAPI documentation:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

Migrations run automatically before Uvicorn starts. The application container starts only after the PostgreSQL health check passes.

The worker listens for tasks from Redis. A sample `app.tasks.ping` task can be sent with:

```bash
docker compose exec app celery -A app.celery_app:celery_app call app.tasks.ping
```

The worker and API use the `CELERY_BROKER_URL` and `CELERY_RESULT_BACKEND` variables, configured by default for Redis databases `0` and `1`.

## Example requests

```bash
curl http://localhost:8000/health
curl http://localhost:8000/health/db
curl -X POST http://localhost:8000/bids \
  -H 'Content-Type: application/json' \
  -d '{"title":"Sample offer","amount":"125.50"}'
curl http://localhost:8000/bids
```

## Data preview

PostgreSQL runs with the persistent `postgres_data` volume. You can inspect the data using `psql` in the container:

```bash
docker compose exec db psql -U postgres -d bid_engine -c 'SELECT * FROM bids;'
```

If an external client is needed, you can later add the `5432:5432` port mapping in Compose, provided that the port is available.

## SQLite locally

Outside Docker, you can use SQLite:

```bash
DATABASE_URL=sqlite:///./bid_engine.db alembic upgrade head
DATABASE_URL=sqlite:///./bid_engine.db uvicorn app.main:app --reload
```

The `bid_engine.db` file can be opened, for example, with the SQLite extension for VS Code or with `sqlite3`.
