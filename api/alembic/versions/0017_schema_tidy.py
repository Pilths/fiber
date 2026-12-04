"""Schema tidy before handover: drop unused objects, fix one old name, index the remaining foreign keys

Revision ID: 0017
Revises: 0016

- Drop table job_runs (no code reads or writes it).
- Drop reservations.contractor, monitoring_code, fiber_monitored and its CHECK (no code reads or writes them,
  NULL on every row). DDL does not fire the append-only row trigger.
- Rename the route_segments primary key from route_routes_pkey to route_segments_pkey.
- Add a btree index on each foreign key column that had none.
"""
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None

NEW_INDEXES = (
    ("data_edits", "user_id"),
    ("customers", "created_by"),
    ("measurements", "created_by"),
    ("measurements", "upload_id"),
    ("uploads", "user_id"),
    ("sites", "lrd_site_id"),
    ("reservation_events", "customer_id"),
)


def upgrade() -> None:
    op.execute("DROP TABLE job_runs")
    op.execute("ALTER TABLE reservations DROP CONSTRAINT reservations_fiber_monitored_ck")
    op.execute("ALTER TABLE reservations DROP COLUMN contractor")
    op.execute("ALTER TABLE reservations DROP COLUMN monitoring_code")
    op.execute("ALTER TABLE reservations DROP COLUMN fiber_monitored")
    op.execute("ALTER TABLE route_segments RENAME CONSTRAINT route_routes_pkey TO route_segments_pkey")
    for table, column in NEW_INDEXES:
        op.create_index(f"{table}_{column}_ix", table, [column])


def downgrade() -> None:
    for table, column in NEW_INDEXES:
        op.drop_index(f"{table}_{column}_ix", table_name=table)
    op.execute("ALTER TABLE route_segments RENAME CONSTRAINT route_segments_pkey TO route_routes_pkey")
    op.execute("ALTER TABLE reservations ADD COLUMN contractor text")
    op.execute("ALTER TABLE reservations ADD COLUMN monitoring_code text")
    op.execute("ALTER TABLE reservations ADD COLUMN fiber_monitored text")
    op.execute(
        "ALTER TABLE reservations ADD CONSTRAINT reservations_fiber_monitored_ck "
        "CHECK (fiber_monitored IN ('Y', 'N', 'WIP'))"
    )
    op.execute("""
        CREATE TABLE job_runs (
            job_name text NOT NULL,
            run_date date NOT NULL,
            ran_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (job_name, run_date)
        )
    """)
