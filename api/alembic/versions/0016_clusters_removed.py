"""Remove the cluster feature: clusters, cluster_sites and kmz_groups.cluster_id

Revision ID: 0016
Revises: 0015

Groups that belonged to a cluster are deleted with their elements. data_edits history rows stay.
"""
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP TABLE cluster_sites")
    op.execute("DELETE FROM kmz_elements WHERE group_id IN (SELECT id FROM kmz_groups WHERE cluster_id IS NOT NULL)")
    op.execute("DELETE FROM kmz_groups WHERE cluster_id IS NOT NULL")
    op.execute("ALTER TABLE kmz_groups DROP CONSTRAINT kmz_groups_one_target_ck")
    op.execute("DROP INDEX kmz_groups_cluster_id_ix")
    op.execute("ALTER TABLE kmz_groups DROP COLUMN cluster_id")
    op.execute(
        "ALTER TABLE kmz_groups ADD CONSTRAINT kmz_groups_one_target_ck CHECK (num_nonnulls(segment_id, site_id) = 1)"
    )
    op.execute("DROP TABLE clusters")


def downgrade() -> None:
    op.execute("""
        CREATE TABLE clusters (
            id bigserial PRIMARY KEY,
            name text NOT NULL,
            created_by bigint NOT NULL REFERENCES users (id),
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE UNIQUE INDEX clusters_name_lower_uq ON clusters (lower(name))")
    op.execute("""
        CREATE TABLE cluster_sites (
            cluster_id bigint NOT NULL REFERENCES clusters (id),
            site_id bigint NOT NULL REFERENCES sites (id),
            created_by bigint NOT NULL REFERENCES users (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            removed_at timestamptz,
            removed_by bigint REFERENCES users (id),
            PRIMARY KEY (cluster_id, site_id)
        )
    """)
    op.execute("CREATE INDEX cluster_sites_site_id_ix ON cluster_sites (site_id)")
    op.execute("CREATE INDEX cluster_sites_removed_by_ix ON cluster_sites (removed_by)")
    op.execute("ALTER TABLE kmz_groups ADD COLUMN cluster_id bigint REFERENCES clusters (id)")
    op.execute("CREATE INDEX kmz_groups_cluster_id_ix ON kmz_groups (cluster_id)")
    op.execute("ALTER TABLE kmz_groups DROP CONSTRAINT kmz_groups_one_target_ck")
    op.execute(
        "ALTER TABLE kmz_groups ADD CONSTRAINT kmz_groups_one_target_ck "
        "CHECK (num_nonnulls(segment_id, site_id, cluster_id) = 1)"
    )
