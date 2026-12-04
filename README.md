# Fiber Dashboard (main branch)

Dark fibre network dashboard: a map of sites and segments, free cores per segment, and a reservation flow
(request, approve, release). PostgreSQL 18 with PostGIS and pg_trgm; one FastAPI container serves the API and the
built web app.

This is the production build: runtime code only. Development setup, DEV seed data, tests and docs
(including the database schema in `docs/db-schema.md`) are on the
[`dev` branch](https://github.com/Pilths/fiber/tree/dev).

## Run it (Docker and Docker Compose needed)

```bash
cp .env.example .env        # change both change-me values (the same password in each)
./scripts/get-tiles.sh      # map basemap, needs internet once
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m app.create_admin USERNAME "Display name"
```

The site is http://SERVER:8000 (`API_PORT` in `.env`). `create_admin` asks for the password.
Back up before every update: `./scripts/backup-db.sh`, then `docker compose up -d --build` and `alembic upgrade head`.

The database has one migration, `api/alembic/versions/0001_baseline.py`.
