"""Routing (TEST-012): options over the segment graph, route picking, graph invalidation."""
import pytest
from app.routing.graph import invalidate
from sqlalchemy import text


def H(u="planner1"):
    return {"X-Dev-User": u}


def one(db, sql, **p):
    return db.execute(text(sql), p).scalar_one()


@pytest.fixture(autouse=True)
def fresh_graph():
    invalidate()  # tests roll back their data, so the cache must not outlive them
    yield
    invalidate()


@pytest.fixture
def g(db):
    """Sites A..F. Paths A->D: short A-B-D (3+3=6 km, B-D has 1 free core), mid A-C-D (4+4=8 km, 3 free),
    plus A-D direct (7 km, not surveyed). A-E-D (E-D has no distance, weighs 15) is over 1.5 x 6 and never shown.
    F has no segment.
    Route 'A - D' labels A-B, B-D. B-C exists too (more paths)."""
    w = {}
    for u, role in [("planner1", "planner"), ("admin1", "admin")]:
        w[u] = one(db, "INSERT INTO users (username, display_name, role) VALUES (:u,:u,:r) RETURNING id", u=u, r=role)
    s = {n: one(db, "INSERT INTO sites (name, kind) VALUES (:n,'site') RETURNING id", n=n) for n in "ABCDEF"}
    w["site"] = s

    def segment(a, b, km, survey):
        sid = one(
            db,
            "INSERT INTO segments (site_a_id, site_b_id, distance_km, survey_cores) VALUES (:a,:b,:k,:n) RETURNING id",
            a=s[a],
            b=s[b],
            k=km,
            n=survey,
        )
        for n in range(1, (survey or 0) + 1):
            db.execute(text("INSERT INTO cores (segment_id, number) VALUES (:s,:n)"), {"s": sid, "n": n})
        return sid

    w["AB"], w["BD"] = segment("A", "B", 3, 5), segment("B", "D", 3, 1)
    w["AC"], w["CD"] = segment("A", "C", 4, 3), segment("D", "C", 4, 3)  # D-C stored reversed: travel order must flip
    w["AE"], w["ED"] = segment("A", "E", 5, 4), segment("E", "D", None, 4)
    w["AD"] = segment("A", "D", 7, None)
    seg = one(db, "INSERT INTO routes (site_a_id, site_b_id) VALUES (:a,:d) RETURNING id", a=s["A"], d=s["D"])
    for i, k in enumerate(("AB", "BD")):
        db.execute(
            text("INSERT INTO route_segments (route_id, segment_id, position) VALUES (:g,:s,:p)"),
            {"g": seg, "s": w[k], "p": i},
        )
    db.execute(text("INSERT INTO measurements (segment_id, loss_db) VALUES (:s, 1.0)"), {"s": w["AB"]})
    w["cust"] = one(db, "INSERT INTO customers (name) VALUES ('Acme') RETURNING id")
    return w


def routes(client, g, a="A", b="D", n=1, sort=None, user="planner1"):
    q = f"/api/routes?from={g['site'][a]}&to={g['site'][b]}&cores_needed={n}" + (f"&sort={sort}" if sort else "")
    return client.get(q, headers=H(user))


def test_012_km_order_and_shape(client, g):
    r = routes(client, g, n=1)
    assert r.status_code == 200
    opts = r.json()["options"]
    # A-E-D (15) is over 1.5 x 6 and dropped; the unsurveyed A-D is last
    assert [o["total_km"] for o in opts] == [6, 8, 7]
    first = opts[0]
    assert [s["name"] for s in first["segments"]] == ["A - B", "B - D"]
    assert [(s["site_a"], s["site_b"]) for s in first["segments"]] == [("A", "B"), ("B", "D")]
    assert first["segments"][0]["route_label"] == "A - D" and first["segments"][0]["measured"] is True
    assert first["segments"][1]["measured"] is False
    assert first["fewest_free"] == 1 and first["bottleneck_segment_id"] == g["BD"]
    assert (first["measured_segments"], first["total_segments"]) == (1, 2)
    assert first["estimated_db"] == pytest.approx(3.66) and first["insufficient"] is False
    assert first["best_match"] is True


def test_012_travel_order_flips_reversed_segment(client, g):
    o = routes(client, g, n=1).json()["options"][1]  # A-C-D, D-C stored reversed
    assert [(s["site_a"], s["site_b"]) for s in o["segments"]] == [("A", "C"), ("C", "D")]
    assert o["segments"][1]["name"] == "D - C"


def test_012_insufficient_last_and_best_match_first_that_fits(client, g):
    opts = routes(client, g, n=2).json()["options"]  # A-B-D has only 1 free
    assert [o["insufficient"] for o in opts] == [False, True, True] and opts[0]["total_km"] == 8
    assert opts[0]["best_match"] is True and not any(o["best_match"] for o in opts[1:])


def test_012_free_cores_sort(client, g):
    opts = routes(client, g, n=1, sort="free_cores").json()["options"]
    # A-C-D, A-B-D (1 free), then the unsurveyed A-D (insufficient)
    assert [o["fewest_free"] for o in opts] == [3, 1, 0]
    assert opts[0]["best_match"] is True


def test_012_null_db_when_segment_has_no_distance_and_not_surveyed_insufficient(client, g, db):
    for k in ("AB", "AC", "AD"):  # leave only A-E-D, which is then the shortest and so shown
        db.execute(text("UPDATE segments SET fiber_cut = true WHERE id = :s"), {"s": g[k]})
    invalidate()
    opts = routes(client, g, n=4).json()["options"]
    assert len(opts) == 1 and opts[0]["segments"][1]["segment_id"] == g["ED"]
    e = opts[0]
    assert e["estimated_db"] is None and e["distance_incomplete"] is True and e["segments"][1]["km"] is None
    assert e["insufficient"] is False and e["best_match"] is True
    db.execute(text("UPDATE segments SET fiber_cut = false WHERE id = :s"), {"s": g["AD"]})
    invalidate()
    direct = routes(client, g, n=4).json()["options"][0]  # A-D is shortest now, but not surveyed
    assert [s["segment_id"] for s in direct["segments"]] == [g["AD"]]
    assert direct["insufficient"] is True and direct["segments"][0]["surveyed"] is False and direct["fewest_free"] == 0


def test_012_route_inside_a_route(client, g):
    r = routes(client, g, a="B", b="D").json()  # B is inside route A - D
    assert r["options"][0]["segments"][0]["segment_id"] == g["BD"]
    assert r["options"][0]["segments"][0]["route_label"] == "A - D"


def test_012_errors_and_no_path(client, g):
    assert routes(client, g, a="A", b="A").status_code == 422
    assert "from and to must differ" in routes(client, g, a="A", b="A").text
    assert client.get(f"/api/routes?from=999999&to={g['site']['A']}&cores_needed=1", headers=H()).status_code == 422
    for q, field in [("to=1&cores_needed=1", "from"), (f"from={g['site']['A']}&cores_needed=1", "to"),
                     (f"from={g['site']['A']}&to={g['site']['B']}", "cores_needed"),
                     (f"from={g['site']['A']}&to={g['site']['B']}&cores_needed=0", "cores_needed"),
                     (f"from={g['site']['A']}&to={g['site']['B']}&cores_needed=x", "cores_needed")]:
        r = client.get("/api/routes?" + q, headers=H())
        assert r.status_code == 422 and field in r.json()["detail"][0]["loc"]
    r = routes(client, g, a="A", b="F")  # F exists but has no segment
    assert r.status_code == 200 and r.json() == {"options": [], "message": "No route connects these sites"}


def test_endpoints_only_sites_with_segments_sorted(client, g):
    r = client.get("/api/routes/endpoints", headers=H()).json()
    assert [s["name"] for s in r] == list("ABCDE") and set(r[0]) == {"id", "name", "kind"}


def test_graph_invalidated_after_segment_edit(client, g, db):
    before = routes(client, g, n=1).json()["options"][0]
    assert before["total_km"] == 6
    r = client.post(
        f"/api/admin/segments/{g['BD']}", json={"distance_km": 50, "remarks": "re-measured"}, headers=H("admin1")
    )
    assert r.status_code == 200, r.text
    after = routes(client, g, n=1).json()["options"][0]
    assert after["total_km"] == 8  # A-B-D now costs 53


def test_routes_need_sign_in(client, g):
    for url in ("/api/routes/endpoints", f"/api/routes?from={g['site']['A']}&to={g['site']['D']}&cores_needed=1",
                f"/api/routes/pick?segment_ids={g['AB']}&cores_needed=1"):
        assert client.get(url).status_code in (401, 403)
        assert client.get(url, headers=H()).status_code == 200


def test_pick_takes_first_free_cores_and_posts_one_reservation(client, g, db):
    ids = f"segment_ids={g['AB']}&segment_ids={g['AC']}"
    p = client.get(f"/api/routes/pick?{ids}&cores_needed=2", headers=H())
    assert p.status_code == 200
    body = p.json()
    assert [[c["number"] for c in s["cores"]] for s in body["segments"]] == [[1, 2], [1, 2]]
    reserve = {"customer_id": g["cust"], "cores": body["core_ids"], "srf_id": "S", "opportunity_id": "O"}
    r = client.post("/api/reservations", json=reserve, headers=H())
    assert r.status_code == 200 and len(r.json()["cores"]) == 4
    assert {c["segment_id"] for c in r.json()["cores"]} == {g["AB"], g["AC"]}
    assert one(db, "SELECT count(*) FROM reservations") == 1
    assert list(db.execute(text("SELECT type FROM reservation_events ORDER BY id")).scalars()) == ["requested"]
    nxt = client.get(f"/api/routes/pick?segment_ids={g['AB']}&cores_needed=2", headers=H()).json()  # next free cores
    assert [c["number"] for c in nxt["segments"][0]["cores"]] == [3, 4]


def test_pick_respects_count_only_holds_and_409_names_short_segment(client, g, db):
    rid = one(
        db,
        "INSERT INTO reservations (customer_id, planner_id, imported, unassigned_cores, unassigned_segment_id) "
        "VALUES (:c,:u,true,2,:s) RETURNING id",
        c=g["cust"],
        u=g["planner1"],
        s=g["AC"],
    )
    for kind in ("requested", "approved"):
        db.execute(text("INSERT INTO reservation_events (reservation_id, type, user_id) VALUES (:r,:t,:u)"),
                   {"r": rid, "t": kind, "u": g["admin1"]})
    r = client.get(f"/api/routes/pick?segment_ids={g['AB']}&segment_ids={g['AC']}&cores_needed=2", headers=H())
    assert r.status_code == 409
    assert "A - C" in r.json()["detail"]["message"]
    assert r.json()["detail"]["segment_id"] == g["AC"]
    assert client.get(f"/api/routes/pick?segment_ids={g['AC']}&cores_needed=1", headers=H()).status_code == 200
    # not surveyed
    r = client.get(f"/api/routes/pick?segment_ids={g['AD']}&cores_needed=1", headers=H())
    assert r.status_code == 409 and "no verified core count" in r.json()["detail"]["message"]


def test_endpoints_ordered_by_section(client, g, db):
    for k, sec in (("AB", "C-C"), ("BD", "N-C"), ("AC", "north to north"), ("CD", "N-C")):
        db.execute(text("UPDATE segments SET section = :s WHERE id = :i"), {"s": sec, "i": g[k]})
    names = [s["name"] for s in client.get("/api/routes/endpoints", headers=H()).json()]
    # A and C touch N-N, then B and D touch N-C, E has no section and goes last
    assert names == ["A", "C", "B", "D", "E"]


def test_fiber_cut_segment_is_not_routed(client, g, db):
    db.execute(text("UPDATE segments SET fiber_cut = true WHERE id = :s"), {"s": g["BD"]})
    invalidate()
    opts = routes(client, g, n=1).json()["options"]
    assert opts and all(g["BD"] not in [s["segment_id"] for s in o["segments"]] for o in opts)
    assert opts[0]["total_km"] == 8  # next best is A-C-D


def graph(db, edges):
    """Make sites for the letters in edges [(a, b, km)] with segments (2 cores each); returns {letter: site id}."""
    one(db, "INSERT INTO users (username, display_name, role) VALUES ('planner1','planner1','planner') RETURNING id")
    s = {
        n: one(db, "INSERT INTO sites (name, kind) VALUES (:n,'site') RETURNING id", n=n)
        for n in sorted({x for a, b, _ in edges for x in (a, b)})
    }
    for a, b, km in edges:
        sid = one(
            db,
            "INSERT INTO segments (site_a_id, site_b_id, distance_km, survey_cores) VALUES (:a,:b,:k,2) RETURNING id",
            a=s[a],
            b=s[b],
            k=km,
        )
        db.execute(text("INSERT INTO cores (segment_id, number) VALUES (:s,1)"), {"s": sid})
    return s


def kms(client, s, a, b):
    r = client.get(f"/api/routes?from={s[a]}&to={s[b]}&cores_needed=1", headers=H())
    return [o["total_km"] for o in r.json()["options"]]


def test_only_alternative_over_1_5x_gives_one_option(client, db):
    s = graph(db, [("A", "B", 10), ("A", "C", 10), ("C", "B", 10)])  # A-C-B is 20 km > 15
    assert kms(client, s, "A", "B") == [10]


def test_alternative_just_inside_1_5x_is_shown(client, db):
    s = graph(db, [("A", "B", 10), ("A", "C", 7.5), ("C", "B", 7.5)])  # 15 km = 1.5 x 10
    assert kms(client, s, "A", "B") == [10, 15]


def test_two_reasonable_alternatives(client, db):
    s = graph(db, [("A", "B", 10), ("A", "C", 6), ("C", "B", 6)])
    assert kms(client, s, "A", "B") == [10, 12]


def test_count_follows_the_network_not_a_fixed_three(client, db):
    s = graph(
        db, [("A", "B", 10), ("A", "C", 6), ("C", "B", 6), ("A", "D", 5), ("D", "B", 8), ("A", "E", 9), ("E", "B", 5)]
    )
    assert kms(client, s, "A", "B") == [10, 12, 13, 14]  # four separate reasonable paths, all shown


def test_near_copy_of_a_kept_path_is_dropped(client, db):
    s = graph(db, [("A", "C", 8), ("C", "B", 4), ("C", "D", 1), ("D", "B", 4), ("A", "E", 7), ("E", "B", 7)])
    assert kms(client, s, "A", "B") == [12, 14]  # A-C-D-B (13) shares 8 of its 13 km with A-C-B

