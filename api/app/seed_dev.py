"""Synthetic dev data (interim, until the real seed from the mock Excel). Run: python -m app.seed_dev"""
import os
import random
import sys
from typing import Any

from argon2 import PasswordHasher
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import engine
from app.environment import dev_password
from app.loss.service import calculated_loss_db

# code, name, kind, (lon, lat) or None
SITES = [
    ("KL", "DEV Kuala Lumpur DC", "data_center", (101.6869, 3.1390)),
    ("CJ", "DEV Cyberjaya DC", "data_center", (101.6500, 2.9213)),
    ("BJ", "DEV Bukit Jalil TOC", "toc", (101.6990, 3.0580)),
    ("IPH", "DEV Ipoh Exchange", "site", (101.0901, 4.5975)),
    ("PEN", "DEV Penang Tower", "building", (100.3327, 5.4164)),
    ("KTN", "DEV Kuantan Hut", "site", None),
]
# FAKE state and city per DEV site name: dev data only, not real site data.
SITE_PLACE = {
    "DEV Kuala Lumpur DC": ("Kuala Lumpur", "Kuala Lumpur"),
    "DEV Cyberjaya DC": ("Selangor", "Cyberjaya"),
    "DEV Bukit Jalil TOC": ("Kuala Lumpur", "Bukit Jalil"),
    "DEV Ipoh Exchange": ("Perak", "Ipoh"),
    "DEV Penang Tower": ("Penang", "George Town"),
    "DEV Kuantan Hut": ("Pahang", "Kuantan"),
}
SET_PLACE_SQL = "UPDATE sites SET state = :state, city = :city WHERE name = :name AND state IS NULL AND city IS NULL"
# site A, site B, route type (unused: derived from the site kinds), region, distance_km,
# loss factor vs distance*0.3 (None = no measurements)
SEGMENTS: list[tuple[str, str, str, str, float | None, float | None]] = [
    ("KL", "CJ", "Metro", "Central", 32.5, 1.0),
    ("CJ", "BJ", "Metro", "Central", 18.2, 1.05),
    ("KL", "BJ", "Metro", "Central", 12.0, 1.3),
    ("KL", "IPH", "Trunk", "North", 205.0, 0.95),
    ("IPH", "PEN", "Trunk", "North", 120.4, 1.15),
    ("KL", "KTN", "Trunk", "East Coast", 290.0, 1.0),
    ("BJ", "KTN", "Metro", "East Coast", None, None),
]
CORES = 24


def dev_port_label(site_name: str, segment_id: int, core_number: int) -> str:
    """Huts and towers hang on an ODF wall; data centers and exchanges use an FDF (frame, module, tray, port)."""
    if site_name.endswith(("Hut", "Tower")):
        return f"ODF{segment_id}-P{core_number}"
    module = (core_number - 1) // 12 + 1
    tray = (core_number - 1) % 12 // 4 + 1
    port = (core_number - 1) % 4 + 1
    return f"FDF{segment_id}-MOD{module}-T{tray}-P{port}"


def run(db: Session) -> None:
    def one(sql: str, **p: Any) -> int:
        return db.execute(text(sql), p).scalar_one()

    def ins(sql: str, **p: Any) -> None:
        db.execute(text(sql), p)

    dev_hash = PasswordHasher().hash(dev_password())  # development only
    user = {
        u: one("INSERT INTO users (username, display_name, role, password_hash, must_change_password) "
               "VALUES (:u, :d, :r, :h, false) RETURNING id", u=u, d=f"DEV {u}", r=r, h=dev_hash)
        for u, r in [("planner1", "planner"), ("planner2", "planner"), ("admin1", "admin"), ("admin2", "admin")]
    }

    site: dict[str, int] = {}
    for code, name, kind, lonlat in SITES:
        geom = "ST_SetSRID(ST_MakePoint(:lon, :lat), 4326)" if lonlat else "NULL"
        lon, lat = lonlat or (None, None)
        site[code] = one(f"INSERT INTO sites (name, kind, geom) VALUES (:n, :k, {geom}) RETURNING id",
                         n=name, k=kind, lon=lon, lat=lat)

    for name, (state, city) in SITE_PLACE.items():
        ins(SET_PLACE_SQL, name=name, state=state, city=city)

    site_name = {code: name for code, name, _, _ in SITES}
    rng = random.Random(1)
    segment: list[int] = []
    cores: dict[int, dict[int, int]] = {}  # segment id -> core number -> core id
    for n, (a, b, _route_type, region, km, factor) in enumerate(SEGMENTS, start=1):
        sid = one("INSERT INTO segments (site_a_id, site_b_id, region, distance_km, survey_cores) "
                  "VALUES (:a, :b, :g, :d, :n) RETURNING id", a=site[a], b=site[b], g=region, d=km, n=CORES)
        segment.append(sid)
        cores[sid] = {}
        for num in range(1, CORES + 1):
            ports = [one("INSERT INTO ports (port_id, site_id) VALUES (:p, :s) RETURNING id",
                         p=dev_port_label(site_name[code], sid, num), s=site[code])
                     for code, end in ((a, "A"), (b, "B"))]
            in_use = 10 <= num <= 13 and n <= 5
            cores[sid][num] = one(
                "INSERT INTO cores (segment_id, number, port_a_id, port_b_id, in_use) "
                "VALUES (:s, :n, :pa, :pb, :u) RETURNING id",
                s=sid, n=num, pa=ports[0], pb=ports[1], u=in_use)
        if km is not None and factor is not None:
            for _ in range(3):
                loss_db = round(float(calculated_loss_db(km)) * factor * rng.uniform(0.97, 1.03), 3)
                days_ago = rng.randint(1, 300)
                ins("INSERT INTO measurements (segment_id, core_id, loss_db, tested_on) "
                    "VALUES (:s, :c, :l, current_date - :d)",
                    s=sid, c=cores[sid][1], l=loss_db, d=days_ago)

    # routes: a long route (several segments) and a short one
    for sites_ab, segments_in in [(("KL", "PEN"), [segment[3], segment[4]]), (("KL", "BJ"), [segment[2]])]:
        seg = one("INSERT INTO routes (site_a_id, site_b_id, geom) VALUES (:a, :b, NULL) RETURNING id",
                  a=site[sites_ab[0]], b=site[sites_ab[1]])
        for pos, sid in enumerate(segments_in, start=1):
            ins("INSERT INTO route_segments (route_id, segment_id, position) VALUES (:g, :s, :p)",
                g=seg, s=sid, p=pos)

    cust = [one("INSERT INTO customers (name, created_by) VALUES (:n, :u) RETURNING id", n=n, u=user["planner1"])
            for n in ("Meranti Telecom Sdn Bhd", "Cendana Networks Sdn Bhd", "Seroja Bank Berhad")]

    def reserve(
        customer: int, planner: str, segment_id: int, nums: list[int], approver: str | None, srf: str | None = None,
    ) -> None:
        res = one("INSERT INTO reservations (customer_id, planner_id, planned_date, srf_id) "
                  "VALUES (:c, :u, current_date + 30, :srf) RETURNING id", c=customer, u=user[planner], srf=srf)
        ins("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r, 'requested', :u)",
            r=res, u=user[planner])
        if approver:
            ins("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r, 'approved', :u)",
                r=res, u=user[approver])
        for num in nums:
            core_id = cores[segment_id][num]
            ins("INSERT INTO reservation_cores (reservation_id, core_id) VALUES (:r, :c)", r=res, c=core_id)
            ins("INSERT INTO core_holds (core_id, reservation_id) VALUES (:c, :r)", c=cores[segment_id][num], r=res)

    reserve(cust[0], "planner1", segment[0], [1, 2], "admin1", "SRF-DEV-001")
    reserve(cust[1], "planner2", segment[3], [1, 2], None, "SRF-DEV-002")

    # count-only reservation, as an Excel import makes it: 3 cores wanted on CJ-BJ, ports not assigned yet
    res = one("INSERT INTO reservations (customer_id, planner_id, imported, unassigned_cores, unassigned_segment_id) "
              "VALUES (:c, :u, true, 3, :s) RETURNING id", c=cust[2], u=user["planner1"], s=segment[1])
    for who, kind in (("planner1", "requested"), ("admin1", "approved")):
        ins("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r, :t, :u)",
            r=res, t=kind, u=user[who])


def main() -> None:
    with Session(engine) as db:
        if db.execute(text("SELECT count(*) FROM sites")).scalar_one():
            print("sites table is not empty; refusing to seed", file=sys.stderr)
            sys.exit(1)
        run(db)
        db.commit()
    print("dev seed inserted")


if __name__ == "__main__":
    main()
