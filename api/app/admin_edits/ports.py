"""Core ports, one core at a time (typed by hand; the reservation upload does not import ports)."""
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.errors import NotFound, Conflict, Invalid
from app.admin_edits.history import log_edits
from app.auth.deps import DB, Admin, CurrentUser
from app.ingest.reservation_import import port
from app.inventory import service as inventory
from app.inventory.schemas import CoreHolderDetail
from app.port_label import LABEL_HELP, normalize_port_label
from app.reservations.schemas import Remarks

router = APIRouter()

CORE_PORTS_SQL = """
SELECT c.segment_id, c.port_a_id, c.port_b_id, s.site_a_id, s.site_b_id
FROM cores c JOIN segments s ON s.id = c.segment_id WHERE c.id = :core_id
"""
PORT_SITE_SQL = """
SELECT p.site_id, a.name AS name_a, b.name AS name_b
FROM ports p, cores c
JOIN segments s ON s.id = c.segment_id
JOIN sites a ON a.id = s.site_a_id
JOIN sites b ON b.id = s.site_b_id
WHERE p.id = :port_row_id AND c.id = :core_id
"""
CORE_HELD_SQL = "SELECT 1 FROM core_holds WHERE core_id = :core_id"
LOCK_SEGMENT_SQL = "SELECT id FROM segments WHERE id = :segment_id FOR UPDATE"
PORT_LABEL_SQL = "SELECT port_id FROM ports WHERE id = :port_row_id"
PORT_OWNERS_SQL = """
SELECT p.port_id AS label, c.id AS core_id, c.number, c.segment_id, a.name || ' - ' || b.name AS segment
FROM ports p
JOIN cores c ON p.id IN (c.port_a_id, c.port_b_id)
JOIN segments s ON s.id = c.segment_id
JOIN sites a ON a.id = s.site_a_id
JOIN sites b ON b.id = s.site_b_id
WHERE p.site_id = :site_id AND p.port_id = ANY(CAST(:labels AS text[]))
"""
SET_CORE_PORT_SQL = {
    "port_a": "UPDATE cores SET port_a_id = :port_row_id WHERE id = :core_id",
    "port_b": "UPDATE cores SET port_b_id = :port_row_id WHERE id = :core_id",
}


# ---------- core ports (typed by hand; the reservation upload does not import ports) ----------

PORT_ENDS = ("port_a", "port_b")
HELD_REMARKS_TEXT = "Remarks are required to change the ports of a held core."

class CorePortsBody(BaseModel):
    # Label at the segment's first site; null or empty clears it; not sent = untouched.
    port_a: str | None = None
    # Label at the segment's second site.
    port_b: str | None = None
    remarks: Remarks = ""


def _port_label(db: Session, port_row_id: int | None) -> str | None:
    if not port_row_id:
        return None
    return db.execute(text(PORT_LABEL_SQL), {"port_row_id": port_row_id}).scalar_one_or_none()


def _port_for_site(db: Session, label: str, site_id: int) -> int:
    """The port row for a label at this site, made if new; the same label may exist at other sites."""
    return port(db, {}, label, site_id)


def _canonical_label(typed: str | None) -> str | None:
    """Empty means clear; anything else must be an FDF or ODF port, saved in canonical form."""
    text_value = (typed or "").strip()
    if not text_value:
        return None
    label = normalize_port_label(text_value)
    if label is None:
        raise Invalid(f"{text_value} is not a port label. {LABEL_HELP}")
    return label


def _refuse_port_outside_segment(db: Session, port_row_id: int, label: str, core_id: int, site_id: int) -> None:
    """A core's A port is at the segment's site A and its B port at site B; any other site is refused."""
    port_site_id, name_a, name_b = db.execute(
        text(PORT_SITE_SQL), {"port_row_id": port_row_id, "core_id": core_id}
    ).one()
    if port_site_id != site_id:
        raise Invalid(f"Port {label} is not at {name_a} or {name_b}")


def _refuse_label_on_other_core(db: Session, label: str, site_id: int, core_id: int) -> None:
    """A port label is one physical port per site, so only one core may hold it."""
    owners = _owners_by_label(db, site_id, [label]).get(label, [])
    for owner in owners:
        if owner["core_id"] != core_id:
            raise Conflict(f"{label} is on core {owner['number']} of {owner['segment']}")


def _write_core_ports(
    db: Session, user: CurrentUser, core_id: int, wanted: dict[str, str | None], remarks: str,
) -> bool:
    """Set the wanted labels on one core (field name -> label, empty or None clears) and log each change.

    Does not commit; returns whether anything changed.
    """
    segment_id, current_a, current_b, site_a, site_b = db.execute(
        text(CORE_PORTS_SQL), {"core_id": core_id}
    ).one()
    current = {"port_a": (current_a, site_a), "port_b": (current_b, site_b)}
    edits: list[tuple[str, Any, Any]] = []
    new_port_ids: dict[str, int | None] = {}
    for field_name, typed in wanted.items():
        current_row_id, site_id = current[field_name]
        label = _canonical_label(typed)
        old = _port_label(db, current_row_id)
        if label == old:
            continue
        if label is None:
            new_port_ids[field_name] = None
        else:
            _refuse_label_on_other_core(db, label, site_id, core_id)
            port_row_id = _port_for_site(db, label, site_id)
            _refuse_port_outside_segment(db, port_row_id, label, core_id, site_id)
            new_port_ids[field_name] = port_row_id
        edits.append((field_name, old, label))
    if edits and not remarks.strip() and db.execute(text(CORE_HELD_SQL), {"core_id": core_id}).first():
        raise Invalid(HELD_REMARKS_TEXT)
    for field_name, port_row_id in new_port_ids.items():
        db.execute(text(SET_CORE_PORT_SQL[field_name]), {"port_row_id": port_row_id, "core_id": core_id})
    if edits:
        log_edits(db, user, "core", core_id, edits, remarks)
    return bool(edits)


@router.post("/cores/{core_id}/ports")
def set_core_ports(db: DB, admin: Admin, core_id: int, body: CorePortsBody) -> CoreHolderDetail:
    found = db.execute(text(CORE_PORTS_SQL), {"core_id": core_id}).first()
    if found is None:
        raise NotFound("Core not found")
    db.execute(text(LOCK_SEGMENT_SQL), {"segment_id": found[0]})
    wanted = {end: getattr(body, end) for end in PORT_ENDS if end in body.model_fields_set}
    if _write_core_ports(db, admin, core_id, wanted, body.remarks):
        db.commit()
    core = inventory.get_core(db, core_id, admin)
    if core is None:
        raise NotFound("Core not found")
    return core


def _owners_by_label(db: Session, site_id: int, labels: list[str]) -> dict[str, list[Any]]:
    owners: dict[str, list[Any]] = {}
    if not labels:
        return owners
    rows = db.execute(text(PORT_OWNERS_SQL), {"site_id": site_id, "labels": labels}).mappings()
    for row in rows:
        owners.setdefault(row["label"], []).append(row)
    return owners
