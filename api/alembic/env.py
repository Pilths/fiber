import os

from alembic import context
from app.models import Base
from sqlalchemy import Connection, create_engine, text

# URL precedence: `-x dburl=...`, then ALEMBIC_DATABASE_URL, then DATABASE_URL.
url = (
    context.get_x_argument(as_dictionary=True).get("dburl")
    or os.environ.get("ALEMBIC_DATABASE_URL")
    or os.environ["DATABASE_URL"]
)

# PostGIS owns spatial_ref_sys; it is not part of our schema, so autogenerate and `alembic check` skip it.
POSTGIS_TABLES = {"spatial_ref_sys"}

# The migrations were squashed into versions/0017_baseline.py on 4 Dec 2026. A database at 0016 (production at
# that time) gets the changes of the old 0017_schema_tidy here and is stamped 0017.
# ponytail: one-off bridge; delete it once every database is at 0017 or later.
OLD_0016_TO_0017 = (
    "DROP TABLE job_runs",
    "ALTER TABLE reservations DROP CONSTRAINT reservations_fiber_monitored_ck",
    "ALTER TABLE reservations DROP COLUMN contractor",
    "ALTER TABLE reservations DROP COLUMN monitoring_code",
    "ALTER TABLE reservations DROP COLUMN fiber_monitored",
    "ALTER TABLE route_segments RENAME CONSTRAINT route_routes_pkey TO route_segments_pkey",
    "CREATE INDEX data_edits_user_id_ix ON data_edits (user_id)",
    "CREATE INDEX customers_created_by_ix ON customers (created_by)",
    "CREATE INDEX measurements_created_by_ix ON measurements (created_by)",
    "CREATE INDEX measurements_upload_id_ix ON measurements (upload_id)",
    "CREATE INDEX uploads_user_id_ix ON uploads (user_id)",
    "CREATE INDEX sites_lrd_site_id_ix ON sites (lrd_site_id)",
    "CREATE INDEX reservation_events_customer_id_ix ON reservation_events (customer_id)",
    "UPDATE alembic_version SET version_num = '0017'",
)
SQUASHED_REVISIONS = {f"{number:04d}" for number in range(1, 17)}


def include_object(object, name, type_, reflected, compare_to):
    is_postgis_table = type_ == "table" and name in POSTGIS_TABLES
    return not is_postgis_table


def is_upgrade_or_downgrade() -> bool:
    """Only these carry a target revision; `current` and `check` have none and must never change the database."""
    try:
        return context.get_revision_argument() is not None
    except KeyError:
        return False


def bridge_squashed_history(connection: Connection) -> None:
    if connection.execute(text("SELECT to_regclass('public.alembic_version')")).scalar() is None:
        return
    current = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
    if current not in SQUASHED_REVISIONS:
        return
    if current != "0016":
        raise RuntimeError(
            f"The database is at old revision {current}. Run `alembic upgrade head` at commit 71bd593 "
            "(before the migration squash) first, then upgrade again here."
        )
    for statement in OLD_0016_TO_0017:
        connection.execute(text(statement))


if context.is_offline_mode():
    context.configure(
        url=url, target_metadata=Base.metadata, literal_binds=True, include_object=include_object
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url)
    if is_upgrade_or_downgrade():
        with engine.begin() as connection:
            bridge_squashed_history(connection)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, include_object=include_object)
        with context.begin_transaction():
            context.run_migrations()
