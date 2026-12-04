# Fiber Dashboard (dev branch)

Dark fibre network dashboard: a map of sites and segments, free cores per segment, and a reservation flow
(request, approve, release). PostgreSQL 18 with PostGIS and pg_trgm, a FastAPI API (`api/`) and a React web app (`web/`).

This is the `dev` branch: development stack, DEV seed data, tests and docs. The `main` branch is the production build
(runtime code only).

## Bring it up (about 10 minutes, Docker and Docker Compose needed)

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed_dev
docker compose exec api python -m app.seed_dev_network
docker compose exec api python -m app.seed_dev_demo --reset
```

- Web: http://localhost:5173. API: http://localhost:8000 (`/api/health`, `/api/ready`).
- Sign in as `planner1` (planner) or `admin1` (admin). The password is `DEV_PASSWORD` in `.env`
  (`.env.example` sets the DEV value).
- `seed_dev_demo --reset` refuses any database that is not the local one named `fiber`, so keep `POSTGRES_DB=fiber`.
- Optional: `docker compose exec api python -m app.seed_dev_dashboard` and `python -m app.seed_dev_loss` add
  dashboard and loss sample data.
- Optional, needs internet once: `./scripts/get-tiles.sh` downloads the map basemap. Without it the map draws on a
  plain background.
- All seed data is DEV data with dummy names (`DEV ...` sites, dummy company names). Never run the seeds on production.

## The database

- One migration: `api/alembic/versions/0001_baseline.py` (a pg_dump of the schema). New migrations start at `0002`.
- Schema, relations, rules and known gaps: [`docs/db-schema.md`](docs/db-schema.md). Read sections 5 to 7 first.
- Reservation and core status are not stored; the views `reservation_state_v` and `core_status_v` compute them from
  events. Reservations, events, measurements and `data_edits` are append-only (database triggers).
- Check the models match the database: `docker compose exec api alembic check` (it does not compare views or triggers).
- Extensions: `postgis`, `pg_trgm`. Environment variables are listed in `.env.example` (names only here:
  `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`, `APP_ENV`, `ALLOW_DEV_HEADER`, `COOKIE_SECURE`,
  `LOG_LEVEL`, `DEV_PASSWORD`, `SESSION_HOURS`).
- Open a SQL shell: `docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'`.
- Schema-only dump of a fresh install (no data):

```bash
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --schema-only --no-owner --no-privileges' > fiber-schema.sql
```

## Tests and checks

```bash
docker compose exec api pytest                 # backend tests (they build their own fiber_test database)
docker compose exec api ruff check .
docker compose exec web npm run lint
docker compose exec web npx tsc -b --noEmit
```

## More

- `docs/PRD.md` requirements, `docs/architecture.md` design, `docs/DESIGN.md` UI rules.
- `docs/handover-workflow.md` the demo script and roles.
- `CLAUDE.md` commands and domain rules (it is also the instruction file for the coding agent used on this repo).
