"""Admin marks Reserved cores In service and back: rules, stale, history."""
from sqlalchemy import text

from tests.test_reservations import H, act, book, build, event_types, old_reservation, one, review, status  # noqa: F401
from tests.test_reservations import w  # noqa: F401


def approved(client, w, cores):
    rid = book(client, w, cores).json()["id"]
    act(client, rid, "approve")
    return rid


def test_planner_blocked(client, w):
    rid = approved(client, w, [w["c1"][1]])
    for user in ("planner1", "planner2"):
        assert act(client, rid, "mark-in-service", user=user, cores=[w["c1"][1]]).status_code == 403
    actions = client.get(f"/api/reservations/{rid}", headers=H("planner1")).json()["actions"]
    assert "mark-in-service" not in actions


def test_only_reserved_cores_can_be_marked(client, w, db):
    pending = book(client, w, [w["c1"][1]]).json()["id"]  # Requested, not Reserved
    assert act(client, pending, "mark-in-service", cores=[w["c1"][1]]).status_code == 409
    rid = approved(client, w, [w["c1"][2]])
    assert act(client, rid, "mark-in-service", cores=[w["c1"][3]]).status_code == 422  # not held (Available)
    assert act(client, rid, "undo-in-service", cores=[w["c1"][2]]).status_code == 409  # not in service yet
    assert status(db, w["c1"][2]) == "Reserved"


def test_mark_several_undo_release_and_history(client, w, db):
    cores = [w["c1"][1], w["c1"][2], w["c1"][3]]
    rid = approved(client, w, cores)
    done = act(client, rid, "mark-in-service", cores=cores[:2], remarks="live on 1 Dec")
    assert done.status_code == 200
    assert [status(db, c) for c in cores] == ["In use", "In use", "Reserved"]
    assert [c["in_service"] for c in done.json()["cores"]] == [True, True, False]
    # release is blocked until set back; the Reserved core can still go
    assert act(client, rid, "release", cores=[cores[0]]).status_code == 409
    assert client.post(f"/api/reservations/{rid}/request-release", json={"cores": [cores[1]]},
                       headers=H("planner1")).status_code == 409
    assert act(client, rid, "release", cores=[cores[2]]).status_code == 200
    assert act(client, rid, "undo-in-service", cores=[cores[0]]).status_code == 200
    assert [status(db, c) for c in cores] == ["Reserved", "In use", "Available"]
    assert act(client, rid, "release", cores=[cores[0]]).status_code == 200
    history = client.get(f"/api/reservations/{rid}/history", headers=H("admin1")).json()
    marked = [e for e in history if e["type"] == "in_service"][0]
    assert (marked["user"], marked["remarks"], len(marked["cores"])) == ("admin1", "live on 1 Dec", 2)
    changes = [e["type"] for e in history if e["type"] in ("in_service", "service_undone")]
    assert changes == ["in_service", "service_undone"]


def test_in_service_cores_do_not_go_stale(client, w, db):
    rid = old_reservation(db, w, 4)
    for number in (1, 2):
        core = w["c1"][number]
        ids = {"r": rid, "c": core}
        db.execute(text("INSERT INTO reservation_cores (reservation_id, core_id) VALUES (:r,:c)"), ids)
        db.execute(text("INSERT INTO core_holds (core_id, reservation_id) VALUES (:c,:r)"), ids)
    assert review(client) == [("stale", rid)]
    assert act(client, rid, "mark-in-service", cores=[w["c1"][1]]).status_code == 200
    assert review(client) == [("stale", rid)]  # one core still Reserved: it can go stale
    assert act(client, rid, "mark-in-service", cores=[w["c1"][2]]).status_code == 200
    assert review(client) == []
    assert client.get("/api/bell", headers=H("admin1")).json()["needs_review"] == 0
    assert act(client, rid, "undo-in-service", cores=[w["c1"][2]]).status_code == 200
    assert review(client) == []  # the undo restarts the 3-month clock


def test_undone_core_goes_stale_three_months_after_the_undo(client, w, db):
    """Events are append-only, so the undo is inserted back-dated instead of moved."""
    recent, old = old_reservation(db, w, 4), old_reservation(db, w, 4)
    for rid, core, months in ((recent, w["c1"][1], 2), (old, w["c1"][2], 4)):
        ids = {"r": rid, "c": core, "m": months}
        db.execute(text("INSERT INTO reservation_cores (reservation_id, core_id) VALUES (:r,:c)"), ids)
        db.execute(text("INSERT INTO core_holds (core_id, reservation_id) VALUES (:c,:r)"), ids)
        db.execute(text("INSERT INTO reservation_events (reservation_id, type, user_id, created_at) VALUES "
                        "(:r, 'service_undone', (SELECT id FROM users WHERE username = 'admin1'), "
                        "now() - make_interval(months => :m))"), ids)
    assert review(client) == [("stale", old)]  # 2 months after the undo: fine; 4 months after: stale
