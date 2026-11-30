"""reservations.opportunity_id: Opportunity ID beside SRF ID (required on dashboard reservations, optional on import)

Revision ID: 0012
Revises: 0011
"""
from alembic import op

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE reservations ADD COLUMN opportunity_id text")


def downgrade() -> None:
    op.execute("ALTER TABLE reservations DROP COLUMN opportunity_id")
