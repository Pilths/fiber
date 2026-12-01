import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError


def one(db, sql, **p):
    return db.execute(text(sql), p).scalar_one()


@pytest.fixture
def ids(db):
    """A user, three sites, a segment, a core and a reservation."""
    u = one(db, "INSERT INTO users (username, display_name, role) VALUES ('u','U','admin') RETURNING id")
    a, b, _c = (one(db, "INSERT INTO sites (name, kind) VALUES (:n,'site') RETURNING id", n=n) for n in "ABC")
    segment = one(db, "INSERT INTO segments (site_a_id, site_b_id) VALUES (:a,:b) RETURNING id", a=a, b=b)
    core = one(db, "INSERT INTO cores (segment_id, number) VALUES (:s,1) RETURNING id", s=segment)
    cust = one(db, "INSERT INTO customers (name) VALUES ('X') RETURNING id")
    res = one(db, "INSERT INTO reservations (customer_id, planner_id) VALUES (:c,:u) RETURNING id", c=cust, u=u)
    return {"user": u, "a": a, "b": b, "segment": segment, "core": core, "res": res}


@pytest.mark.parametrize("table", ["reservation_events", "measurements", "data_edits"])
@pytest.mark.parametrize("op", ["UPDATE {t} SET created_at = now()", "DELETE FROM {t}"])
def test_append_only(db, ids, table, op):
    i = ids
    db.execute(
        text(
            {
                "reservation_events": "INSERT INTO reservation_events (reservation_id, type, user_id) "
                "VALUES (:res,'requested',:user)",
                "measurements": "INSERT INTO measurements (segment_id, loss_db) VALUES (:segment, 1.5)",
                "data_edits": "INSERT INTO data_edits (entity, entity_id, field, remarks, user_id) "
                "VALUES ('core',1,'f','r',:user)",
            }[table]
        ),
        i,
    )
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(op.format(t=table)))


def release_event(db, i):
    return one(db, "INSERT INTO reservation_events (reservation_id, type, user_id) "
                   "VALUES (:res,'release_requested',:user) RETURNING id", **i)


@pytest.mark.parametrize("table, col", [("reservations", "created_at"), ("reservation_cores", "core_id"),
                                        ("release_cores", "core_id")])
@pytest.mark.parametrize("op", ["UPDATE {t} SET {c} = {c}", "DELETE FROM {t}"])
def test_append_only_reservation_tables(db, ids, table, col, op):
    db.execute(text("INSERT INTO reservation_cores (reservation_id, core_id) VALUES (:res,:core)"), ids)
    db.execute(text("INSERT INTO release_cores (event_id, core_id) VALUES (:ev,:core)"),
               {**ids, "ev": release_event(db, ids)})
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text(op.format(t=table, c=col)))


def correction(db, i, kind, **p):
    db.execute(text("INSERT INTO reservation_events "
                    "(reservation_id, type, user_id, remarks, customer_id, planned_date) "
                    "VALUES (:res,:k,:user,:remarks,:customer_id,:planned_date)"),
               {**i, "k": kind, "remarks": None, "customer_id": None, "planned_date": None, **p})


def test_customer_on_non_corrected_fails(db, ids):
    cust = one(db, "SELECT id FROM customers")
    with pytest.raises(IntegrityError):
        correction(db, ids, "approved", customer_id=cust)


def test_corrected_without_change_fails(db, ids):
    with pytest.raises(IntegrityError):
        correction(db, ids, "corrected", remarks="typo")


def test_corrected_without_remarks_is_fine(db, ids):
    correction(db, ids, "corrected", planned_date="2026-12-01")


def test_corrected_inserts(db, ids):
    correction(db, ids, "corrected", remarks="moved", planned_date="2026-12-01")


def test_duplicate_release_core_fails(db, ids):
    sql = "INSERT INTO release_cores (event_id, core_id) VALUES (:ev,:core)"
    p = {**ids, "ev": release_event(db, ids)}
    db.execute(text(sql), p)
    with pytest.raises(IntegrityError):
        db.execute(text(sql), p)


def test_routes_share_end_sites(db, ids):
    sql = "INSERT INTO routes (site_a_id, site_b_id) VALUES (:x,:y)"
    db.execute(text(sql), {"x": ids["a"], "y": ids["b"]})
    db.execute(text(sql), {"x": ids["a"], "y": ids["b"]})
    db.execute(text(sql), {"x": ids["b"], "y": ids["a"]})


def test_measurement_method_and_team(db, ids):
    db.execute(text("INSERT INTO measurements (segment_id, loss_db, test_method, field_team) "
                    "VALUES (:segment, 1.5, 'OTDR', 'Team A')"), ids)


def test_second_hold_fails(db, ids):
    sql = "INSERT INTO core_holds (core_id, reservation_id) VALUES (:core, :res)"
    db.execute(text(sql), ids)
    with pytest.raises(IntegrityError):
        db.execute(text(sql), ids)


def test_reversed_segment_fails(db, ids):
    with pytest.raises(IntegrityError):
        db.execute(text("INSERT INTO segments (site_a_id, site_b_id) VALUES (:b,:a)"), ids)


def test_data_edit_without_remarks_is_fine(db, ids):
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, user_id) "
                    "VALUES ('core',1,'status',:user)"), ids)


APPEND_ONLY_TABLES = {"assign_cores", "data_edits", "measurements", "release_cores", "reservation_cores",
                      "reservation_events", "reservations", "service_cores"}


def test_append_only_triggers_exist_on_every_insert_only_table(db):
    rows = db.execute(text(
        "SELECT c.relname FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid "
        "WHERE NOT t.tgisinternal AND t.tgname LIKE '%\\_append\\_only'"
    )).scalars().all()
    assert set(rows) == APPEND_ONLY_TABLES


def status(db, core):
    return one(db, "SELECT status FROM core_status_v WHERE core_id = :c", c=core)


def event(db, i, kind):
    db.execute(text("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:res,:k,:user)"),
               {**i, "k": kind})


def edit(db, i, value):
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, new_value, remarks, user_id) "
                    "VALUES ('core',:core,'status',:v,'r',:user)"), {**i, "v": value})


def test_status_flow(db, ids):
    assert status(db, ids["core"]) == "Available"
    db.execute(text("INSERT INTO core_holds (core_id, reservation_id) VALUES (:core, :res)"), ids)
    event(db, ids, "requested")
    assert status(db, ids["core"]) == "Requested"
    event(db, ids, "approved")
    assert status(db, ids["core"]) == "Reserved"
    db.execute(text("UPDATE cores SET in_use = true WHERE id = :core"), ids)
    assert status(db, ids["core"]) == "In use"
    edit(db, ids, "Faulty")  # an old per-core status edit is history only: it drives no status
    assert status(db, ids["core"]) == "In use"
    db.execute(text("UPDATE cores SET in_use = false WHERE id = :core"), ids)
    db.execute(text("DELETE FROM core_holds"))
    assert status(db, ids["core"]) == "Available"
