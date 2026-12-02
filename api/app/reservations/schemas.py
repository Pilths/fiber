from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.loss.schemas import Db

# Remarks are optional (owner decision, 5 Nov 2026); a blank one is stored as NULL.
Remarks = Annotated[str, StringConstraints(strip_whitespace=True)]
# SRF ID and Opportunity ID are required on a dashboard reservation (owner decision, 30 Nov 2026).
RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Status = Literal["pending", "rejected", "withdrawn", "approved", "ended"]


class ReservationCreate(BaseModel):
    customer_id: int
    planned_date: date | None = None
    cores: list[int] = Field(min_length=1)
    srf_id: RequiredText
    opportunity_id: RequiredText


class CoreIds(BaseModel):
    cores: list[int] = Field(default_factory=list)


class ReleaseRequestBody(CoreIds):
    remarks: Remarks = ""


class RemarksBody(BaseModel):
    remarks: Remarks = ""


class CorrectBody(BaseModel):
    remarks: Remarks = ""
    customer_id: int | None = None
    planned_date: date | None = None
    cores: list[int] | None = None  # always refused: cores are released and requested again


class ResCore(BaseModel):
    core_id: int
    number: int
    segment_id: int
    segment: str
    held: bool  # False once released
    in_service: bool  # held and marked In service by an admin
    port_a: str | None
    port_b: str | None
    calculated_db: Db | None  # segment formula, same for every core; None without a distance
    measured_db: Db | None  # latest reading of this core; None when untested


class ReservationOut(BaseModel):
    id: int
    customer_id: int
    customer: str
    planner_id: int
    planner: str
    planned_date: date | None
    status: Status
    last_event: str | None
    last_event_at: datetime | None
    last_remarks: str | None  # rejection or declined-release remarks
    awaiting: Literal["approval", "release"] | None  # what an admin has to decide
    age_days: int  # days since the last event (Asia/Kuala_Lumpur dates)
    stale: bool
    unassigned_cores: int  # count-only reservation: cores wanted, ports not assigned
    remaining_unassigned: int
    unassigned_segment: str | None
    unassigned_segment_id: int | None
    is_new_customer: bool
    imported: bool
    srf_id: str | None
    opportunity_id: str | None
    created_at: datetime
    cores: list[ResCore]
    release_requested_cores: list[int]
    release_request_remarks: str | None  # remarks of the waiting release request
    actions: list[str]  # what the viewer may do now (see actions.py)


class NeedsReviewItem(BaseModel):
    kind: Literal["stale", "release_requested", "fiber_cut"]
    detail: str
    reservation: ReservationOut


class Bell(BaseModel):
    approvals: int
    needs_review: int
    total: int  # distinct reservations in either list
