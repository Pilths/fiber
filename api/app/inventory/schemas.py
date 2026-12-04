from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, PlainSerializer

CoreStatus = Literal["Available", "Requested", "Reserved", "In use"]


class SearchResult(BaseModel):
    type: Literal["customer", "segment", "core"]
    label: str
    segment_id: int | None = None
    core_id: int | None = None
    customer_id: int | None = None  # set for customer results


class SegmentSummary(BaseModel):
    id: int
    site_a: str
    site_b: str
    site_a_kind: str  # sites.kind: site, data_center, toc, ...
    site_b_kind: str
    route_type: str | None
    region: str | None
    route: str | None
    section: str | None
    distance_km: Decimal | None
    free_cores: int  # Available cores
    status_mix: dict[str, int]
    survey_cores: int | None  # cores found at the onsite survey; None = not surveyed (no cells, not bookable)
    cable_size: int
    not_surveyed: int | None  # cable_size - survey_cores
    unassigned_reserved: int  # cores reserved by count only, ports not assigned yet
    free_to_reserve: int  # free_cores - unassigned_reserved (0 when not surveyed or cut)
    fiber_cut: bool  # whole cable out; cannot be booked or routed until an admin restores it
    health: Literal["free", "full", "cut", "not_verified"]


class CoreDetail(BaseModel):
    id: int
    number: int
    status: CoreStatus
    customer: str | None
    planned_date: date | None
    port_a: str | None
    port_b: str | None
    reservation_id: int | None = None  # holder, when the core is held
    stale: bool = False
    stale_since: date | None = None  # date the 3-month stale clock started (latest keep, else approval)
    srf_id: str | None = None
    opportunity_id: str | None = None
    planner: str | None = None  # display name of the planner who made the reservation
    age_days: int | None = None  # days since requested (Asia/Kuala_Lumpur dates)
    requested_at: datetime | None = None  # reservation created_at
    approved_at: datetime | None = None  # latest 'approved' event of the holding reservation


class Owner(BaseModel):
    id: int
    username: str
    display_name: str


class Holder(BaseModel):
    reservation_id: int
    customer: str
    planned_date: date | None
    state: Literal["requested", "approved", "release_requested"]
    stale: bool
    stale_since: date | None
    srf_id: str | None = None
    opportunity_id: str | None = None
    planner: str | None = None
    age_days: int
    owner: Owner
    is_mine: bool
    actions: list[str]  # what the viewer may do on this reservation (reservations/actions.py)


class CoreHolderDetail(BaseModel):
    core_id: int
    number: int
    segment_id: int
    segment_name: str
    status: CoreStatus
    port_a: str | None
    port_b: str | None
    hidden: Literal[False] = False
    holder: Holder | None


class UnassignedHold(BaseModel):
    reservation_id: int
    customer: str | None
    remaining: int
    planned_date: date | None
    srf_id: str | None = None
    opportunity_id: str | None = None
    planner: str | None = None
    age_days: int


class SegmentDetail(SegmentSummary):
    cores: list[CoreDetail]
    unassigned: list[UnassignedHold] = []


class Customer(BaseModel):
    id: int
    name: str


class CustomerCreate(BaseModel):
    name: str
    confirm_new: bool = False


class CustomerResult(BaseModel):
    """created=False with similar names means: resend with confirm_new=true to create it anyway."""
    created: bool
    customer: Customer | None
    similar: list[Customer]


class SegmentUsage(BaseModel):
    segment_id: int
    used_cores: int


class ReservationUsage(BaseModel):
    reservation_id: int
    srf_id: str | None
    planned_date: date | None
    used_cores: int
    segments: list[SegmentUsage]


class CustomerUsage(BaseModel):
    customer_id: int
    name: str
    segments: list[SegmentUsage]
    reservations: list[ReservationUsage]


class CapacityCounts(BaseModel):
    verified_cores: int
    available: int
    requested: int  # specific cores Requested + count-only cores of pending reservations
    reserved: int  # specific cores Reserved + count-only cores of approved reservations
    in_use: int
    utilisation_pct: float | None  # (requested + reserved + in_use) / verified_cores; None when no verified cores


class CapacitySegment(CapacityCounts):
    segment_id: int
    site_a: str
    site_b: str
    region: str | None
    route_type: str | None
    fiber_cut: bool
    distance_km: float | None
    latest_db: float | None  # mean over cores of each core's latest reading; None without readings
    customer_ids: list[int]  # customers holding or requesting cores on this segment


class CapacityGroup(CapacityCounts):
    key: str | None  # region
    route_type: str  # one group per region x route type
    segments: int
    not_verified_segments: int
    cut_segments: int
    loss_per_km: Annotated[Decimal, PlainSerializer(lambda v: round(float(v), 3), return_type=float,
                                                    when_used="json")] | None
    loss_segments: int  # segments behind loss_per_km (a measured dB and a distance above 0)


class Capacity(BaseModel):
    cells: list[CapacityGroup]
    segments: list[CapacitySegment]


class HotspotRow(BaseModel):
    customer_id: int
    name: str
    counts: list[int]  # core-segments per entry of `regions`
    total: int


class HotspotTotals(BaseModel):
    counts: list[int]
    total: int


class Hotspots(BaseModel):
    regions: list[str | None]  # columns; None = no region
    rows: list[HotspotRow]  # sorted by total, biggest first
    totals: HotspotTotals
