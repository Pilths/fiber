"""KMZ groups: one group is one KML folder of elements the admin may attach to a segment or a site.

describe_groups gives each folder its default target for the preview (never a guess: a folder that is not named
like a site is "skip" and Needs review). check_choices validates what the admin picked and
save_groups writes it, in the caller's transaction. Every write is a data_edits row with the upload_id.
"""
import json

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.admin_edits.history import log_edits_for_user
from app.errors import Invalid

ACTIVE_SITES_SQL = "SELECT id, name FROM sites WHERE active"
TARGET_EXISTS_SQL = {
    "segment": "SELECT 1 FROM segments WHERE id = :id",
    "site": "SELECT 1 FROM sites WHERE id = :id",
}
INSERT_GROUP_SQL = """
INSERT INTO kmz_groups (upload_id, name, folder_path, segment_id, site_id, colour_mode, created_by)
VALUES (:upload_id, :name, :folder_path, :segment_id, :site_id, :colour_mode, :user_id)
RETURNING id
"""
INSERT_ELEMENT_SQL = """
INSERT INTO kmz_elements (group_id, name, kind, geom, kmz_style)
VALUES (:group_id, :name, :kind, ST_SetSRID(ST_GeomFromGeoJSON(:geometry), 4326), CAST(:style AS jsonb))
"""


def ids_by_name(db: Session, sql: str) -> dict[str, list[int]]:
    """Ids per lower-case trimmed name (a list, because two rows may share a name)."""
    found: dict[str, list[int]] = {}
    for row in db.execute(text(sql)):
        found.setdefault(row[1].strip().lower(), []).append(row[0])
    return found


def default_target(name: str, sites: dict) -> tuple[str, int | None, str, str | None]:
    """(target, target id, status, reason) from the folder name."""
    site_ids = sites.get(name.strip().lower(), [])
    if len(site_ids) > 1:
        return "skip", None, "Needs review", "the name matches more than one site"
    if site_ids:
        return "site", site_ids[0], "Ready", None
    return "skip", None, "Needs review", "pick a target"


def describe_groups(db: Session, raw_groups: list[dict]) -> list[dict]:
    """Add the default target and status to each group. Saves nothing."""
    sites = ids_by_name(db, ACTIVE_SITES_SQL)
    described = []
    for group in raw_groups:
        target, target_id, status, reason = default_target(group["name"], sites)
        if group["outside_malaysia"]:
            target, target_id, status, reason = "skip", None, "Needs review", "outside Malaysia"
        described.append({
            **group,
            "default_target": target,
            "default_target_id": target_id,
            "status": status,
            "reason": reason,
        })
    return described


def target_must_exist(db: Session, target: str, target_id: int) -> None:
    if db.execute(text(TARGET_EXISTS_SQL[target]), {"id": target_id}).first() is None:
        raise Invalid(f"{target} {target_id} not found")


def check_choices(db: Session, summary_groups: list[dict], choices: list[dict]) -> list[dict]:
    """Validate the admin's choices (nothing is written) and return the ones to save, each with its group.
    Choices on 'skip' and groups not listed are left out."""
    by_key = {group["key"]: group for group in summary_groups}
    seen_keys = set()
    to_save = []
    for choice in choices:
        group = by_key.get(choice["key"])
        if group is None:
            raise Invalid(f"unknown group {choice['key']}")
        if choice["key"] in seen_keys:
            raise Invalid(f"group {choice['key']} listed twice")
        seen_keys.add(choice["key"])
        target = choice["target"]
        if target == "skip":
            continue
        if group["outside_malaysia"]:
            raise Invalid(f"group '{group['name']}' is outside Malaysia and cannot be applied")
        target_id = choice.get("target_id")
        if target_id is None:
            raise Invalid(f"group '{group['name']}': pick a {target}")
        target_must_exist(db, target, target_id)
        to_save.append({**choice, "group": group})
    return to_save


def save_groups(db: Session, admin_id: int, upload_id: int, to_save: list[dict]) -> int:
    """Insert the groups and their elements. Returns the number of groups saved."""
    for choice in to_save:
        group = choice["group"]
        target = choice["target"]
        target_id = choice["target_id"]
        parameters = {
            "upload_id": upload_id,
            "name": group["name"],
            "folder_path": group["folder_path"],
            "segment_id": target_id if target == "segment" else None,
            "site_id": target_id if target == "site" else None,
            "colour_mode": choice["colour_mode"],
            "user_id": admin_id,
        }
        group_id = db.execute(text(INSERT_GROUP_SQL), parameters).scalar_one()
        for element in group["elements"]:
            db.execute(text(INSERT_ELEMENT_SQL), {
                "group_id": group_id,
                "name": element["name"],
                "kind": element["kind"],
                "geometry": json.dumps(element["geometry"]),
                "style": json.dumps(element["kmz_style"]),
            })
        edit = ("created", None, f"{target} {target_id}")
        log_edits_for_user(db, admin_id, "kmz_group", group_id, [edit], "", upload_id)
    return len(to_save)
