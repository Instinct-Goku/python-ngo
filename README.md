# NGO Donation & Event Management API

FastAPI backend for NGO donation declarations and event management.

## Requirements

- Python 3.12+
- PostgreSQL 16+
- Docker and Docker Compose

## Local setup

```powershell
Copy-Item .env.example .env
# Edit .env and set strong JWT and bootstrap credentials.
python -m pip install -e ".[test]"
python -m app.database.migrate
uvicorn app.main:app --reload
```

Swagger UI is available at `http://localhost:8000/docs`.

## Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
docker compose exec api python -m app.database.migrate
```

Migrate the database before starting the API in production. The API startup
creates the configured bootstrap admin only if no admin account exists.

## Tests

```powershell
pytest
```

The API exposes only `/api/v1` business routes. It records donation declarations;
it does not process payments or verify bank, UPI, cheque, or gateway settlement.
