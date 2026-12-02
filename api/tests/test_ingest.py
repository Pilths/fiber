from datetime import date, datetime

import openpyxl
import pytest
from app.ingest import checks
from app.ingest.excel import parse_reservation_workbook

RES_HEAD = ["SRF ID", "Segment", "No of core requested", "Request date", "Planner", "Customer", "Remark",
            "Port info (legacy)", "Core assignment (legacy)", "Opportunity ID"]
PORTS = "{a} \nTray 1\nP1-P2\n\n{b}\nMOD B\nP23-24"


def res(segment, srf="SRF-1", who="Acme", **kw):
    ports = PORTS.format(a=segment[:4], b=segment[5:9])
    return [srf, segment, kw.get("count", 2), kw.get("date", datetime(2025, 10, 10)), kw.get("planner", "plan"), who,
            "note", "raw port info", ports, kw.get("opp", "OPP-1")]


@pytest.fixture
def workbook(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reservation"
    ws.append(["Reservations 2025"])  # a title row above the header row
    ws.append(RES_HEAD)
    ws.append(res("AABB-BBCC"))  # row 3
    ws.append(res(" BBCC - AABB "))  # 4: reversed pair, spaces around the dash
    ws.append([None] * 10)  # 5: blank
    ws.append(res("AABB-BBCC", srf=None))  # 6
    ws.append(res("AABB", srf="SRF-2"))  # 7: not a pair
    ws.append(res("AABB-BBCC", srf="SRF-3", who="  "))  # 8
    ws.append(res("AABB-BBCC", srf="SRF-4", planner=None))  # 9
    ws.append(res("AABB-BBCC", srf="SRF-5", date=None))  # 10
    ws.append(res("AABB-ZZZZ", srf="SRF-6"))  # 11: site codes are judged by the upload, not the parser
    ws.append(res("AABB-BBCC", srf="SRF-7", opp=None))  # 12
    ws.append(res("AABB-BBCC", srf="SRF-8", date="2025-11-02"))  # 13: date as text
    ws["K3"] = "Region"  # a column that is not in the template
    ws["K4"] = "Central"
    wb.create_sheet("Monitoring").append(["Nodes", "x"])
    path = tmp_path / "fixture.xlsx"
    wb.save(path)
    return path


def parse_workbook(path):
    return parse_reservation_workbook(path)[0]


def by_row(rows, sheet):
    return {r.row_number: r for r in rows if r.sheet == sheet}


def test_checks():
    assert checks.check_coords(3.1, 101.6) is None
    assert "swapped" in checks.check_coords(101.6, 3.1)
    assert checks.check_coords(0, 0) and checks.check_coords(None, 1) and checks.check_coords(50, 50)
    assert [
        checks.map_region(v)[0] for v in ("Nothern", " northern", "SOUTHERN", "Souther", "East  coast", "Central")
    ] == ["North", "North", "South", "South", "East Coast", "Central"]
    assert checks.map_region("Atlantis")[0] is None
    assert checks.split_nodes("AABB-BBCC") == ("AABB", "BBCC", False)
    assert checks.split_nodes("aabb-bbcc (Additional CORE)") == ("aabb", "bbcc", True)
    assert checks.split_nodes("AABB") is None and checks.split_nodes(None) is None
    assert checks.duplicate_names(["a", "b", "a"]) == {"a"}
    assert checks.check_known_sites(["A", "B"], {"A"}) and not checks.check_known_sites(["A"], None)


def test_reservation_sheet(workbook):
    result, left_out = parse_reservation_workbook(workbook)
    rows = by_row(result, "Reservation")
    assert left_out == ["Monitoring"]
    assert sorted(rows) == [3, 4, 6, 7, 8, 9, 10, 11, 12, 13]  # title and blank rows are not data rows
    r3, r4 = rows[3], rows[4]
    assert (r3.status, r3.reason) == ("ready", None)
    assert r3.parsed == {
        "srf_id": "SRF-1", "site_a": "AABB", "site_b": "BBCC", "unassigned_cores": 2,
        "planned_date": date(2025, 10, 10), "planner": "plan", "customer": "Acme", "remark": "note",
        "port_info_raw": "raw port info", "legacy_core_assignment": PORTS.format(a="AABB", b="BBCC"),
        "opportunity_id": "OPP-1", "group_label": None, "additional": False,
    }
    assert "Tray 1" in r3.raw["Core assignment (legacy)"]
    assert (r4.parsed["site_a"], r4.parsed["site_b"]) == ("BBCC", "AABB") and r4.status == "ready"
    assert rows[13].status == "ready" and rows[13].parsed["planned_date"] == date(2025, 11, 2)
    assert rows[12].status == "ready" and rows[12].parsed["opportunity_id"] is None  # optional
    assert rows[11].status == "ready"  # site codes are judged by the upload, not the parser


def test_missing_required_values_are_needs_review(workbook):
    rows = by_row(parse_workbook(workbook), "Reservation")
    expected = {
        6: "SRF ID is blank", 7: "Segment is not in the form", 8: "Customer is blank", 9: "Planner is blank",
        10: "Request date is blank",
    }
    for number, reason in expected.items():
        assert rows[number].status == "needs_review" and reason in rows[number].reason
    assert not any(r.status == "rejected" for r in rows.values())


def test_columns_outside_the_template_are_ignored(workbook):
    rows = by_row(parse_workbook(workbook), "Reservation")
    assert not {"region", "distance_km", "survey_cores", "cv_ready_date", "contractor", "monitoring_code",
                "fiber_monitored", "loss_db", "tested_on"} & set(rows[3].parsed)


def test_unreadable_date(workbook):
    wb = openpyxl.load_workbook(workbook)
    wb["Reservation"]["D3"] = "not a date"
    wb.save(workbook)
    r = by_row(parse_workbook(workbook), "Reservation")
    assert r[3].status == "needs_review" and "cannot read Request date" in r[3].reason


def test_row_exception_marks_needs_review(workbook, monkeypatch):
    def boom(v):
        if v == " BBCC - AABB ":
            raise RuntimeError("boom")
        return ("AABB", "BBCC", False)
    monkeypatch.setattr(checks, "split_nodes", boom)
    r = by_row(parse_workbook(workbook), "Reservation")
    assert r[4].status == "needs_review" and "boom" in r[4].reason and r[3].status == "ready"


@pytest.mark.parametrize("count", [None, " ", 0, -1, 1.5, "two"])
def test_blank_or_bad_count_is_needs_review(workbook, count):
    wb = openpyxl.load_workbook(workbook)
    wb["Reservation"]["C3"] = count
    wb.save(workbook)
    row = by_row(parse_workbook(workbook), "Reservation")[3]
    assert row.status == "needs_review" and "No of core requested" in row.reason and row.parsed["unassigned_cores"] == 0


def test_header_row_and_sheet_found_by_scanning(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Tracker"
    ws.append(["note"])
    ws.append([None])
    ws.append(RES_HEAD)
    ws.append(res("AABB-BBCC"))
    path = tmp_path / "scan.xlsx"
    wb.save(path)
    rows = parse_reservation_workbook(path)[0]
    assert [(r.row_number, r.status) for r in rows] == [(4, "ready")]
    wb.active.title = "Other"
    wb.active["C3"] = "x"  # no Segment header any more
    wb.active["B3"] = "Nodes"
    wb.save(path)
    with pytest.raises(ValueError, match="no sheet has a Segment column"):
        parse_reservation_workbook(path)
