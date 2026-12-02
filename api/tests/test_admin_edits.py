"""Session 8 backend: core status edit, segment and site edits, history (TEST-011, TEST-021)."""
import pytest
import test_reservation_upload as tru
import test_site_master as tsm
from sqlalchemy import text
from test_auth import mkuser
from test_reservations import H, act, book, build, one
from test_reservations import count_only as tru_count_only


@pytest.fixture
def w(db):
    return build(db)


def post(client, path, user="admin1", **body):
    return client.post(f"/api/admin/{path}", json=body, headers=H(user))


def edits(db, entity, eid):
    return [
        tuple(r)
        for r in db.execute(
            text(
                "SELECT field, old_value, new_value, remarks FROM data_edits WHERE entity = :e AND entity_id = :i "
                "ORDER BY id"
            ),
            {"e": entity, "i": eid},
        )
    ]


def core_status(db, cid):
    return one(db, "SELECT status FROM core_status_v WHERE core_id = :c", c=cid)


def approved(client, w, cores, user="planner1"):
    rid = book(client, w, cores, user=user).json()["id"]
    assert act(client, rid, "approve").status_code == 200
    return rid


# ---------- core status endpoint is gone (a fibre cut is segment-level) ----------

def test_core_status_endpoint_is_gone(client, w, db):
    c = w["c1"][1]
    assert post(client, f"cores/{c}/status", status="Available", remarks="x").status_code in (404, 405)
    assert not edits(db, "core", c)


def test_011_distance_edit_changes_calculated_loss(client, w):
    s = w["s1"]
    assert post(client, f"segments/{s}", distance_km="10", remarks="from the file").status_code == 200
    calc = lambda: client.get(f"/api/loss/segments/{s}", headers=H("planner1")).json()["calculated_db"]
    first = float(calc())
    assert first == pytest.approx(3.75)
    assert post(client, f"segments/{s}", distance_km="20", remarks="resurveyed").status_code == 200
    assert float(calc()) == pytest.approx(6.5)


# ---------- segment edits (TASK-047) ----------

def test_segment_edit_each_field_own_row_and_noop(client, w, db):
    s = w["s1"]
    r = post(client, f"segments/{s}", remarks="survey", region="north", cable_size=96, distance_km="4.5")
    assert r.status_code == 200 and sorted(r.json()["changed"]) == ["cable_size", "distance_km", "region"]
    assert {e[0]: e[2:] for e in edits(db, "segment", s)} == {
        "region": ("North", "survey"), "cable_size": ("96", "survey"), "distance_km": ("4.5", "survey")}
    assert one(db, "SELECT cable_size FROM segments WHERE id = :s", s=s) == 96
    assert len(r.json()["history"]) == 3
    n = len(edits(db, "segment", s))
    assert post(client, f"segments/{s}", remarks="same", distance_km="4.500").status_code == 400
    assert post(client, f"segments/{s}", remarks="x").status_code == 400
    assert len(edits(db, "segment", s)) == n
    assert post(client, f"segments/{s}", remarks="x", region="Atlantis").status_code == 422
    assert post(client, f"segments/{s}", remarks="x", distance_km="-1").status_code == 422
    assert post(client, "segments/999999", remarks="x", cable_size=1).status_code == 404


def test_survey_raise_adds_portless_cores(client, w, db):
    s = w["s2"]  # 4 cores
    assert post(client, f"segments/{s}", survey_cores=7, remarks="resurvey").status_code == 200
    rows = db.execute(text("SELECT number, port_a_id FROM cores WHERE segment_id = :s ORDER BY number"), {"s": s}).all()
    assert [r[0] for r in rows] == list(range(1, 8)) and all(r[1] is None for r in rows)
    assert edits(db, "segment", s) == [("survey_cores", "4", "7", "resurvey")]
    assert (
        one(
            db,
            "SELECT count(*) FROM cores c JOIN core_status_v v ON v.core_id = c.id "
            "WHERE c.segment_id = :s AND v.status = 'Available'",
            s=s,
        )
        == 7
    )


def test_survey_lower_blocked_by_held_or_history_allowed_when_free(client, w, db):
    s = w["s1"]  # 6 cores
    rid = approved(client, w, [w["c1"][6]])
    r = post(client, f"segments/{s}", survey_cores=5, remarks="resurvey")
    assert r.status_code == 409 and r.json()["detail"]["blocking_core_numbers"] == [6]
    assert one(db, "SELECT count(*) FROM cores WHERE segment_id = :s", s=s) == 6 and not edits(db, "segment", s)
    assert act(client, rid, "release", cores=[w["c1"][6]]).status_code == 200
    # released, but the reservation history keeps the core: still blocked
    assert post(client, f"segments/{s}", survey_cores=5, remarks="resurvey").status_code == 409
    # cores 4 and 5 are free and untouched: lowering to 5 is blocked only by 6, lowering is by highest numbers
    s2 = w["s2"]
    assert post(client, f"segments/{s2}", survey_cores=2, remarks="resurvey").status_code == 200
    assert one(db, "SELECT count(*) FROM cores WHERE segment_id = :s", s=s2) == 4  # rows stay, nothing is deleted
    assert edits(db, "segment", s2) == [("survey_cores", "4", "2", "resurvey")]
    # an old core status edit (history) blocks too
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, new_value, remarks, user_id) "
                    "VALUES ('core', :c, 'status', 'Faulty', 'old', :u)"), {"c": w["c1"][3], "u": w["admin1"]})
    blocked = post(client, f"segments/{s}", survey_cores=2, remarks="r")
    assert blocked.json()["detail"]["blocking_core_numbers"] == [3, 6]


def test_survey_lower_blocked_by_count_only_reservation(client, w, db):
    from test_reservations import count_only
    count_only(db, w, 3, segment="s2")  # 4 surveyed, 3 reserved by count
    assert post(client, f"segments/{w['s2']}", survey_cores=2, remarks="x").status_code == 409
    assert post(client, f"segments/{w['s2']}", survey_cores=3, remarks="x").status_code == 200


def test_not_surveyed_segment_bookable_after_count(client, w, db):
    s3 = w["s3"]
    assert book(client, w, [w["c3"]]).status_code == 409
    assert post(client, f"segments/{s3}", survey_cores=3, remarks="onsite survey").status_code == 200
    assert edits(db, "segment", s3) == [("survey_cores", None, "3", "onsite survey")]
    assert one(db, "SELECT count(*) FROM cores WHERE segment_id = :s", s=s3) == 3
    assert book(client, w, [w["c3"]]).status_code == 200


def test_segment_sites_change_rules(client, w, db):
    s1, s2 = w["s1"], w["s2"]
    a, b, c, _d = (one(db, "SELECT id FROM sites WHERE name = :n", n=n) for n in "ABCD")
    e = one(db, "INSERT INTO sites (name, kind) VALUES ('E','site') RETURNING id")
    assert post(client, f"segments/{s1}", site_b_id=a, remarks="x").status_code == 422  # same site
    assert post(client, f"segments/{s1}", site_b_id=99999, remarks="x").status_code == 422  # unknown
    assert post(client, f"segments/{s1}", site_a_id=b, site_b_id=c, remarks="x").status_code == 409  # B-C is segment s2
    assert post(client, f"segments/{s1}", site_a_id=c, site_b_id=b, remarks="x").status_code == 409  # either order
    r = post(client, f"segments/{s1}", site_b_id=e, remarks="re-routed")
    assert r.status_code == 200 and r.json()["changed"] == ["site_b_id"]
    assert edits(db, "segment", s1) == [("site_b_id", str(b), str(e), "re-routed")]
    # same pair, swapped
    assert post(client, f"segments/{s1}", site_a_id=e, site_b_id=a, remarks="swap").status_code == 200
    # an active hold blocks
    rid = approved(client, w, [w["c2"][1]])
    f = one(db, "INSERT INTO sites (name, kind) VALUES ('F','site') RETURNING id")
    assert post(client, f"segments/{s2}", site_a_id=f, remarks="x").status_code == 409
    assert act(client, rid, "release", cores=[w["c2"][1]]).status_code == 200
    assert post(client, f"segments/{s2}", site_a_id=f, remarks="x").status_code == 200


# ---------- site edits ----------

def test_site_edit(client, w, db):
    a = one(db, "SELECT id FROM sites WHERE name = 'A'")
    r = post(client, f"sites/{a}", lat=3.2, lon=101.7, region="north", name="  Alpha  ", remarks="moved")
    assert r.status_code == 200 and sorted(r.json()["changed"]) == ["location", "name", "region"]
    got = {e[0]: e[1:] for e in edits(db, "site", a)}
    assert got["name"] == ("A", "Alpha", "moved")
    assert got["location"] == (None, "3.2,101.7", "moved")
    assert got["region"] == (None, "North", "moved")
    g = client.get(f"/api/admin/sites/{a}", headers=H("admin1")).json()
    assert (g["name"], g["lat"], g["lon"], g["region"]) == ("Alpha", 3.2, 101.7, "North") and len(g["history"]) == 3
    r = post(client, f"sites/{a}", lat=3.3, remarks="nudge")
    assert r.json()["changed"] == ["location"]
    assert edits(db, "site", a)[-1] == ("location", "3.2,101.7", "3.3,101.7", "nudge")
    assert post(client, f"sites/{a}", lat=3.3, remarks="same").status_code == 400
    assert post(client, f"sites/{a}", name="B", remarks="x").status_code == 409
    assert post(client, f"sites/{a}", lat=0, lon=0, remarks="x").status_code == 422
    assert post(client, f"sites/{a}", lat=101.7, lon=3.2, remarks="x").status_code == 422  # swapped
    assert post(client, f"sites/{a}", region="Atlantis", remarks="x").status_code == 422
    assert post(client, f"sites/{a}", name=" ", remarks="x").status_code == 422
    assert post(client, f"sites/{a}", active=False, remarks="x").status_code == 409  # used by segment s1
    e = one(db, "INSERT INTO sites (name, kind) VALUES ('E','site') RETURNING id")
    assert post(client, f"sites/{e}", active=False, remarks="closed").status_code == 200
    assert edits(db, "site", e) == [("active", "true", "false", "closed")]
    assert [q["name"] for q in client.get("/api/admin/sites", params={"q": "alph"}, headers=H("admin1")).json()] == [
        "Alpha"
    ]


def test_planner_gets_403_on_every_admin_edit_endpoint(client, w, db):
    a = one(db, "SELECT id FROM sites WHERE name = 'A'")
    for path, body in [
        (f"segments/{w['s1']}", {"cable_size": 96, "remarks": "x"}),
        (f"sites/{a}", {"name": "Z", "remarks": "x"}),
    ]:
        assert post(client, path, user="planner1", **body).status_code == 403
    for path in ("history?entity=core&id=1", f"segments/{w['s1']}", f"sites/{a}", "sites?q=A"):
        assert client.get(f"/api/admin/{path}", headers=H("planner1")).status_code == 403
    assert db.execute(text("SELECT count(*) FROM data_edits")).scalar_one() == 0


def test_history_endpoint_newest_first_with_user_and_remarks(client, w, db):
    s = w["s1"]
    for i, (f, v) in enumerate([("cable_size", 96), ("cable_size", 48)]):
        post(client, f"segments/{s}", **{f: v}, remarks=f"edit {i}")
    rows = client.get("/api/admin/history", params={"entity": "segment", "id": s}, headers=H("admin1")).json()
    assert [r["remarks"] for r in rows] == ["edit 1", "edit 0"]  # same time: newest id first
    assert rows[0]["field"] == "cable_size" and (rows[0]["old_value"], rows[0]["new_value"]) == ("96", "48")
    assert rows[0]["user"] == "admin1" and rows[0]["user_id"] == w["admin1"] and rows[0]["at"]
    assert client.get("/api/admin/history", params={"entity": "bogus", "id": s}, headers=H("admin1")).status_code == 422


# ---------- reservation and core history (TASK-077, TEST-021) ----------

def test_021_reservation_history_in_order(client, w, db):
    c1, c2, c3 = w["c1"][1], w["c1"][2], w["c1"][3]
    rid = book(client, w, [c1, c2, c3]).json()["id"]
    act(client, rid, "approve")
    client.post(f"/api/reservations/{rid}/request-release", json={"cores": [c3]}, headers=H("planner1"))
    act(client, rid, "decline-release", remarks="still needed")
    act(client, rid, "correct", remarks="typo", planned_date="2026-12-01")
    act(client, rid, "release", cores=[c1])
    h = client.get(f"/api/reservations/{rid}/history", headers=H("planner1")).json()
    assert [e["type"] for e in h] == [
        "requested",
        "approved",
        "release_requested",
        "release_declined",
        "corrected",
        "released",
    ]
    nums = lambda e: [c["number"] for c in e["cores"]]
    assert nums(h[0]) == [1, 2, 3] and nums(h[1]) == [] and nums(h[2]) == [3] and nums(h[5]) == [1]
    assert [e["user"] for e in h] == ["planner1", "admin1", "planner1", "admin1", "admin1", "admin1"]
    assert h[3]["remarks"] == "still needed" and h[4]["remarks"] == "typo" and h[4]["planned_date"] == "2026-12-01"
    assert all(e["at"] for e in h) and all(e["reservation_id"] == rid for e in h)
    assert h[0]["unassigned_change"] is None


def test_021_assigned_event_and_unassigned_counts(client, w, db):
    from test_reservations import count_only
    rid = count_only(db, w, 3, segment="s2")
    assert act(client, rid, "assign", cores=[w["c2"][1], w["c2"][2]]).status_code == 200
    h = client.get(f"/api/reservations/{rid}/history", headers=H("planner1")).json()
    assert [(e["type"], e["unassigned_change"], [c["number"] for c in e["cores"]]) for e in h] == [
        ("requested", 3, []), ("approved", None, []), ("assigned", -2, [1, 2])]


def test_021_planner_sees_only_own_reservation_history(client, w):
    rid = book(client, w, [w["c1"][1]]).json()["id"]
    assert client.get(f"/api/reservations/{rid}/history", headers=H("planner2")).status_code == 403
    assert client.get(f"/api/reservations/{rid}/history", headers=H("planner1")).status_code == 200
    assert client.get(f"/api/reservations/{rid}/history", headers=H("admin2")).status_code == 200
    assert client.get("/api/reservations/99999/history", headers=H("admin1")).status_code == 404


def test_core_history_events_edits_and_visibility(client, w, db):
    c1, c2 = w["c1"][1], w["c1"][2]
    rid = approved(client, w, [c1, c2])
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, old_value, new_value, remarks, user_id) "
                    "VALUES ('core', :c, 'status', 'Reserved', 'Faulty', 'cut', :u)"), {"c": c1, "u": w["admin1"]})
    act(client, rid, "release", cores=[c2])
    h = client.get(f"/api/cores/{c1}/history", headers=H("planner1")).json()
    assert {(i["kind"], i["type"]) for i in h} == {
        ("reservation_event", "requested"),
        ("reservation_event", "approved"),
        ("data_edit", "status"),
    }  # the release of core 2 is not about core 1
    edit = next(i for i in h if i["kind"] == "data_edit")
    assert (edit["old_value"], edit["new_value"], edit["remarks"], edit["user"]) == (
        "Reserved",
        "Faulty",
        "cut",
        "admin1",
    )
    h2 = client.get(f"/api/cores/{c2}/history", headers=H("admin1")).json()
    assert "released" in [i["type"] for i in h2]
    # another planner sees no reservation events, only the status edits
    other = client.get(f"/api/cores/{c1}/history", headers=H("planner2")).json()
    assert [(i["kind"], i["type"]) for i in other] == [("data_edit", "status")]
    assert client.get("/api/cores/99999/history", headers=H("planner1")).status_code == 404


# ---------- dashboard edits are protected from uploads ----------

def test_dashboard_site_edit_marks_site_master_field_protected(client, db):
    mkuser(db, "boss", "admin")
    tsm.seed_sites(db, ["AAAA"])
    sid = one(db, "SELECT id FROM sites WHERE name = 'AAAA'")
    r = client.post(
        f"/api/admin/sites/{sid}",
        json={"lat": 3.5, "lon": 101.9, "region": "North", "remarks": "surveyed"},
        headers=tru.ADMIN,
    )
    assert r.status_code == 200
    up = client.post(
        f"{tsm.URL}/uploads",
        headers=tru.ADMIN,
        files={
            "file": ("sm.xlsx", tsm.workbook([tsm.site("AAAA", 3.1, 101.6, "South")], None), "application/octet-stream")
        },
    )
    uid = up.json()["upload_id"]
    items = client.get(
        f"{tsm.URL}/uploads/{uid}/rows", params={"sheet": "sites", "group": "changed"}, headers=tru.ADMIN
    ).json()["items"]
    ch = {c["field"]: c for c in items[0]["changes"]}
    assert items[0]["edited_in_dashboard"]
    assert ch["location"]["protected"] and ch["location"]["note"] == "edited in dashboard, file differs"
    assert "region" not in ch  # Site Location has no region: an upload never compares or changes it
    done = client.post(f"{tsm.URL}/uploads/{uid}/apply", json={}, headers=tru.ADMIN)
    assert done.status_code == 200
    assert one(db, "SELECT ST_Y(geom) FROM sites WHERE id = :i", i=sid) == pytest.approx(3.5)
    assert one(db, "SELECT details->>'region' FROM sites WHERE id = :i", i=sid) == "North"


@pytest.mark.skip(reason="step C removes segment fields from the reservation upload")
def test_dashboard_segment_edit_marks_reservation_upload_field_protected(client, db):
    mkuser(db, "boss", "admin")
    mkuser(db, "plan", "planner")
    for n in ("AABB", "BBCC"):
        db.execute(text("INSERT INTO sites (name, kind) VALUES (:n, 'site')"), {"n": n})
    tru.run(client, tru.row())
    sid = one(db, "SELECT id FROM segments")
    for body in (
        {"distance_km": "9", "remarks": "re-measured"},
        {"survey_cores": 6, "remarks": "resurvey"},
        {"region": "South", "remarks": "moved"},
    ):
        assert client.post(f"/api/admin/segments/{sid}", json=body, headers=tru.ADMIN).status_code == 200
    j = tru.up(client, tru.workbook(tru.row(km=5, survey=4, region="Central"))).json()
    ch = tru.rows_of(client, j["upload_id"], "changed")[0]["data"]
    by = {c["field"]: c for c in ch["changes"]}
    assert set(by) == {"distance_km", "survey_cores", "region"}
    for c in by.values():
        assert c["protected"] and c["note"] == "edited in dashboard, file differs"


def test_lowered_cores_are_hidden_everywhere_and_raise_reuses_rows(client, w, db):
    s = w["s2"]  # 4 cores
    ids = dict(db.execute(text("SELECT number, id FROM cores WHERE segment_id = :s"), {"s": s}).all())
    assert post(client, f"segments/{s}", survey_cores=2, remarks="resurvey").status_code == 200
    d = client.get(f"/api/segments/{s}", headers=H("planner1")).json()
    assert [c["number"] for c in d["cores"]] == [1, 2] and d["survey_cores"] == 2
    assert d["free_cores"] == 2 and d["free_to_reserve"] == 2 and d["status_mix"] == {"Available": 2}
    assert next(x["id"] for x in client.get("/api/segments", headers=H("planner1")).json() if x["id"] == s) == s
    assert next(x for x in client.get("/api/segments", headers=H("planner1")).json() if x["id"] == s)["free_cores"] == 2
    hidden = book(client, w, [ids[3]])
    assert hidden.status_code == 409 and hidden.json()["detail"]["taken_core_ids"] == [ids[3]]
    assert book(client, w, [ids[1], ids[3]]).status_code == 409
    assert not client.get("/api/search", params={"q": "3"}, headers=H("planner1")).json() or all(
        r.get("core_id") != ids[3] for r in client.get("/api/search", params={"q": "3"}, headers=H("planner1")).json())
    # raising reuses the same rows; new rows only beyond the highest existing number
    assert post(client, f"segments/{s}", survey_cores=5, remarks="resurvey").status_code == 200
    now = dict(db.execute(text("SELECT number, id FROM cores WHERE segment_id = :s"), {"s": s}).all())
    assert sorted(now) == [1, 2, 3, 4, 5] and all(now[n] == ids[n] for n in ids)
    assert (
        one(
            db,
            "SELECT count(*) FROM "
            "(SELECT number FROM cores WHERE segment_id = :s GROUP BY number HAVING count(*) > 1) t",
            s=s,
        )
        == 0
    )
    assert client.get(f"/api/segments/{s}", headers=H("planner1")).json()["free_cores"] == 5
    assert book(client, w, [ids[3]]).status_code == 200


# ---------- ports typed by hand ----------

def test_core_ports_set_change_clear_with_history(client, w, db):
    c = w["c1"][1]
    path = f"cores/{c}/ports"
    r = post(client, path, port_a=" fdf1 mod1 t1 p1 ", port_b="FDF2-MOD1-T1-P1", remarks="from the patch panel")
    assert r.status_code == 200
    assert (r.json()["port_a"], r.json()["port_b"], r.json()["core_id"]) == ("FDF1-MOD1-T1-P1", "FDF2-MOD1-T1-P1", c)
    assert one(db, "SELECT site_id FROM ports WHERE port_id = 'FDF1-MOD1-T1-P1'") == one(
        db, "SELECT site_a_id FROM segments WHERE id = :s", s=w["s1"]
    )
    assert one(db, "SELECT site_id FROM ports WHERE port_id = 'FDF2-MOD1-T1-P1'") == one(
        db, "SELECT site_b_id FROM segments WHERE id = :s", s=w["s1"]
    )
    assert edits(db, "core", c) == [
        ("port_a", None, "FDF1-MOD1-T1-P1", "from the patch panel"),
        ("port_b", None, "FDF2-MOD1-T1-P1", "from the patch panel"),
    ]
    assert one(db, "SELECT user_id FROM data_edits WHERE entity = 'core' AND field = 'port_a'") == w["admin1"]
    # nothing changed: 200 and no history
    assert post(client, path, port_a="FDF1-MOD1-T1-P1", port_b="FDF2-MOD1-T1-P1", remarks="same").status_code == 200
    assert len(edits(db, "core", c)) == 2
    # change one end only
    assert (
        post(client, path, port_a="FDF1-MOD1-T1-P2", port_b="FDF2-MOD1-T1-P1", remarks="moved").json()["port_a"]
        == "FDF1-MOD1-T1-P2"
    )
    assert edits(db, "core", c)[2:] == [("port_a", "FDF1-MOD1-T1-P1", "FDF1-MOD1-T1-P2", "moved")]
    # an end that is not sent stays as it is
    r = post(client, path, port_b="FDF2-MOD1-T1-P1", remarks="only b")
    assert (r.json()["port_a"], r.json()["port_b"]) == ("FDF1-MOD1-T1-P2", "FDF2-MOD1-T1-P1")
    # clear: null and empty string; the ports rows stay
    r = post(client, path, port_a=None, port_b="  ", remarks="wrong core")
    assert (r.json()["port_a"], r.json()["port_b"]) == (None, None)
    assert edits(db, "core", c)[3:] == [
        ("port_a", "FDF1-MOD1-T1-P2", None, "wrong core"),
        ("port_b", "FDF2-MOD1-T1-P1", None, "wrong core"),
    ]
    assert one(db, "SELECT count(*) FROM ports") == 3
    assert one(db, "SELECT port_a_id IS NULL AND port_b_id IS NULL FROM cores WHERE id = :c", c=c)


def test_core_ports_label_is_one_core_per_site(client, w, db):
    # ODF1-P1 at site B
    assert post(client, f"cores/{w['c1'][1]}/ports", port_b="ODF1-P1", remarks="r").status_code == 200
    taken = post(client, f"cores/{w['c2'][1]}/ports", port_a="ODF1-P1", remarks="r")  # also site B: refused
    assert taken.status_code == 409 and "ODF1-P1 is on core 1" in taken.json()["detail"]
    assert one(db, "SELECT count(*) FROM ports WHERE port_id = 'ODF1-P1'") == 1
    assert post(client, f"cores/{w['c1'][1]}/ports", port_b="ODF1-P1", remarks="again").status_code == 200  # own label
    assert post(client, f"cores/{w['c1'][2]}/ports", port_a="ODF1-P1", remarks="r").status_code == 200  # site A
    assert one(db, "SELECT count(*) FROM ports WHERE port_id = 'ODF1-P1'") == 2


def test_core_ports_validation_and_permissions(client, w, db):
    c = w["c1"][1]
    assert post(client, f"cores/{c}/ports", port_a="ODF1-P1", remarks="x", user="planner1").status_code == 403
    assert post(client, "cores/999999/ports", port_a="ODF1-P1", remarks="x").status_code == 404
    assert one(db, "SELECT count(*) FROM ports") == 0 and not edits(db, "core", c)
    for bad in ("A Tray 1 P1", "FDF1-M2-T3", "ODF1"):
        refused = post(client, f"cores/{c}/ports", port_a=bad, remarks="x")
        assert refused.status_code == 422 and "Use FDF1-MOD2-T3-P5 or ODF1-P5" in refused.json()["detail"]
    assert one(db, "SELECT count(*) FROM ports") == 0 and not edits(db, "core", c)
    # no remarks needed: the history row holds NULL
    assert post(client, f"cores/{c}/ports", port_a="ODF1-P1").status_code == 200
    assert [edit[3] for edit in edits(db, "core", c)] == [None]


# ---------- count-only holds listed on the segment ----------

def test_segment_detail_lists_unassigned_holds(client, w, db):
    from test_reservations import count_only
    r1 = count_only(db, w, 2, segment="s2")
    r2 = count_only(db, w, 1, segment="s2")
    d = client.get(f"/api/segments/{w['s2']}", headers=H("planner1")).json()
    assert [(u["reservation_id"], u["remaining"], u["customer"]) for u in d["unassigned"]] == [
        (r1, 2, "Beta"),
        (r2, 1, "Beta"),
    ]
    assert d["unassigned_reserved"] == sum(u["remaining"] for u in d["unassigned"]) == 3
    assert "planned_date" in d["unassigned"][0]
    assert act(client, r1, "assign", cores=[w["c2"][1], w["c2"][2]]).status_code == 200  # fully assigned: drops out
    d = client.get(f"/api/segments/{w['s2']}", headers=H("planner1")).json()
    assert [(u["reservation_id"], u["remaining"]) for u in d["unassigned"]] == [(r2, 1)]
    assert d["unassigned_reserved"] == 1
    assert client.get(f"/api/segments/{w['s1']}", headers=H("planner1")).json()["unassigned"] == []


# ---------- segment fiber cut ----------

def cut(client, sid, on=True, user="admin1", **kw):
    return post(client, f"segments/{sid}", user=user, **{"fiber_cut": on, "remarks": "backhoe", **kw})


def test_fiber_cut_edit_history_and_roles(client, w, db):
    s1 = w["s1"]
    assert cut(client, s1, user="planner1").status_code == 403
    assert client.get(f"/api/admin/segments/{s1}", headers=H("admin1")).json()["fiber_cut"] is False
    assert cut(client, s1).status_code == 200
    assert cut(client, s1).status_code == 400  # no change
    assert client.get(f"/api/admin/segments/{s1}", headers=H("admin1")).json()["fiber_cut"] is True
    assert cut(client, s1, False, remarks="spliced").status_code == 200
    assert edits(db, "segment", s1) == [
        ("fiber_cut", "false", "true", "backhoe"),
        ("fiber_cut", "true", "false", "spliced"),
    ]
    assert one(db, "SELECT user_id FROM data_edits WHERE field = 'fiber_cut' LIMIT 1") == w["admin1"]


def test_fiber_cut_read_side_and_free_to_reserve(client, w):
    def sp(sid):
        return client.get(f"/api/segments/{sid}", headers=H("planner1")).json()
    assert sp(w["s1"])["free_to_reserve"] == 6 and sp(w["s1"])["fiber_cut"] is False
    cut(client, w["s1"])
    d = sp(w["s1"])
    assert d["fiber_cut"] is True and d["free_to_reserve"] == 0 and d["survey_cores"] == 6 and len(d["cores"]) == 6
    lst = {x["id"]: x for x in client.get("/api/segments", headers=H("planner1")).json()}
    assert (lst[w["s1"]]["fiber_cut"], lst[w["s1"]]["free_to_reserve"]) == (True, 0)
    assert (lst[w["s2"]]["fiber_cut"], lst[w["s2"]]["free_to_reserve"]) == (False, 4)  # a normal segment is unaffected
    cut(client, w["s1"], False, remarks="restored")
    assert sp(w["s1"])["free_to_reserve"] == 6 and sp(w["s1"])["fiber_cut"] is False


def test_fiber_cut_refuses_booking_single_and_route(client, w, db):
    cut(client, w["s2"])
    r = book(client, w, [w["c2"][1]])
    assert r.status_code == 409
    assert r.json()["detail"]["message"] == "Fiber cut on B - C."
    assert book(client, w, [w["c1"][1], w["c2"][1]]).status_code == 409  # route request touching it
    assert one(db, "SELECT count(*) FROM reservations") == 0
    assert book(client, w, [w["c1"][1]]).status_code in (200, 201)  # other segments still book
    cut(client, w["s2"], False, remarks="restored")
    assert book(client, w, [w["c2"][1]]).status_code in (200, 201)


def test_fiber_cut_needs_review_and_existing_actions_not_blocked(client, w, db):
    rid = approved(client, w, [w["c1"][1], w["c2"][1]])
    pending = book(client, w, [w["c1"][2]]).json()["id"]
    counted = tru_count_only(db, w, 1)
    assert client.get("/api/needs-review", headers=H("planner1")).json() == []
    cut(client, w["s2"])
    items = client.get("/api/needs-review", headers=H("planner1")).json()
    assert sorted((i["kind"], i["reservation"]["id"], i["detail"]) for i in items) == [
        ("fiber_cut", rid, "Fiber cut: B - C"),
        ("fiber_cut", counted, "Fiber cut: B - C"),
    ]
    assert act(client, pending, "approve").status_code == 200  # approve, release not blocked
    assert act(client, rid, "release", cores=[w["c2"][1]]).status_code == 200
    assert [i["reservation"]["id"] for i in client.get("/api/needs-review", headers=H("planner1")).json()] == [counted]




# ---------- a core's ports belong to its segment's end sites ----------

def _port_at_other_site(db, w):
    """A port at site D, which is not an end of segment s1 (sites A and B)."""
    site_d = one(db, "SELECT id FROM sites WHERE name = 'D'")
    return one(db, "INSERT INTO ports (port_id, site_id) VALUES ('ODF9-P9', :site) RETURNING id", site=site_d)


def test_core_port_at_a_site_off_the_segment_is_refused(client, w, db, monkeypatch):
    foreign = _port_at_other_site(db, w)
    monkeypatch.setattr("app.admin_edits.ports._port_for_site", lambda db, label, site_id: foreign)
    c = w["c1"][1]
    refused = post(client, f"cores/{c}/ports", port_a="ODF1-P1")
    assert refused.status_code == 422 and refused.json()["detail"] == "Port ODF1-P1 is not at A or B"
    assert one(db, "SELECT port_a_id IS NULL FROM cores WHERE id = :c", c=c)


def test_paste_ports_at_a_site_off_the_segment_is_refused(client, w, db, monkeypatch):
    foreign = _port_at_other_site(db, w)
    monkeypatch.setattr("app.admin_edits.ports._port_for_site", lambda db, label, site_id: foreign)
    response = client.post(
        f"/api/admin/segments/{w['s1']}/ports", json={"port_a": ["ODF1-P1"], "apply": True}, headers=H("admin1")
    )
    assert response.status_code == 422
    assert one(db, "SELECT count(*) FROM cores WHERE port_a_id IS NOT NULL") == 0


def test_core_ports_land_at_their_own_end_site(client, w, db):
    c = w["c1"][1]
    assert post(client, f"cores/{c}/ports", port_a="ODF1-P1", port_b="ODF1-P1").status_code == 200
    sites = db.execute(text(
        "SELECT pa.site_id = s.site_a_id AND pb.site_id = s.site_b_id FROM cores c "
        "JOIN segments s ON s.id = c.segment_id JOIN ports pa ON pa.id = c.port_a_id "
        "JOIN ports pb ON pb.id = c.port_b_id WHERE c.id = :c"), {"c": c}).scalar_one()
    assert sites is True


def test_raise_verified_count_after_lowering_ignores_hidden_core_history(client, w, db):
    s = w["s1"]  # 6 cores
    assert post(client, f"segments/{s}", survey_cores=3, remarks="lower").status_code == 200
    # core 6 is hidden now; its old edit must not block raising to 5
    core_6 = one(db, "SELECT id FROM cores WHERE segment_id = :s AND number = 6", s=s)
    db.execute(text("INSERT INTO data_edits (entity, entity_id, field, new_value, remarks, user_id) "
                    "VALUES ('core', :c, 'status', 'Faulty', 'old', :u)"), {"c": core_6, "u": w["admin1"]})
    r = post(client, f"segments/{s}", survey_cores=5, remarks="raise")
    assert r.status_code == 200
    detail = client.get(f"/api/segments/{s}", headers=H("planner1")).json()
    assert [c["number"] for c in detail["cores"]] == [1, 2, 3, 4, 5]


def test_site_state_and_city_edit(client, w, db):
    a = one(db, "SELECT id FROM sites WHERE name = 'A'")
    r = post(client, f"sites/{a}", state="  Perak ", city="Ipoh", remarks="from the survey")
    assert r.status_code == 200 and sorted(r.json()["changed"]) == ["city", "state"]
    assert edits(db, "site", a) == [
        ("state", None, "Perak", "from the survey"), ("city", None, "Ipoh", "from the survey")]
    g = client.get(f"/api/admin/sites/{a}", headers=H("admin1")).json()
    assert (g["state"], g["city"]) == ("Perak", "Ipoh")
    listed = {s["name"]: s for s in client.get("/api/admin/sites/list", headers=H("admin1")).json()}
    assert (listed["A"]["state"], listed["A"]["city"]) == ("Perak", "Ipoh")
    assert post(client, f"sites/{a}", state="Perak", remarks="same").status_code == 400
    assert post(client, f"sites/{a}", city="  ", remarks="cleared").status_code == 200
    assert one(db, "SELECT city FROM sites WHERE id = :i", i=a) is None
    assert edits(db, "site", a)[-1] == ("city", "Ipoh", None, "cleared")
