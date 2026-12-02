"""Admin marks Reserved cores In service (and back): two event types, a link table, view changes

Revision ID: 0014
Revises: 0013

The state stays in cores.in_use (core_status_v already shows it as 'In use'). Each change also writes a
reservation event ('in_service' or 'service_undone') with the cores in service_cores, so history keeps it.
core_status_v lists the two new events as Reserved (a core still Reserved must not turn Available after them).
reservation_state_v: a reservation whose held cores are all in service is never stale, and a service_undone
event restarts the 3-month clock like a keep (so an undone core is not stale again at once).
"""
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

OLD_TYPES = ("requested", "approved", "rejected", "withdrawn", "kept", "release_requested",
             "released", "release_declined", "corrected", "assigned")
NEW_TYPES = OLD_TYPES + ("in_service", "service_undone")
RESERVED_EVENTS = ("approved", "kept", "release_requested", "release_declined", "corrected", "released", "assigned")


def _list(items: tuple[str, ...]) -> str:
    return ", ".join(f"'{item}'" for item in items)


CORE_STATUS_VIEW = """
CREATE OR REPLACE VIEW core_status_v AS
 SELECT c.id AS core_id,
        CASE
            WHEN c.in_use THEN 'In use'
            WHEN hold.last_event IN ({reserved}) THEN 'Reserved'
            WHEN hold.last_event = 'requested' THEN 'Requested'
            ELSE 'Available'
        END AS status
   FROM cores c
     LEFT JOIN LATERAL ( SELECT ( SELECT re.type
                   FROM reservation_events re
                  WHERE re.reservation_id = h.reservation_id
                  ORDER BY re.created_at DESC, re.id DESC
                 LIMIT 1) AS last_event
           FROM core_holds h
          WHERE h.core_id = c.id) hold ON true
"""

# The 0007 definition; the last line of is_stale and the service_undone term of stale_since are new.
STATE_VIEW_HEAD = """
CREATE OR REPLACE VIEW reservation_state_v AS
 SELECT reservation_id,
    status,
    last_event,
    last_event_at,
    last_reason AS last_remarks,
    stale_since,
    status = 'approved' AND last_event <> 'release_requested'
      AND (stale_since + '3 mons'::interval)::date < (now() AT TIME ZONE 'Asia/Kuala_Lumpur')::date{extra} AS is_stale
"""
ALL_IN_SERVICE = """
      AND NOT (EXISTS (SELECT 1 FROM core_holds h WHERE h.reservation_id = t.reservation_id)
               AND NOT EXISTS (SELECT 1 FROM core_holds h JOIN cores c ON c.id = h.core_id
                               WHERE h.reservation_id = t.reservation_id AND NOT c.in_use))"""
STATE_VIEW_TAIL = """
   FROM ( SELECT r.id AS reservation_id,
                CASE
                    WHEN ap.at IS NOT NULL THEN
                    CASE
                        WHEN rel.n > 0 AND NOT (EXISTS ( SELECT 1
                           FROM core_holds h
                          WHERE h.reservation_id = r.id)) THEN 'ended'
                        ELSE 'approved'
                    END
                    WHEN le.type = 'rejected' THEN 'rejected'
                    WHEN le.type = 'withdrawn' THEN 'withdrawn'
                    ELSE 'pending'
                END AS status,
            le.type AS last_event,
            le.created_at AS last_event_at,
                CASE
                    WHEN le.type = ANY (ARRAY['rejected', 'release_declined']) THEN le.reason
                    ELSE NULL
                END AS last_reason,
            GREATEST(
                CASE
                    WHEN r.imported AND r.planned_date IS NOT NULL THEN r.planned_date
                    ELSE (ap.at AT TIME ZONE 'Asia/Kuala_Lumpur')::date
                END, (kp.at AT TIME ZONE 'Asia/Kuala_Lumpur')::date,
                (su.at AT TIME ZONE 'Asia/Kuala_Lumpur')::date) AS stale_since
           FROM reservations r
             LEFT JOIN LATERAL ( SELECT e.type,
                    e.remarks AS reason,
                    e.created_at
                   FROM reservation_events e
                  WHERE e.reservation_id = r.id
                  ORDER BY e.created_at DESC, e.id DESC
                 LIMIT 1) le ON true
             LEFT JOIN LATERAL ( SELECT min(e.created_at) AS at
                   FROM reservation_events e
                  WHERE e.reservation_id = r.id AND e.type = 'approved') ap ON true
             LEFT JOIN LATERAL ( SELECT max(e.created_at) AS at
                   FROM reservation_events e
                  WHERE e.reservation_id = r.id AND e.type = 'kept') kp ON true
             LEFT JOIN LATERAL ( SELECT max(e.created_at) AS at
                   FROM reservation_events e
                  WHERE e.reservation_id = r.id AND e.type = 'service_undone') su ON true
             LEFT JOIN LATERAL ( SELECT count(*) AS n
                   FROM reservation_events e
                  WHERE e.reservation_id = r.id AND e.type = 'released') rel ON true) t
"""


def _set_types(types: tuple[str, ...], tail: str = "") -> None:
    op.execute("ALTER TABLE reservation_events DROP CONSTRAINT reservation_events_type_ck")
    op.execute(f"ALTER TABLE reservation_events ADD CONSTRAINT reservation_events_type_ck "
               f"CHECK (type IN ({_list(types)})){tail}")


def upgrade() -> None:
    _set_types(NEW_TYPES)
    op.execute("""
        CREATE TABLE service_cores (
            event_id bigint NOT NULL REFERENCES reservation_events(id),
            core_id bigint NOT NULL REFERENCES cores(id),
            PRIMARY KEY (event_id, core_id)
        )""")
    op.execute("CREATE INDEX service_cores_core_id_ix ON service_cores (core_id)")
    op.execute("CREATE TRIGGER service_cores_append_only BEFORE DELETE OR UPDATE ON service_cores "
               "FOR EACH ROW EXECUTE FUNCTION forbid_change()")
    op.execute(CORE_STATUS_VIEW.format(reserved=_list(RESERVED_EVENTS + ("in_service", "service_undone"))))
    op.execute(STATE_VIEW_HEAD.format(extra=ALL_IN_SERVICE) + STATE_VIEW_TAIL)


def downgrade() -> None:
    # The UPDATE below clears in_use on EVERY core that has a hold, seeded ones included (it cannot tell a
    # seeded flag from one set by Mark In service). In-use cores with no hold keep the flag. The in_service
    # events stay as history but no longer match the flag; re-mark by hand after upgrading again.
    op.execute(STATE_VIEW_HEAD.format(extra="") + STATE_VIEW_TAIL)
    op.execute(CORE_STATUS_VIEW.format(reserved=_list(RESERVED_EVENTS)))
    op.execute("DROP TABLE service_cores")
    op.execute("UPDATE cores SET in_use = false WHERE id IN (SELECT core_id FROM core_holds)")
    # Stays NOT VALID on purpose: in_service / service_undone rows stay (reservation_events is append-only), so
    # VALIDATE CONSTRAINT would fail. New rows are still checked. Nothing to backfill: those rows are history.
    _set_types(OLD_TYPES, " NOT VALID")
