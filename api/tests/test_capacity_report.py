"""GET /api/capacity: count-only cores split pending vs approved, null region, null or zero distance."""

import pytest
from sqlalchemy import text

from app.inventory.capacity_report import route_group
from tests.test_map import one, segment, site
from tests.test_reservations import act, book, build, count_only as import_count_only

H = {"X-Dev-User": "planner1"}


@pytest.fixture
def planner(db):
    return one(db, "INSERT INTO users (username, display_name, role) VALUES ('planner1','p','planner') RETURNING id")


def count_only(db, planner, seg, cores, approved=False):
    customer = one(db, "INSERT INTO customers (name, created_by) VALUES (:n, :u) RETURNING id",
                   n=f"C{cores}{approved}", u=planner)
    reservation = one(db, "INSERT INTO reservations (customer_id, planner_id, unassigned_cores, unassigned_segment_id) "
                          "VALUES (:c, :u, :n, :s) RETURNING id", c=customer, u=planner, n=cores, s=seg)
    for kind in ("requested", "approved") if approved else ("requested",):
        db.execute(text("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r, :t, :u)"),
                   {"r": reservation, "t": kind, "u": planner})
    return customer


def by_id(body, seg):
    return next(s for s in body["segments"] if s["segment_id"] == seg)


def group(body, region, route_type="Trunk"):
    return next(g for g in body["cells"] if g["key"] == region and g["route_type"] == route_type)


def test_requires_sign_in(client):
    assert client.get("/api/capacity").status_code == 401


def test_count_only_cores_split_pending_and_approved(client, db, planner):
    seg = segment(db, site(db, "A"), site(db, "B"), 10, used=1)
    count_only(db, planner, seg, 3)
    count_only(db, planner, seg, 2, approved=True)
    body = client.get("/api/capacity", headers=H).json()
    row = by_id(body, seg)
    assert (row["available"], row["requested"], row["reserved"], row["in_use"]) == (4, 3, 2, 1)
    assert row["utilisation_pct"] == 60.0  # (3 + 2 + 1) / 10
    # what the Dashboard reads is untouched: the 5 count-only cores still sit in Available there
    listed = next(s for s in client.get("/api/segments", headers=H).json() if s["id"] == seg)
    assert listed["status_mix"] == {"Available": 9, "In use": 1}


def test_specific_cores_and_count_only_add_up(client, db, planner):
    seg = segment(db, site(db, "A"), site(db, "B"), 6)
    db.execute(text("UPDATE segments SET fiber_cut = true WHERE id = :s"), {"s": seg})
    count_only(db, planner, seg, 2, approved=True)
    body = client.get("/api/capacity", headers=H).json()
    row = by_id(body, seg)
    assert (row["available"], row["reserved"]) == (4, 2)
    assert row["fiber_cut"] is True
    assert group(body, "Central")["cut_segments"] == 1
    assert group(body, "Central")["utilisation_pct"] == 33.3  # a cut segment counts normally


def test_not_verified_segment_leaves_utilisation(client, db, planner):
    verified = segment(db, site(db, "A"), site(db, "B"), 10, used=5)
    unverified = segment(db, site(db, "C"), site(db, "D"), None)
    body = client.get("/api/capacity", headers=H).json()
    assert by_id(body, unverified)["utilisation_pct"] is None
    assert by_id(body, unverified)["verified_cores"] == 0
    central = group(body, "Central")
    assert (central["segments"], central["not_verified_segments"]) == (2, 1)
    assert (central["verified_cores"], central["utilisation_pct"]) == (10, 50.0)
    assert by_id(body, verified)["utilisation_pct"] == 50.0


def test_null_region_is_in_no_cell(client, db, planner):
    seg = segment(db, site(db, "A"), site(db, "B"), 4, used=1)
    db.execute(text("UPDATE segments SET region = NULL WHERE id = :s"), {"s": seg})
    body = client.get("/api/capacity", headers=H).json()
    assert len(body["cells"]) == 16  # 4 regions x 4 route types, empty ones too
    assert sum(g["in_use"] for g in body["cells"]) == 0  # a segment with no region is in no donut cell
    assert by_id(body, seg)["region"] is None


def measure(db, seg, loss):
    db.execute(text("INSERT INTO measurements (segment_id, loss_db) VALUES (:s, :l)"), {"s": seg, "l": loss})


def test_loss_per_km_skips_null_and_zero_distance(client, db, planner):
    a = segment(db, site(db, "A"), site(db, "B"), 4)
    b = segment(db, site(db, "C"), site(db, "D"), 4)
    no_distance = segment(db, site(db, "E"), site(db, "F"), 4)
    zero = segment(db, site(db, "G"), site(db, "H"), 4)
    unmeasured = segment(db, site(db, "I"), site(db, "J"), 4)  # distance but no reading
    db.execute(text("UPDATE segments SET distance_km = 10 WHERE id = :s"), {"s": a})
    db.execute(text("UPDATE segments SET distance_km = 30 WHERE id = :s"), {"s": b})
    db.execute(text("UPDATE segments SET distance_km = NULL WHERE id = :s"), {"s": no_distance})
    db.execute(text("UPDATE segments SET distance_km = 0 WHERE id = :s"), {"s": zero})
    for seg, loss in ((a, 4), (b, 8), (no_distance, 50), (zero, 50)):
        measure(db, seg, loss)
    body = client.get("/api/capacity", headers=H).json()
    central = group(body, "Central")
    assert central["loss_segments"] == 2
    assert central["loss_per_km"] == 0.3  # (4 + 8) dB / (10 + 30) km
    assert by_id(body, a)["distance_km"] == 10.0  # numbers, not strings
    assert by_id(body, a)["latest_db"] == 4.0
    assert by_id(body, no_distance)["distance_km"] is None
    assert by_id(body, unmeasured)["latest_db"] is None


def test_loss_per_km_is_none_without_usable_rows(client, db, planner):
    seg = segment(db, site(db, "A"), site(db, "B"), 4)
    db.execute(text("UPDATE segments SET distance_km = 0 WHERE id = :s"), {"s": seg})
    measure(db, seg, 5)
    central = group(client.get("/api/capacity", headers=H).json(), "Central")
    assert (central["loss_per_km"], central["loss_segments"]) == (None, 0)


def test_route_type_groups_use_derived_type(client, db, planner):
    dc, other = site(db, "DC1", kind="data_center"), site(db, "S1")
    segment(db, dc, other, 4, used=2)  # data centre to a plain site = Metro
    segment(db, site(db, "S2"), site(db, "S3"), 4)  # Trunk
    body = client.get("/api/capacity", headers=H).json()
    assert {g["route_type"] for g in body["cells"]} == {"Trunk", "Metro", "DC-DC", "DC-TOC"}
    assert group(body, "Central", "Metro")["in_use"] == 2
    assert group(body, "Central")["segments"] == 1
    assert group(body, "Central", "DC-DC")["utilisation_pct"] is None


def test_loss_is_mean_of_each_cores_latest_reading(client, db, planner):
    seg = segment(db, site(db, "A"), site(db, "B"), 4)
    db.execute(text("UPDATE segments SET distance_km = 10 WHERE id = :s"), {"s": seg})
    core1, core2 = (db.execute(text("SELECT id FROM cores WHERE segment_id = :s AND number = :n"),
                               {"s": seg, "n": n}).scalar_one() for n in (1, 2))
    for core, day, loss in ((core1, "2026-01-01", 9), (core1, "2026-02-01", 2), (core2, "2026-01-15", 4)):
        db.execute(text("INSERT INTO measurements (segment_id, core_id, loss_db, tested_on) "
                        "VALUES (:s, :c, :l, :d)"), {"s": seg, "c": core, "l": loss, "d": day})
    body = client.get("/api/capacity", headers=H).json()
    assert by_id(body, seg)["latest_db"] == 3.0  # (2 + 4) / 2: core 1's older 9 is ignored
    assert group(body, "Central")["loss_per_km"] == 0.3  # 3 dB / 10 km


def test_segment_customer_ids(client, db, planner):
    seg = segment(db, site(db, "A"), site(db, "B"), 6)
    other = segment(db, site(db, "C"), site(db, "D"), 6)
    first = count_only(db, planner, seg, 1)
    second = count_only(db, planner, seg, 2, approved=True)
    body = client.get("/api/capacity", headers=H).json()
    assert by_id(body, seg)["customer_ids"] == sorted([first, second])
    assert by_id(body, other)["customer_ids"] == []


def test_route_group_is_the_single_swap_point():
    assert route_group({"route_type": "Metro"}) == "Metro"


# ---- customer hotspots: cores per customer per region ----

def hotspots(client):
    return client.get("/api/capacity/customers", headers=H).json()


def row_of(body, name):
    return next(r for r in body["rows"] if r["name"] == name)


def cell(body, name, region):
    return row_of(body, name)["counts"][body["regions"].index(region)]


@pytest.fixture
def w(db):
    world = build(db)
    db.execute(text("UPDATE segments SET region = 'North' WHERE id = :s"), {"s": world["s1"]})
    db.execute(text("UPDATE segments SET region = 'South' WHERE id = :s"), {"s": world["s2"]})
    return world


def test_hotspots_require_sign_in(client):
    assert client.get("/api/capacity/customers").status_code == 401


def test_hotspots_empty(client, db, w):
    body = hotspots(client)
    assert body["regions"] == ["North", "Central", "South", "East Coast"]
    assert body["rows"] == []
    assert body["totals"] == {"counts": [0, 0, 0, 0], "total": 0}


def test_requested_reserved_and_in_use_all_count(client, db, w):
    requested = book(client, w, [w["c1"][1]]).json()["id"]  # stays Requested
    reserved = book(client, w, [w["c1"][2], w["c1"][3]]).json()["id"]
    act(client, reserved, "approve")
    db.execute(text("UPDATE cores SET in_use = true WHERE id = :c"), {"c": w["c1"][2]})
    assert requested
    assert cell(hotspots(client), "Acme", "North") == 3


def test_count_only_pending_and_approved(client, db, w):
    import_count_only(db, w, 3)  # approved, Beta on s2 (South)
    pending = db.execute(text(
        "INSERT INTO reservations (customer_id, planner_id, unassigned_cores, unassigned_segment_id) "
        "VALUES (:c, :u, 2, :s) RETURNING id"), {"c": w["cust2"], "u": w["planner1"], "s": w["s2"]}).scalar_one()
    db.execute(text("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r,'requested',:u)"),
               {"r": pending, "u": w["planner1"]})
    assert cell(hotspots(client), "Beta", "South") == 5


def test_corrected_customer_gets_the_cores(client, db, w):
    rid = book(client, w, [w["c1"][1], w["c1"][2]]).json()["id"]
    act(client, rid, "approve")
    assert act(client, rid, "correct", customer_id=w["cust2"]).status_code == 200
    body = hotspots(client)
    assert [r["name"] for r in body["rows"]] == ["Beta"]
    assert cell(body, "Beta", "North") == 2


def test_null_region_group(client, db, w):
    db.execute(text("UPDATE segments SET region = NULL WHERE id = :s"), {"s": w["s1"]})
    book(client, w, [w["c1"][1]])
    body = hotspots(client)
    assert body["regions"][-1] is None
    assert cell(body, "Acme", None) == 1


def test_reservation_across_segments_counts_each_core_segment(client, db, w):
    rid = book(client, w, [w["c1"][1], w["c1"][2], w["c2"][1], w["c2"][2]]).json()["id"]
    assert rid
    body = hotspots(client)
    acme = row_of(body, "Acme")
    assert (cell(body, "Acme", "North"), cell(body, "Acme", "South"), acme["total"]) == (2, 2, 4)


def test_rows_sorted_by_total_with_row_and_column_totals(client, db, w):
    book(client, w, [w["c1"][1]])  # Acme: 1 North
    import_count_only(db, w, 3)  # Beta: 3 South
    book(client, w, [w["c2"][1]])  # Acme: 1 South
    body = hotspots(client)
    assert [(r["name"], r["total"]) for r in body["rows"]] == [("Acme", 2), ("Beta", 3)]
    assert body["totals"] == {"counts": [1, 0, 4, 0], "total": 5}
