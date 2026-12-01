"""sites.state and sites.city: own optional text columns (an upload no longer keeps them in details)

Revision ID: 0013
Revises: 0012

Upgrade copies details State / City (any key case, trimmed, not blank) into the new columns, then removes
those keys from details. Downgrade copies the columns back into details as 'State' and 'City'.
"""
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

COPY_UP = """
UPDATE sites s SET {column} = k.val
FROM (
  SELECT DISTINCT ON (x.id) x.id, btrim(e.value) AS val
  FROM sites x, jsonb_each_text(x.details) e
  WHERE jsonb_typeof(x.details) = 'object' AND lower(e.key) = '{key}' AND btrim(e.value) <> ''
  ORDER BY x.id, e.key
) k
WHERE k.id = s.id AND s.{column} IS NULL
"""
STRIP_KEYS = """
UPDATE sites SET details = (
  SELECT coalesce(jsonb_object_agg(e.key, e.value), '{}'::jsonb)
  FROM jsonb_each(details) e WHERE lower(e.key) NOT IN ('state', 'city')
)
WHERE jsonb_typeof(details) = 'object'
  AND EXISTS (SELECT 1 FROM jsonb_object_keys(details) k WHERE lower(k) IN ('state', 'city'))
"""
COPY_DOWN = """
UPDATE sites SET details = coalesce(details, '{}'::jsonb)
    || jsonb_strip_nulls(jsonb_build_object('State', state, 'City', city))
WHERE state IS NOT NULL OR city IS NOT NULL
"""


def upgrade() -> None:
    op.execute("ALTER TABLE sites ADD COLUMN state text, ADD COLUMN city text")
    op.execute(COPY_UP.format(column="state", key="state"))
    op.execute(COPY_UP.format(column="city", key="city"))
    op.execute(STRIP_KEYS)


def downgrade() -> None:
    op.execute(COPY_DOWN)
    op.execute("ALTER TABLE sites DROP COLUMN state, DROP COLUMN city")
