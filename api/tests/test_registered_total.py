"""Edit segment: Registered cores cannot be more than Total cores. Only a write that touches a count is checked."""
import pytest
from sqlalchemy import text

from tests.test_admin_edits import post
from tests.test_reservations import build, one


@pytest.fixture
def w(db):
    return build(db)


def counts(db, segment):
    row = db.execute(text("SELECT verified_cores, cable_size FROM segments WHERE id = :s"), {"s": segment}).one()
    return tuple(row)


def test_registered_above_total_is_refused_and_nothing_changes(client, w, db):
    s = w["s1"]
    db.execute(text("UPDATE segments SET cable_size = 12 WHERE id = :s"), {"s": s})
    before = counts(db, s)
    refused = post(client, f"segments/{s}", verified_cores=13, remarks="x")
    assert refused.status_code == 422 and "cannot be more than Total cores (12)" in refused.text
    assert counts(db, s) == before


def test_lowering_total_below_registered_is_refused(client, w, db):
    s = w["s1"]
    registered = counts(db, s)[0]
    refused = post(client, f"segments/{s}", cable_size=registered - 1, remarks="x")
    assert refused.status_code == 422
    assert post(client, f"segments/{s}", cable_size=registered, remarks="x").status_code == 200


def test_both_counts_in_one_edit_are_checked_together(client, w, db):
    s = w["s1"]
    assert post(client, f"segments/{s}", verified_cores=20, cable_size=24, remarks="x").status_code == 200
    assert counts(db, s) == (20, 24)
    assert post(client, f"segments/{s}", verified_cores=30, cable_size=24, remarks="x").status_code == 422


def test_segment_already_above_total_can_still_edit_other_fields(client, w, db):
    s = w["s1"]
    db.execute(text("UPDATE segments SET verified_cores = 20, cable_size = 10 WHERE id = :s"), {"s": s})
    assert post(client, f"segments/{s}", distance_km=5, remarks="x").status_code == 200
    assert one(db, "SELECT count(*) FROM segments WHERE id = :s AND verified_cores > cable_size", s=s) == 1
