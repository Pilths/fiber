"""events_v: one read-only history shape over reservation_events and data_edits

Revision ID: 0015
Revises: 0014

No new table and no copy: the view reads the two existing append-only tables. Columns: source and source_id (which
table and row; unique together), entity_type, entity_id, action, actor_id, actor, at, remark, before, after,
upload_id. before and after are jsonb.

Reservation events: entity_type 'reservation', entity_id the reservation id, action the event type, before always
NULL, after the cores an event covers ({"cores": [...]}) or, for 'corrected', the new customer and planned date.
data_edits rows: action is 'port_changed' for a core's port_a / port_b, the field itself when it already names an
event ('created', 'site_added', 'site_removed'), else '<field>_changed'; before and after are the old and new text.
"""
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

CREATE_VIEW = """
CREATE VIEW events_v AS
SELECT 'reservation_event'::text AS source, e.id AS source_id, 'reservation'::text AS entity_type,
       e.reservation_id AS entity_id, e.type AS action, e.user_id AS actor_id, u.display_name AS actor,
       e.created_at AS at, e.remarks AS remark, NULL::jsonb AS before,
       CASE
         WHEN e.type = 'corrected' THEN
           jsonb_strip_nulls(jsonb_build_object('customer', cu.name, 'planned_date', e.planned_date))
         WHEN k.cores IS NOT NULL THEN jsonb_build_object('cores', k.cores)
       END AS after,
       NULL::bigint AS upload_id
FROM reservation_events e
JOIN users u ON u.id = e.user_id
LEFT JOIN customers cu ON cu.id = e.customer_id
LEFT JOIN LATERAL (
  SELECT jsonb_agg(jsonb_build_object('core_id', c.id, 'number', c.number, 'segment_id', c.segment_id)
                   ORDER BY c.segment_id, c.number) AS cores
  FROM (SELECT core_id FROM release_cores WHERE event_id = e.id
        UNION ALL SELECT core_id FROM assign_cores WHERE event_id = e.id
        UNION ALL SELECT core_id FROM service_cores WHERE event_id = e.id) l
  JOIN cores c ON c.id = l.core_id
) k ON true
UNION ALL
SELECT 'data_edit', d.id, d.entity, d.entity_id,
       CASE
         WHEN d.entity = 'core' AND d.field IN ('port_a', 'port_b') THEN 'port_changed'
         WHEN d.field IN ('created', 'site_added', 'site_removed') THEN d.field
         ELSE d.field || '_changed'
       END,
       d.user_id, u.display_name, d.created_at, d.remarks, to_jsonb(d.old_value), to_jsonb(d.new_value), d.upload_id
FROM data_edits d
JOIN users u ON u.id = d.user_id
"""


def upgrade() -> None:
    op.execute(CREATE_VIEW)


def downgrade() -> None:
    op.execute("DROP VIEW events_v")
