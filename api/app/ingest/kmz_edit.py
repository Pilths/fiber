"""Admin edits of KMZ groups. Nothing is deleted: hide a group.

Each changed field is one data_edits row with no upload_id (a dashboard edit). Callers pass the admin id.
"""
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.admin_edits.history import bool_text, log_edits_for_user
from app.errors import Invalid, NotFound
from app.ingest.kmz_groups import target_must_exist

GROUP_FOR_UPDATE_SQL = """
SELECT id, name, colour_mode, hidden_at, hidden_by, segment_id, site_id, route
FROM kmz_groups WHERE id = :group_id
FOR UPDATE
"""
SET_GROUP_SQL = """
UPDATE kmz_groups
SET name = :name, colour_mode = :colour_mode, segment_id = :segment_id, site_id = :site_id,
    hidden_at = :hidden_at, hidden_by = :hidden_by
WHERE id = :group_id
"""
LIST_GROUPS_SQL = """
SELECT g.id, g.name, g.folder_path, g.colour_mode, g.hidden_at, g.segment_id, g.site_id,
       u.id AS upload_id, u.filename, u.created_at AS upload_created_at,
       count(e.id) FILTER (WHERE e.kind = 'line') AS lines,
       count(e.id) FILTER (WHERE e.kind = 'area') AS areas,
       count(e.id) FILTER (WHERE e.kind = 'point') AS points
FROM kmz_groups g
JOIN uploads u ON u.id = g.upload_id
LEFT JOIN kmz_elements e ON e.group_id = g.id
WHERE {column} = :target_id
GROUP BY g.id, u.id
ORDER BY g.id
"""
GROUP_COLUMNS = {"segment_id": "g.segment_id", "site_id": "g.site_id"}


def target_text(row) -> str:
    for kind in ("segment", "site"):
        if row[f"{kind}_id"] is not None:
            return f"{kind} {row[f'{kind}_id']}"
    return ""


def group_out(db: Session, group_id: int) -> dict:
    return list_groups_where(db, "g.id", group_id)[0]


def list_groups_where(db: Session, column: str, value: int) -> list[dict]:
    rows = db.execute(text(LIST_GROUPS_SQL.format(column=column)), {"target_id": value}).mappings()
    groups = []
    for row in rows:
        kind = "segment" if row["segment_id"] is not None else "site"
        groups.append({
            "id": row["id"],
            "name": row["name"],
            "folder_path": row["folder_path"],
            "counts": {"lines": row["lines"], "areas": row["areas"], "points": row["points"]},
            "colour_mode": row["colour_mode"],
            "hidden": row["hidden_at"] is not None,
            "hidden_at": row["hidden_at"],
            "target": {"kind": kind, "id": row[f"{kind}_id"]},
            "upload": {"id": row["upload_id"], "filename": row["filename"], "created_at": row["upload_created_at"]},
        })
    return groups


def groups_for(db: Session, segment_id: int | None, site_id: int | None) -> list[dict]:
    given = {"segment_id": segment_id, "site_id": site_id}
    given = {column: value for column, value in given.items() if value is not None}
    if len(given) != 1:
        raise Invalid("give exactly one of segment_id, site_id")
    [(column, value)] = given.items()
    return list_groups_where(db, GROUP_COLUMNS[column], value)


def edit_group(db: Session, admin_id: int, group_id: int, changes: dict, remarks: str) -> dict:
    """changes holds only the fields the caller sent: name, hidden, colour_mode, target."""
    row = db.execute(text(GROUP_FOR_UPDATE_SQL), {"group_id": group_id}).mappings().first()
    if row is None:
        raise NotFound("KMZ group not found")
    values = {
        "group_id": group_id,
        "name": row["name"],
        "colour_mode": row["colour_mode"],
        "segment_id": row["segment_id"],
        "site_id": row["site_id"],
        "hidden_at": row["hidden_at"],
        "hidden_by": row["hidden_by"],
    }
    edits = []
    if "name" in changes:
        name = (changes["name"] or "").strip()
        if not name:
            raise Invalid("name cannot be empty")
        if name != row["name"]:
            edits.append(("name", row["name"], name))
            values["name"] = name
    if changes.get("colour_mode") is not None and changes["colour_mode"] != row["colour_mode"]:
        edits.append(("colour_mode", row["colour_mode"], changes["colour_mode"]))
        values["colour_mode"] = changes["colour_mode"]
    target = changes.get("target")
    if target is not None:
        if row["route"] and target["kind"] != "segment":
            raise Invalid("a route line can move only to another segment")
        target_must_exist(db, target["kind"], target["id"])
        old_target = target_text(row)
        new_target = f"{target['kind']} {target['id']}"
        if new_target != old_target:
            edits.append(("target", old_target, new_target))
            for kind in ("segment", "site"):
                values[f"{kind}_id"] = target["id"] if kind == target["kind"] else None
    hidden = changes.get("hidden")
    if hidden is not None and hidden != (row["hidden_at"] is not None):
        edits.append(("hidden", bool_text(not hidden), bool_text(hidden)))
        values["hidden_at"] = datetime.now(timezone.utc) if hidden else None
        values["hidden_by"] = admin_id if hidden else None
    if edits:
        db.execute(text(SET_GROUP_SQL), values)
        log_edits_for_user(db, admin_id, "kmz_group", group_id, edits, remarks)
    return group_out(db, group_id)
