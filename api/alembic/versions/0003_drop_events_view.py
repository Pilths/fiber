"""drop the events_v view

Revision ID: 0003
Revises: 0002

No code read events_v: reservation history comes from reservation_events and edit history from data_edits.
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP VIEW public.events_v")


def downgrade() -> None:
    raise NotImplementedError("events_v was dropped unused; restore its definition from 0001_baseline if needed")
