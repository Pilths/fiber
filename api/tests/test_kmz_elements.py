"""KMZ elements: parser (shapes, styles, counts), folder tree, route line apply."""
import io
import json
import zipfile
from xml.etree import ElementTree

from app.ingest.kmz import LOOSE_ID, elements_in_folder, folder_nodes, folder_tree, lines_in_folder_ids
from sqlalchemy import text
from test_auth import login, mkuser
from test_kmz_upload import URL, admin, segments, stage  # noqa: F401 (fixtures)
from test_load_kmz import EJH1, OKID, RINI, folder_xml, line_xml, make_site, one

import pytest

SQUARE = [(101.4, 2.9), (101.6, 2.9), (101.6, 3.1), (101.4, 3.1), (101.4, 2.9)]
HOLE = [(101.45, 2.95), (101.55, 2.95), (101.55, 3.05), (101.45, 3.05), (101.45, 2.95)]
STYLES = """
<Style id="red"><LineStyle><color>ff0000ff</color><width>3</width></LineStyle>
<PolyStyle><color>800000ff</color><fill>1</fill><outline>0</outline></PolyStyle></Style>
<StyleMap id="map"><Pair><key>normal</key><styleUrl>#red</styleUrl></Pair>
<Pair><key>highlight</key><styleUrl>#other</styleUrl></Pair></StyleMap>
"""


def coords(points):
    return " ".join(f"{lon},{lat},5" for lon, lat in points)


def ring_xml(points):
    return f"<LinearRing><coordinates>{coords(points)}</coordinates></LinearRing>"


def polygon_xml(outer, hole=None):
    inner = f"<innerBoundaryIs>{ring_xml(hole)}</innerBoundaryIs>" if hole else ""
    return f"<Polygon><outerBoundaryIs>{ring_xml(outer)}</outerBoundaryIs>{inner}</Polygon>"


def point_xml(lon, lat):
    return f"<Point><coordinates>{lon},{lat},0</coordinates></Point>"


def placemark(name, shape, style=""):
    return f"<Placemark><name>{name}</name>{style}{shape}</Placemark>"


def kml_bytes(body):
    kml = f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document>{STYLES}{body}</Document></kml>'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("doc.kml", kml)
    return buffer.getvalue()


def root_of(body):
    return ElementTree.fromstring(f'<kml xmlns="http://www.opengis.net/kml/2.2"><Document>{STYLES}{body}</Document></kml>')


def first_folder_elements(body):
    root = root_of(body)
    folder = folder_nodes(root)["0"]
    return elements_in_folder(folder)


def test_polygon_with_hole_and_style_url():
    body = folder_xml("f", placemark("Block", polygon_xml(SQUARE, HOLE), "<styleUrl>#map</styleUrl>"))
    [element] = first_folder_elements(body)
    assert element["kind"] == "area"
    assert element["name"] == "Block"
    assert element["geometry"]["type"] == "Polygon"
    assert len(element["geometry"]["coordinates"]) == 2
    assert element["geometry"]["coordinates"][0][0] == [101.4, 2.9]  # altitude dropped


def test_inline_style_point_and_degenerate_shapes():
    inline = "<Style><LineStyle><color>ff00ff00</color></LineStyle></Style>"
    body = folder_xml("f", (
        placemark("POE", point_xml(101.5, 3.0), inline)
        + placemark("short", f"<LineString><coordinates>{coords([(101.5, 3.0)])}</coordinates></LineString>")
        + placemark("flat ring", ring_xml([(101.4, 2.9), (101.6, 2.9)]))
    ))
    [element] = first_folder_elements(body)
    assert element["kind"] == "point"
    assert element["geometry"] == {"type": "Point", "coordinates": [101.5, 3.0]}


def test_multigeometry_splits_by_kind_and_linear_ring_is_area():
    multi = (
        "<MultiGeometry>" + polygon_xml(SQUARE) + polygon_xml(HOLE) + point_xml(101.5, 3.0)
        + f"<LineString><coordinates>{coords([(101.4, 2.9), (101.5, 3.0)])}</coordinates></LineString>"
        + "</MultiGeometry>"
    )
    body = folder_xml("f", placemark("Area", multi) + placemark("ring", ring_xml(SQUARE)))
    elements = first_folder_elements(body)
    kinds = [(element["name"], element["kind"], element["geometry"]["type"]) for element in elements]
    assert kinds == [
        ("Area", "point", "Point"), ("Area", "line", "LineString"), ("Area", "area", "MultiPolygon"),
        ("ring", "area", "Polygon"),
    ]


def test_child_folders_are_not_entered_but_wrappers_are():
    body = folder_xml("outer", placemark("a", point_xml(101.5, 3.0))
                      + "<Wrapper>" + placemark("b", point_xml(101.5, 3.1)) + "</Wrapper>"
                      + folder_xml("inner", placemark("c", point_xml(101.5, 3.2))))
    assert [element["name"] for element in first_folder_elements(body)] == ["a", "b"]


def test_folder_tree_counts_are_recursive():
    body = folder_xml("outer", placemark("a", point_xml(101.5, 3.0)) + folder_xml(
        "inner", placemark("b", polygon_xml(SQUARE)) + placemark("c", point_xml(101.5, 3.2))
        + line_xml([(101.4, 2.9), (101.5, 3.0)])))
    tree, loose = folder_tree(io.BytesIO(kml_bytes(body)))
    outer = tree[0]
    assert outer["lines"] == 1
    assert outer["children"][0]["lines"] == 1
    assert loose == 0



def test_placemarks_outside_folders_are_one_more_folder():
    body = (placemark("POE 1", point_xml(101.5, 3.0)) + placemark("POE 2", point_xml(101.5, 3.1))
            + line_xml([(101.4, 2.9), (101.5, 3.0)], "loose line")
            + folder_xml("Blocks", placemark("Block", polygon_xml(SQUARE))))
    data = kml_bytes(body)
    tree, _ = folder_tree(io.BytesIO(data))
    assert [(node["id"], node["name"], node["lines"]) for node in tree] == [
        (LOOSE_ID, "No folder", 1), ("0", "Blocks", 0)]
    lines, names = lines_in_folder_ids(io.BytesIO(data), [LOOSE_ID])
    assert ([title for title, _ in lines], names) == (["loose line"], ["No folder"])


# ---- route line apply ----

def routes_kmz():
    return kml_bytes(folder_xml("Routes", line_xml([EJH1, RINI], "EJH1-RINI")))


def preview(client):
    response = stage(client, routes_kmz(), folder_ids=["0"])
    assert response.status_code == 201
    return response.json()["upload_id"]


def apply(client, upload_id, **body):
    return client.post(f"{URL}/uploads/{upload_id}/apply", json=body)


def test_replacing_a_route_line_is_logged(client, db, admin, segments):
    upload_id = preview(client)
    assert apply(client, upload_id).status_code == 200  # no body: today's behaviour
    assert one(db, "SELECT count(*) FROM kmz_groups") == 0
    assert one(db, "SELECT count(*) FROM data_edits WHERE field = 'route_line'") == 0  # first line, nothing replaced

    second_id = preview(client)
    assert apply(client, second_id).status_code == 200
    edit = db.execute(text("SELECT entity_id, old_value, new_value, upload_id FROM data_edits "
                           "WHERE field = 'route_line'")).one()
    assert edit.entity_id == segments[0]
    assert json.loads(edit.old_value)["type"] == "LineString"
    assert edit.new_value == f"kmz upload #{second_id}"
    assert edit.upload_id == second_id
