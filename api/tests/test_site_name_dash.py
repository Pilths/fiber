"""Site names: any length, no '-' inside (it separates the two sites in a segment link)."""
import test_reservation_upload as tru
import test_segment_list as tsl
import test_site_master as tsm
from sqlalchemy import text
from test_auth import mkuser
from test_reservations import one

admin = tsl.admin


def test_segment_list_with_three_letter_site_names(client, admin, db):
    for name in ("KLG", "SBG"):
        db.execute(text("INSERT INTO sites (name, type) VALUES (:n, 'site')"), {"n": name})
    upload = tsl.post(client, tsl.workbook([tsl.row("KLG-SBG")])).json()["upload_id"]
    assert tsl.apply(client, upload).status_code == 200
    assert tsl.segment(db, "KLG", "SBG") is not None


def test_site_master_row_with_dash_needs_review(client, db):
    mkuser(db, "boss", "admin")
    tsm.login(client, "boss")
    upload = tsm.post(client, tsm.workbook([tsm.site("KL-1"), tsm.site("KL1")])).json()["upload_id"]
    problems = tsm.rows(client, upload, "sites", "problem")["items"]
    assert [(p["key"], p["reason"]) for p in problems] == [("KL-1", "site name has '-'")]


def test_dashboard_rename_with_dash_is_422(client, db):
    mkuser(db, "boss", "admin")
    tsm.seed_sites(db, ["AAAA"])
    sid = one(db, "SELECT id FROM sites WHERE name = 'AAAA'")
    r = client.post(f"/api/admin/sites/{sid}", json={"name": "A-B"}, headers=tru.ADMIN)
    assert r.status_code == 422


def test_segment_list_site_names_with_spaces_and_numbers(client, admin, db):
    for name in ("KL Hub 2", "Ipoh DC"):
        db.execute(text("INSERT INTO sites (name, type) VALUES (:n, 'site')"), {"n": name})
    data = tsl.workbook([tsl.row("KL Hub 2 - Ipoh DC"), tsl.row("kl hub 2-Ipoh DC")])
    upload = tsl.post(client, data).json()["upload_id"]
    problems = tsl.problems(client, upload)
    assert 2 not in problems
    assert "the dashboard has KL Hub 2" in problems[3]


def test_site_master_double_space_collapses_and_case_variant_needs_review(client, db):
    mkuser(db, "boss", "admin")
    tsm.login(client, "boss")
    tsm.seed_sites(db, ["Klang Hut 2"])
    names = ["Klang  Hut 2", "new  site 3", "NEW SITE 3", "Other 4"]
    data = tsm.workbook([tsm.site(name) for name in names])
    upload = tsm.post(client, data).json()["upload_id"]
    problems = {p["key"]: p["reason"] for p in tsm.rows(client, upload, "sites", "problem")["items"]}
    assert set(problems) == {"new site 3", "NEW SITE 3"}  # same name apart from case: both need review
    assert "Klang Hut 2" not in problems  # double space collapsed, matches the existing site
