"""drop the 'building' site kind

Revision ID: 0002
Revises: 0001

A building was drawn, routed and exported exactly like a plain site, so the kind is removed. Every 'building'
site becomes 'site'. Each change is kept as history: one data_edits row per site, attributed to the first admin
(a migration has no signed-in user). A database with building sites but no admin stops here instead.
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

REMARKS = "Building site kind removed (migration 0002)"


def upgrade() -> None:
    connection = op.get_bind()
    buildings = connection.exec_driver_sql("SELECT count(*) FROM sites WHERE kind = 'building'").scalar_one()
    if buildings:
        admin = connection.exec_driver_sql(
            "SELECT id FROM users WHERE role = 'admin' ORDER BY id LIMIT 1").scalar_one_or_none()
        if admin is None:
            raise RuntimeError("Sites of kind 'building' exist but there is no admin to record the change")
        op.execute(
            "INSERT INTO data_edits (entity, entity_id, field, old_value, new_value, remarks, user_id) "
            f"SELECT 'site', id, 'kind', 'building', 'site', '{REMARKS}', {int(admin)} "
            "FROM sites WHERE kind = 'building' ORDER BY id"
        )
        op.execute("UPDATE sites SET kind = 'site' WHERE kind = 'building'")
    op.execute("ALTER TABLE sites DROP CONSTRAINT sites_kind_ck")
    op.execute("ALTER TABLE sites ADD CONSTRAINT sites_kind_ck CHECK (kind IN ('site', 'data_center', 'toc'))")


def downgrade() -> None:
    # The converted sites stay 'site': their old kind is in data_edits.
    op.execute("ALTER TABLE sites DROP CONSTRAINT sites_kind_ck")
    op.execute(
        "ALTER TABLE sites ADD CONSTRAINT sites_kind_ck CHECK (kind IN ('site', 'building', 'data_center', 'toc'))")
