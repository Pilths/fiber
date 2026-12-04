"""Dev-only: demo reservations for screenshots and UI checks. Every row is tagged by the SRF prefix "DEMO-".

Add:    python -m app.seed_dev_demo
Remove: python -m app.seed_dev_demo --remove
Reset:  python -m app.seed_dev_demo --reset (also removes e2e test leftovers and renames old DEV customers, see below)

Needs app.seed_dev and app.seed_dev_network first (users, DEV customers, DEV segments with verified cores).
Adding twice does nothing. Removing deletes only what this script made: the DEMO- reservations with their events and
core links, the OTDR readings tagged test_method 'OTDR (demo)', and the demo ports (labels FDF91-... and FDF92-...).
Those tables are append-only, so the removal switches their append-only triggers off inside one transaction and
back on before it commits; a failure rolls the whole thing back.
"""
import sys
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.auth.users import log_user_edit
from app.db import engine
from app.seed_dev_env import require_development
from app.loss.service import calculated_loss_db

PREFIX = "DEMO-"
READING_METHOD = "OTDR (demo)"
APPEND_ONLY_TABLES = ("reservations", "reservation_events", "reservation_cores", "release_cores", "service_cores",
                      "assign_cores", "measurements")


@dataclass
class Demo:
    srf: str
    planner: str  # username
    cores: int
    planned: str
    state: str  # pending, approved, stale, release, service_all, service_part, ended, rejected
    requested_days_ago: int
    decided_days_ago: int = 0  # approval or rejection
    later_days_ago: int = 0  # release request, in service or release
    remarks: str | None = None
    in_service: int = 0


DEMOS = [
    Demo("DEMO-10482", "planner1", 3, "2026-12-18", "pending", 3),
    Demo("DEMO-10483", "planner2", 2, "2027-01-12", "pending", 1),
    Demo("DEMO-10410", "planner1", 4, "2026-12-28", "approved", 20, 19),
    Demo("DEMO-10411", "planner2", 2, "2027-02-03", "approved", 12, 11),
    Demo("DEMO-10397", "planner1", 3, "2026-09-10", "stale", 151, 150),
    Demo("DEMO-10381", "planner2", 4, "2026-12-12", "release", 40, 39, 2,
         "Customer cancelled the upgrade.", 0),
    Demo("DEMO-10372", "admin1", 2, "2026-11-30", "service_all", 35, 34, 6, None, 2),
    Demo("DEMO-10366", "planner1", 4, "2026-12-05", "service_part", 33, 32, 6, None, 2),
    Demo("DEMO-10301", "admin1", 2, "2026-09-18", "ended", 120, 119, 52,
         "Service closed by customer."),
    Demo("DEMO-10355", "planner1", 3, "2026-11-05", "rejected", 29, 28, 0,
         "Cores are held for another request."),
]

SEGMENTS = "SELECT id, site_a_id, site_b_id, distance_km FROM segments WHERE verified_cores > 0 ORDER BY id"
FREE_CORES = """
SELECT c.id, c.number, c.port_a_id FROM cores c JOIN segments s ON s.id = c.segment_id
WHERE c.segment_id = :segment AND c.number <= s.verified_cores AND NOT c.in_use
  AND NOT EXISTS (SELECT 1 FROM core_holds h WHERE h.core_id = c.id)
ORDER BY c.number
"""
INSERT_RESERVATION = """
INSERT INTO reservations (customer_id, planner_id, planned_date, srf_id, opportunity_id, created_at)
VALUES (:customer, :planner, :planned, :srf, :opportunity, now() - make_interval(days => :days)) RETURNING id
"""
INSERT_EVENT = """
INSERT INTO reservation_events (reservation_id, type, user_id, remarks, created_at)
VALUES (:reservation, :type, :user, :remarks, now() - make_interval(days => :days)) RETURNING id
"""
LINK_CORE = "INSERT INTO reservation_cores (reservation_id, core_id) VALUES (:reservation, :core)"
HOLD_CORE = "INSERT INTO core_holds (core_id, reservation_id) VALUES (:core, :reservation)"
EVENT_CORE = "INSERT INTO {table} (event_id, core_id) VALUES (:event, :core)"
SET_IN_USE = "UPDATE cores SET in_use = true WHERE id = :core"
PORT = """
INSERT INTO ports (port_id, site_id) VALUES (:label, :site)
ON CONFLICT (site_id, port_id) DO UPDATE SET port_id = EXCLUDED.port_id RETURNING id
"""
SET_PORTS = "UPDATE cores SET port_a_id = :port_a, port_b_id = :port_b WHERE id = :core"
READING = """
INSERT INTO measurements (segment_id, core_id, loss_db, tested_date, test_method)
VALUES (:segment, :core, :loss, current_date - :days, :method)
"""

# old seed customer names, renamed in place by --reset so existing dev databases match the seed scripts
OLD_CUSTOMER_NAMES = {
    "DEV Telco Alpha": "Meranti Telecom Sdn Bhd",
    "DEV Telco Beta": "Cendana Networks Sdn Bhd",
    "DEV Bank Gamma": "Seroja Bank Berhad",
    "DEV Cloud Alpha": "Awan Biru Cloud Sdn Bhd",
    "DEV Cloud Beta": "Langit Data Sdn Bhd",
    "DEV Cloud Gamma": "Gemilang Cloud Sdn Bhd",
    "DEV Telco Delta": "Merbau Telecom Sdn Bhd",
    "DEV Telco Epsilon": "Tembusu Fibre Sdn Bhd",
    "DEV Media Zeta": "Kenari Media Sdn Bhd",
    "DEV Bank Eta": "Delima Bank Berhad",
}
RENAME_CUSTOMER = """
UPDATE customers SET name = :new WHERE name = :old AND NOT EXISTS (SELECT 1 FROM customers WHERE name = :new)
"""
# reservations left behind by e2e runs (SRF-E2E..., "E2E Customer ..." uploads, old dashboard requests made before
# SRF ID was required: no SRF, not imported), by rehearsals of docs/handover-workflow.md (SRF-HANDOVER...) and the
# pending requests of the older dev seeds (SRF-DASH-..., SRF-DEV-002), which would crowd the Needs approval badge
TEST_LEFTOVER_IDS = """
SELECT r.id FROM reservations r JOIN customers c ON c.id = r.customer_id
JOIN reservation_state_v s ON s.reservation_id = r.id
WHERE r.srf_id LIKE 'SRF-E2E%' OR r.srf_id LIKE 'SRF-HANDOVER%' OR c.name LIKE 'E2E Customer%'
   OR (r.srf_id IS NULL AND NOT r.imported)
   OR (s.status = 'pending' AND (r.srf_id LIKE 'SRF-DASH-%' OR r.srf_id = 'SRF-DEV-002'))
"""
DELETE_UNUSED_TEST_CUSTOMERS = """
DELETE FROM customers c WHERE c.name LIKE 'E2E Customer%'
  AND NOT EXISTS (SELECT 1 FROM reservations r WHERE r.customer_id = c.id)
  AND NOT EXISTS (SELECT 1 FROM reservation_events e WHERE e.customer_id = c.id)
"""

# e2e accounts (usernames e2e + digits) made by the UI tests; users are deactivated, never deleted
ACTIVE_E2E_USERS = "SELECT id FROM users WHERE username ~ '^e2e[0-9]+$' AND active"
DEACTIVATE_USERS = "UPDATE users SET active = false WHERE id = ANY(CAST(:ids AS bigint[]))"
DELETE_USER_SESSIONS = "DELETE FROM sessions WHERE user_id = ANY(CAST(:ids AS bigint[]))"
FIRST_ADMIN = "SELECT id FROM users WHERE username = 'admin1'"

# removal
DEMO_IDS = "SELECT id FROM reservations WHERE srf_id LIKE :prefix"
IDS = "ANY(CAST(:ids AS bigint[]))"
DEMO_CORES = f"SELECT DISTINCT core_id FROM reservation_cores WHERE reservation_id = {IDS}"
DEMO_SERVICE_CORES = f"""
SELECT DISTINCT sc.core_id FROM service_cores sc JOIN reservation_events e ON e.id = sc.event_id
WHERE e.reservation_id = {IDS}
"""
OWN_EVENTS = f"SELECT id FROM reservation_events WHERE reservation_id = {IDS}"
DELETE_STEPS = (
    f"DELETE FROM release_cores WHERE event_id IN ({OWN_EVENTS})",
    f"DELETE FROM service_cores WHERE event_id IN ({OWN_EVENTS})",
    f"DELETE FROM assign_cores WHERE event_id IN ({OWN_EVENTS})",
    f"DELETE FROM core_holds WHERE reservation_id = {IDS}",
    f"DELETE FROM reservation_events WHERE reservation_id = {IDS}",
    f"DELETE FROM reservation_cores WHERE reservation_id = {IDS}",
    f"DELETE FROM reservations WHERE id = {IDS}",
)
CLEAR_IN_USE = "UPDATE cores SET in_use = false WHERE id = ANY(CAST(:cores AS bigint[]))"
DEMO_PORT = "port_id ~ '^FDF9[12]-MOD[0-9]+-T[0-9]+-P[0-9]+$'"
CLEAR_DEMO_PORTS = f"""
UPDATE cores SET
  port_a_id = CASE WHEN port_a_id IN (SELECT id FROM ports WHERE {DEMO_PORT}) THEN NULL ELSE port_a_id END,
  port_b_id = CASE WHEN port_b_id IN (SELECT id FROM ports WHERE {DEMO_PORT}) THEN NULL ELSE port_b_id END
WHERE id = ANY(CAST(:cores AS bigint[]))
"""
DELETE_UNUSED_DEMO_PORTS = f"""
DELETE FROM ports p WHERE p.{DEMO_PORT}
  AND NOT EXISTS (SELECT 1 FROM cores c WHERE c.port_a_id = p.id OR c.port_b_id = p.id)
"""


def event(db: Session, reservation: int, kind: str, user: int, days: int, remarks: str | None = None) -> int:
    row = db.execute(text(INSERT_EVENT), {"reservation": reservation, "type": kind, "user": user,
                                          "remarks": remarks, "days": days})
    return row.scalar_one()


def pick_cores(db: Session, segments: list, taken: set[int], count: int, start: int):
    """The first `count` free low-numbered cores of one segment, starting the search at segment index `start`."""
    for offset in range(len(segments)):
        segment = segments[(start + offset) % len(segments)]
        free = [row for row in db.execute(text(FREE_CORES), {"segment": segment["id"]}) if row.id not in taken]
        if len(free) >= count:
            return segment, free[:count]
    sys.exit(f"no DEV segment has {count} free verified cores; run app.seed_dev_network first")


def add_ports(db: Session, segment, demo_index: int, core) -> None:
    if core.port_a_id is not None:
        return  # keep the DEV ports; removal only ever clears labels this script made
    label_a = f"FDF91-MOD{segment['id']}-T{demo_index + 1}-P{core.number}"
    label_b = f"FDF92-MOD{segment['id']}-T{demo_index + 1}-P{core.number}"
    port_a = db.execute(text(PORT), {"label": label_a, "site": segment["site_a_id"]}).scalar_one()
    port_b = db.execute(text(PORT), {"label": label_b, "site": segment["site_b_id"]}).scalar_one()
    db.execute(text(SET_PORTS), {"port_a": port_a, "port_b": port_b, "core": core.id})


def add_reading(db: Session, segment, core, position: int) -> None:
    calculated = calculated_loss_db(segment["distance_km"])
    if calculated is None:
        return
    loss = round(float(calculated) * (0.96 + 0.04 * (position % 3)), 2)
    db.execute(text(READING), {"segment": segment["id"], "core": core.id, "loss": loss,
                               "days": 9 + 3 * position, "method": READING_METHOD})


def add_demo(db: Session, demo: Demo, index: int, users: dict[str, int], customer_id: int,
             segments: list, taken: set[int]) -> None:
    owner, admin = users[demo.planner], users["admin1"]
    reservation = db.execute(text(INSERT_RESERVATION), {
        "customer": customer_id, "planner": owner, "planned": demo.planned, "srf": demo.srf,
        "opportunity": f"OP-{demo.srf[len(PREFIX):]}", "days": demo.requested_days_ago}).scalar_one()
    segment, cores = pick_cores(db, segments, taken, demo.cores, index * 3)
    taken.update(core.id for core in cores)
    for core in cores:
        db.execute(text(LINK_CORE), {"reservation": reservation, "core": core.id})
    event(db, reservation, "requested", owner, demo.requested_days_ago)
    if demo.state == "rejected":
        event(db, reservation, "rejected", admin, demo.decided_days_ago, demo.remarks)
    elif demo.state != "pending":
        event(db, reservation, "approved", admin, demo.decided_days_ago)
    holds = demo.state not in ("rejected", "ended")
    for core in cores:
        if holds:
            db.execute(text(HOLD_CORE), {"core": core.id, "reservation": reservation})
    if demo.state == "release":
        asked = event(db, reservation, "release_requested", owner, demo.later_days_ago, demo.remarks)
        for core in cores[:2]:
            db.execute(text(EVENT_CORE.format(table="release_cores")), {"event": asked, "core": core.id})
    if demo.state in ("service_all", "service_part"):
        marked = cores[:demo.in_service]
        done = event(db, reservation, "in_service", admin, demo.later_days_ago)
        for core in marked:
            db.execute(text(EVENT_CORE.format(table="service_cores")), {"event": done, "core": core.id})
            db.execute(text(SET_IN_USE), {"core": core.id})
    if demo.state == "ended":
        freed = event(db, reservation, "released", admin, demo.later_days_ago, demo.remarks)
        for core in cores:
            db.execute(text(EVENT_CORE.format(table="release_cores")), {"event": freed, "core": core.id})
    for position, core in enumerate(cores):
        if position % 3 != 2:  # two of every three cores get ports and a reading, the third stays "Not tested"
            add_ports(db, segment, index, core)
        if position % 3 == 0:
            add_reading(db, segment, core, index + position)


LOCAL_HOSTS = {"db", "localhost", "127.0.0.1"}


def require_local_dev_database() -> None:
    """Refuse unless the database is the local dev one (compose host `db` or localhost, database `fiber`)."""
    url = engine.url
    if url.host not in LOCAL_HOSTS or url.database != "fiber":
        sys.exit(f"seed_dev_demo refuses database {url.database!r} on host {url.host!r}: not the local dev one")
    print(f"database: {url.database} on {url.host}")


def add_all() -> None:
    with Session(engine) as db:
        if db.execute(text(DEMO_IDS), {"prefix": f"{PREFIX}%"}).first():
            print("demo reservations already present; nothing added (remove with --remove)")
            return
        users = {row.username: row.id for row in db.execute(
            text("SELECT id, username FROM users WHERE username IN ('planner1','planner2','admin1')"))}
        # Whatever customers exist, round robin by id; this script never creates a customer.
        customer_ids = list(db.execute(text("SELECT id FROM customers ORDER BY id")).scalars())
        missing = {name for name in ("planner1", "planner2", "admin1") if name not in users}
        if missing or not customer_ids:
            sys.exit(f"not found in the DEV data: {sorted(missing) or 'customers'}; run app.seed_dev first")
        segments = list(db.execute(text(SEGMENTS)).mappings())
        print(f"will add {len(DEMOS)} reservations")
        taken: set[int] = set()
        for index, demo in enumerate(DEMOS):
            add_demo(db, demo, index, users, customer_ids[index % len(customer_ids)], segments, taken)
        db.commit()
    print(f"added {len(DEMOS)} demo reservations ({PREFIX}...)")


def remove_all() -> None:
    with Session(engine) as db:
        ids = list(db.execute(text(DEMO_IDS), {"prefix": f"{PREFIX}%"}).scalars())
        if not ids:
            print("no demo reservations found; nothing removed")
            return
        remove_reservations(db, ids)
        db.commit()
    print(f"removed {len(ids)} demo reservations and their cores' ports and readings")


def remove_test_leftovers() -> None:
    """Remove e2e leftover reservations and unused e2e customers; rename old DEV customers to the seed names."""
    with Session(engine) as db:
        ids = list(db.execute(text(TEST_LEFTOVER_IDS)).scalars())
        print(f"will remove {len(ids)} e2e leftover reservations")
        if ids:
            remove_reservations(db, ids)
        customers = db.execute(text(DELETE_UNUSED_TEST_CUSTOMERS)).rowcount
        for old, new in OLD_CUSTOMER_NAMES.items():
            db.execute(text(RENAME_CUSTOMER), {"old": old, "new": new})
        users = deactivate_test_users(db)
        db.commit()
    print(f"removed {len(ids)} e2e leftover reservations and {customers} e2e customers; deactivated {users} e2e users")


def deactivate_test_users(db: Session) -> int:
    """Deactivate the e2e accounts, with a history row each (as an admin does it); the real accounts are not touched."""
    user_ids = list(db.execute(text(ACTIVE_E2E_USERS)).scalars())
    if not user_ids:
        return 0
    admin_id = db.execute(text(FIRST_ADMIN)).scalar_one()
    db.execute(text(DEACTIVATE_USERS), {"ids": user_ids})
    db.execute(text(DELETE_USER_SESSIONS), {"ids": user_ids})
    for user_id in user_ids:
        log_user_edit(db, user_id, admin_id, "active", "true", "false", "dev reset: e2e test account")
    return len(user_ids)


def remove_reservations(db: Session, ids: list[int]) -> None:
    """Delete these reservations with their events, holds and core links; undo their in-service flags and demo ports."""
    cores = list(db.execute(text(DEMO_CORES), {"ids": ids}).scalars())
    in_service = list(db.execute(text(DEMO_SERVICE_CORES), {"ids": ids}).scalars())
    print(f"will remove {len(ids)} reservations ({len(cores)} cores touched, {len(in_service)} in service)")
    for table in APPEND_ONLY_TABLES:
        db.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER {table}_append_only"))
    for statement in DELETE_STEPS:
        db.execute(text(statement), {"ids": ids})
    db.execute(text("DELETE FROM measurements WHERE test_method = :method"), {"method": READING_METHOD})
    for table in APPEND_ONLY_TABLES:
        db.execute(text(f"ALTER TABLE {table} ENABLE TRIGGER {table}_append_only"))
    db.execute(text(CLEAR_IN_USE), {"cores": in_service})
    db.execute(text(CLEAR_DEMO_PORTS), {"cores": cores})
    db.execute(text(DELETE_UNUSED_DEMO_PORTS))


def main() -> None:
    require_development("seed_dev_demo")
    require_local_dev_database()
    flags = sys.argv[1:]
    if "--reset" in flags:
        remove_test_leftovers()
    if "--remove" in flags or "--reset" in flags:
        remove_all()
    if "--remove" not in flags:
        add_all()


if __name__ == "__main__":
    main()
