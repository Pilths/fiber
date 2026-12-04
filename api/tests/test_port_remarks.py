"""A port change on a held core needs remarks; an Available core does not."""
import pytest
from sqlalchemy import text

from tests.test_reservations import H, book, build


@pytest.fixture
def w(db):
    return build(db)


def set_ports(client, core, **body):
    return client.post(f"/api/admin/cores/{core}/ports", json=body, headers=H("admin1"))


def port_edits(db, core):
    sql = "SELECT remarks FROM data_edits WHERE entity = 'core' AND entity_id = :c AND field = 'port_a'"
    return list(db.execute(text(sql), {"c": core}).scalars())


def test_available_core_needs_no_remarks(client, w, db):
    core = w["c1"][1]
    assert set_ports(client, core, port_a="ODF1-P1").status_code == 200
    assert port_edits(db, core) == [None]


def test_held_core_refuses_blank_remarks_and_writes_nothing(client, w, db):
    core = w["c1"][1]
    assert book(client, w, [core]).status_code == 200
    for blank in ("", "   "):
        refused = set_ports(client, core, port_a="ODF1-P1", remarks=blank)
        assert refused.status_code == 422 and "Remarks are required" in refused.text
    assert port_edits(db, core) == []
    assert db.execute(text("SELECT port_a_id FROM cores WHERE id = :c"), {"c": core}).scalar() is None


def test_held_core_with_remarks_saves_and_logs_them(client, w, db):
    core = w["c1"][1]
    book(client, w, [core])
    assert set_ports(client, core, port_a="ODF1-P1", remarks="patched to rack 4").status_code == 200
    assert port_edits(db, core) == ["patched to rack 4"]
    # nothing changes, so no remarks are needed
    assert set_ports(client, core, port_a="ODF1-P1").status_code == 200
