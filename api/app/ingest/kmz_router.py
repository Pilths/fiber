"""Admin KMZ upload: stage a preview of segment shapes, then apply."""
import io
import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.auth.deps import DB, Admin, require_admin
from app.ingest.kmz import DEFAULT_FOLDER, apply_upload, folder_tree, stage_preview
from app.ingest.upload_file import read_upload
from app.observability import logged_apply

router = APIRouter(prefix="/api/admin/kmz", dependencies=[Depends(require_admin)])


class KmzShaped(BaseModel):
    segment_id: int
    name: str
    km: float
    excel_km: float | None
    had_shape: bool


class KmzSkipped(BaseModel):
    segment_id: int | None
    name: str
    reason: str


class KmzRouteLineOut(BaseModel):
    key: str  # folder id and element index, stable until apply
    name: str
    folder_path: str
    suggested_segment_id: int | None
    suggested_by: Literal["title"] | None
    closest_segment_id: int | None = None  # a suggestion for a line with no matching title; never applied unasked
    closest_by: Literal["location", "folder"] | None = None
    same: bool = False  # the shape equals a route already stored on the segment
    duplicate: bool = False  # the same shape appeared earlier in the file (another folder)
    coords: list[list[float]] = []  # [lon, lat] thinned to at most PREVIEW_VERTICES, for the map preview


class KmzUploadOut(BaseModel):
    upload_id: int
    filename: str
    folder: str
    folders_found: list[str]
    lines: int
    block_reason: str | None  # set when nothing can be applied
    shaped: list[KmzShaped]
    skipped: list[KmzSkipped]
    route_lines: list[KmzRouteLineOut] = []


class KmzFolder(BaseModel):
    id: str
    name: str
    lines: int
    children: list["KmzFolder"]


class KmzFoldersOut(BaseModel):
    folders: list[KmzFolder]
    loose_lines: int


class KmzApplyRouteLine(BaseModel):
    key: str
    segment_id: int


class KmzApplyIn(BaseModel):
    route_segment_ids: list[int] | None = None  # None = every previewed route line
    route_lines: list[KmzApplyRouteLine] | None = None  # lines saved as drawn on their segment; replaces the title join


class KmzApplyOut(BaseModel):
    upload_id: int
    shaped: int
    route_lines_saved: int = 0


PREVIEW_VERTICES = 100


def preview_coords(geometry: dict) -> list[list[float]]:
    """The line's vertices (a MultiLineString's parts one after another), every Nth kept, always the last."""
    vertices = geometry["coordinates"]
    if geometry["type"] == "MultiLineString":
        vertices = [vertex for part in vertices for vertex in part]
    step = max(1, math.ceil(len(vertices) / PREVIEW_VERTICES))
    thinned = vertices[::step]
    if thinned[-1] != vertices[-1]:
        thinned.append(vertices[-1])
    return [[vertex[0], vertex[1]] for vertex in thinned]


def route_line_out(line: dict) -> KmzRouteLineOut:
    return KmzRouteLineOut(**line, coords=preview_coords(line["geometry"]))


def preview_from(upload_id: int, summary: dict) -> KmzUploadOut:
    return KmzUploadOut(
        upload_id=upload_id,
        filename=summary["filename"],
        folder=summary["folder"],
        folders_found=summary["folders_found"],
        lines=summary["lines"],
        block_reason=summary["block_reason"],
        shaped=[KmzShaped(**item) for item in summary["shaped"]],
        skipped=[KmzSkipped(**item) for item in summary["skipped"]],
        route_lines=[route_line_out(line) for line in summary.get("route_lines", [])],
    )


@router.post("/folders")
def folders(file: UploadFile) -> KmzFoldersOut:
    _, data = read_upload(file, ".kmz")
    try:
        tree, loose_lines = folder_tree(io.BytesIO(data))
    except ValueError as error:
        raise HTTPException(422, f"Cannot read the KMZ: {error}") from error
    return KmzFoldersOut(folders=tree, loose_lines=loose_lines)


@router.post("/uploads", status_code=201)
def upload(
    db: DB,
    admin: Admin,
    file: UploadFile,
    folder: Annotated[str, Form()] = DEFAULT_FOLDER,
    folder_ids: Annotated[list[str], Form()] = [],
) -> KmzUploadOut:
    name, data = read_upload(file, ".kmz")
    try:
        upload_id, summary = stage_preview(db, admin.id, name, data, folder, folder_ids)
    except ValueError as error:
        raise HTTPException(422, f"Cannot read the KMZ: {error}") from error
    return preview_from(upload_id, summary)


@router.post("/uploads/{upload_id}/apply")
def apply(db: DB, admin: Admin, upload_id: int, body: KmzApplyIn | None = None) -> KmzApplyOut:
    body = body or KmzApplyIn()
    line_choices = [line.model_dump() for line in body.route_lines or []]
    with logged_apply("kmz", upload_id, admin.id):
        result = apply_upload(db, admin.id, upload_id, body.route_segment_ids, line_choices)
        return KmzApplyOut(upload_id=upload_id, **result)
