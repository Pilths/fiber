"""events_v: one history shape over reservation_events and data_edits."""
from sqlalchemy import text

from tests.test_reservations import act, book, build, one  # noqa: F401
from tests.test_reservations import w  # noqa: F401


def rows(db, entity_type, entity_id):
    sql = ("SELECT source, action, actor, remark, before, after FROM events_v "
           "WHERE entity_type = :t AND entity_id = :i ORDER BY at, source_id")
    return db.execute(text(sql), {"t": entity_type, "i": entity_id}).mappings().all()


def test_reservation_events_show_actor_cores_and_correction(client, w, db):
    core = w["c1"][1]
    rid = book(client, w, [core]).json()["id"]
    act(client, rid, "approve")
    act(client, rid, "mark-in-service", cores=[core], remarks="live")
    act(client, rid, "correct", planned_date="2026-12-31")
    found = rows(db, "reservation", rid)
    assert [r["action"] for r in found] == ["requested", "approved", "in_service", "corrected"]
    assert found[2]["remark"] == "live"
    assert found[2]["after"]["cores"][0]["core_id"] == core
    assert found[3]["after"] == {"planned_date": "2026-12-31"}
    assert all(r["source"] == "reservation_event" and r["before"] is None and r["actor"] for r in found)


def test_data_edits_get_an_action_and_before_after(db, w):
    core = w["c1"][1]
    admin = w["admin1"]
    for field, old, new in (("port_a", None, "ODF1-P1"), ("port_b", "ODF1-P2", "ODF1-P3")):
        db.execute(text("INSERT INTO data_edits (entity, entity_id, field, old_value, new_value, remarks, user_id) "
                        "VALUES ('core', :i, :f, :o, :n, 'swap', :u)"),
                   {"i": core, "f": field, "o": old, "n": new, "u": admin})
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, new_value, user_id) "
                    "VALUES ('site', :i, 'created', 'X', :u)"), {"i": core, "u": admin})
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, old_value, new_value, user_id) "
                    "VALUES ('segment', :i, 'distance_km', '1', '2', :u)"), {"i": core, "u": admin})
    ports = rows(db, "core", core)
    assert [(r["action"], r["before"], r["after"], r["remark"]) for r in ports] == [
        ("port_changed", None, "ODF1-P1", "swap"), ("port_changed", "ODF1-P2", "ODF1-P3", "swap")]
    assert rows(db, "site", core)[0]["action"] == "created"
    assert rows(db, "segment", core)[0]["action"] == "distance_km_changed"


def test_source_and_source_id_are_unique(db):
    dupes = db.execute(text("SELECT count(*) FROM (SELECT source, source_id FROM events_v "
                            "GROUP BY 1, 2 HAVING count(*) > 1) x")).scalar_one()
    assert dupes == 0
