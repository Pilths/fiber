"""Dev-only: fill the Dashboard with mock reservations and loss readings. Safe to run again.

Run: python -m app.seed_dev_dashboard
Needs app.seed_dev and app.seed_dev_network first. Adds DEV customers, approved (Reserved), pending (Requested)
and count-only reservations on the DEV segments, and OTDR readings on segments that have none.
"""
import sys

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import engine
from app.seed_dev_env import require_development
from app.loss.service import calculated_loss_db

TAG = "DEV-DASH"
CUSTOMERS = ["Awan Biru Cloud Sdn Bhd", "Langit Data Sdn Bhd", "Gemilang Cloud Sdn Bhd", "Merbau Telecom Sdn Bhd",
             "Tembusu Fibre Sdn Bhd", "Kenari Media Sdn Bhd", "Delima Bank Berhad"]
LOSS_FACTORS = [0.95, 1.0, 1.04, 1.08]

SELECT_SEGMENTS = "SELECT id, survey_cores, distance_km FROM segments WHERE survey_cores > 0 ORDER BY id"
SELECT_FREE_CORES = """
SELECT c.id FROM cores c
WHERE c.segment_id = :segment_id AND c.number <= :verified
  AND NOT EXISTS (SELECT 1 FROM core_holds h WHERE h.core_id = c.id)
ORDER BY c.number DESC LIMIT :n
"""
INSERT_RESERVATION = """
INSERT INTO reservations (customer_id, planner_id, planned_date, srf_id, opportunity_id)
VALUES (:customer, :user, current_date + 30, :srf, :opp) RETURNING id
"""
INSERT_COUNT_ONLY = """
INSERT INTO reservations (customer_id, planner_id, imported, unassigned_cores, unassigned_segment_id)
VALUES (:customer, :user, true, :n, :segment_id) RETURNING id
"""
INSERT_EVENT = "INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r, :type, :user)"
INSERT_RESERVATION_CORE = "INSERT INTO reservation_cores (reservation_id, core_id) VALUES (:r, :c)"
INSERT_HOLD = "INSERT INTO core_holds (core_id, reservation_id) VALUES (:c, :r)"
HAS_READING = "SELECT 1 FROM measurements WHERE segment_id = :segment_id LIMIT 1"
SELECT_CORES = "SELECT id FROM cores WHERE segment_id = :segment_id ORDER BY number LIMIT 2"
INSERT_MEASUREMENT = """
INSERT INTO measurements (segment_id, core_id, loss_db, tested_on, test_method, field_team)
VALUES (:segment_id, :core_id, :loss_db, current_date - :days_ago, 'OTDR', :tag)
"""


def main() -> None:
    require_development("seed_dev_dashboard")
    with Session(engine) as db:
        def one(sql: str, **params: object) -> int | None:
            return db.execute(text(sql), params).scalar()

        if one("SELECT 1 FROM customers WHERE name = :n", n=CUSTOMERS[0]):
            print("dashboard mock data already present; nothing added")
            return
        planner = one("SELECT id FROM users WHERE username = 'planner1'")
        admin = one("SELECT id FROM users WHERE username = 'admin1'")
        if planner is None or admin is None:
            sys.exit("planner1 / admin1 not found; run app.seed_dev first")
        customer = [one("INSERT INTO customers (name, created_by) VALUES (:n, :u) RETURNING id", n=n, u=planner)
                    for n in CUSTOMERS]
        segments = list(db.execute(text(SELECT_SEGMENTS)).mappings())
        reserved = requested = count_only = readings = 0
        for index, segment in enumerate(segments):
            segment_id, verified = segment["id"], segment["survey_cores"]
            plan = [("approved", customer[index % 7], (index * 5) % 9),
                    ("requested", customer[(index + 3) % 7], (index * 3) % 4)]
            for status, customer_id, wanted in plan:
                core_ids = [row[0] for row in db.execute(
                    text(SELECT_FREE_CORES), {"segment_id": segment_id, "verified": verified, "n": wanted})]
                if not core_ids:
                    continue
                res = one(INSERT_RESERVATION, customer=customer_id, user=planner,
                          srf=f"SRF-DASH-{segment_id}-{status[:3]}", opp=f"OPP-DASH-{segment_id}")
                db.execute(text(INSERT_EVENT), {"r": res, "type": "requested", "user": planner})
                if status == "approved":
                    db.execute(text(INSERT_EVENT), {"r": res, "type": "approved", "user": admin})
                for core_id in core_ids:
                    db.execute(text(INSERT_RESERVATION_CORE), {"r": res, "c": core_id})
                    db.execute(text(INSERT_HOLD), {"c": core_id, "r": res})
                if status == "approved":
                    reserved += len(core_ids)
                else:
                    requested += len(core_ids)
            if index % 4 == 1:
                res = one(INSERT_COUNT_ONLY, customer=customer[(index + 1) % 7], user=planner, n=2,
                          segment_id=segment_id)
                for who, kind in ((planner, "requested"), (admin, "approved")):
                    db.execute(text(INSERT_EVENT), {"r": res, "type": kind, "user": who})
                count_only += 2
            calculated = calculated_loss_db(segment["distance_km"])
            if calculated is not None and not one(HAS_READING, segment_id=segment_id):
                factor = LOSS_FACTORS[index % len(LOSS_FACTORS)]
                for core_id in [row[0] for row in db.execute(text(SELECT_CORES), {"segment_id": segment_id})]:
                    db.execute(text(INSERT_MEASUREMENT), {
                        "segment_id": segment_id, "core_id": core_id, "loss_db": round(float(calculated) * factor, 2),
                        "days_ago": 7 + index, "tag": TAG})
                    readings += 1
        db.commit()
    print(f"customers {len(CUSTOMERS)}, reserved cores {reserved}, requested cores {requested}, "
          f"count-only cores {count_only}, readings {readings}")


if __name__ == "__main__":
    main()
