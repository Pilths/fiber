"""The per-segment KMZ routes: hide and show, preview statuses, apply with ticked lines."""
from app.ingest.kmz_segment_routes import line_statuses
from sqlalchemy import text
from sqlalchemy.orm import Session
from test_kmz_route_groups import kmz_bytes_of
from test_kmz_upload import URL, admin, segments, stage  # noqa: F401 (fixtures)
from test_load_kmz import EJH1_TO_RINI, line_xml, one


def stage_lines(client, tmp_path, *lines):
    return stage(client, kmz_bytes_of(tmp_path, *lines), folder_ids=["0"]).json()


def apply_picks(client, upload_id, segment_id, keys):
    picks = [{"key": key, "segment_id": segment_id} for key in keys]
    return client.post(f"{URL}/uploads/{upload_id}/apply", json={"route_lines": picks})


def statuses(db, segment_id, *shapes):
    staged = [{"key": f"0:{i}", "geometry": {"type": "LineString", "coordinates": points}}
              for i, points in enumerate(shapes)]
    found = line_statuses(Session(bind=db), segment_id, staged)
    return {line["key"]: line["status"] for line in found}, found


def visible_routes(db, segment_id):
    sql = "SELECT count(*) FROM kmz_groups WHERE route AND hidden_at IS NULL AND segment_id = :s"
    return one(db, sql, s=segment_id)


def test_statuses_new_then_same_and_replaces(client, db, admin, segments, tmp_path):
    first = stage_lines(client, tmp_path, line_xml(EJH1_TO_RINI, "A"))
    found, _ = statuses(db, segments[0], EJH1_TO_RINI)
    assert found == {"0:0": "new"}
    assert apply_picks(client, first["upload_id"], segments[0], ["0:0"]).json()["route_lines_saved"] == 1

    found, body = statuses(db, segments[0], EJH1_TO_RINI, EJH1_TO_RINI[:2], EJH1_TO_RINI[::-1])
    assert found == {"0:0": "same", "0:1": "replaces route", "0:2": "same"}
    assert all(line["distance_km"] > 0 for line in body)
    other, _ = statuses(db, segments[1], EJH1_TO_RINI)
    assert other["0:0"] == "new"  # the other segment has no route


def test_apply_one_ticked_line_and_never_twice(client, db, admin, segments, tmp_path):
    body = stage_lines(client, tmp_path, line_xml(EJH1_TO_RINI, "A"), line_xml(EJH1_TO_RINI[:2], "B"))
    assert apply_picks(client, body["upload_id"], segments[0], ["0:1"]).json()["route_lines_saved"] == 1
    assert one(db, "SELECT count(*) FROM kmz_groups WHERE route AND segment_id = :s", s=segments[0]) == 1

    again = stage_lines(client, tmp_path, line_xml(EJH1_TO_RINI[:2], "B copy"))
    assert apply_picks(client, again["upload_id"], segments[0], ["0:0"]).json()["route_lines_saved"] == 0
    assert one(db, "SELECT count(*) FROM kmz_groups WHERE route AND segment_id = :s", s=segments[0]) == 1


def test_replacing_line_hides_earlier_routes(client, db, admin, segments, tmp_path):
    first = stage_lines(client, tmp_path, line_xml(EJH1_TO_RINI, "A"))
    apply_picks(client, first["upload_id"], segments[0], ["0:0"])
    second = stage_lines(client, tmp_path, line_xml(EJH1_TO_RINI[:2], "B"))
    apply_picks(client, second["upload_id"], segments[0], ["0:0"])
    names = db.execute(text("SELECT name FROM kmz_groups WHERE route AND hidden_at IS NULL AND segment_id = :s"),
                       {"s": segments[0]}).scalars().all()
    assert names == ["B"]
    assert one(db, "SELECT count(*) FROM kmz_groups WHERE route AND segment_id = :s", s=segments[0]) == 2


def test_list_hide_show_keeps_history(client, db, admin, segments, tmp_path):
    body = stage_lines(client, tmp_path, line_xml(EJH1_TO_RINI, "A"))
    apply_picks(client, body["upload_id"], segments[0], ["0:0"])
    assert visible_routes(db, segments[0]) == 1
    assert visible_routes(db, segments[1]) == 0
    group_id = one(db, "SELECT id FROM kmz_groups WHERE route AND segment_id = :s", s=segments[0])

    assert client.patch(f"{URL}/groups/{group_id}", json={"hidden": True}).status_code == 200
    assert visible_routes(db, segments[0]) == 0
    assert client.patch(f"{URL}/groups/{group_id}", json={"hidden": False}).status_code == 200
    assert visible_routes(db, segments[0]) == 1

    assert one(db, "SELECT count(*) FROM kmz_groups WHERE id = :g", g=group_id) == 1
    sql = "SELECT count(*) FROM data_edits WHERE entity = 'kmz_group' AND entity_id = :g AND field = 'hidden'"
    assert one(db, sql, g=group_id) == 2
