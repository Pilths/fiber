from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import UserDefinedType


class Geometry(UserDefinedType):
    cache_ok = True

    def __init__(self, kind: str, srid: int = 4326):
        self.kind, self.srid = kind, srid

    def get_col_spec(self, **kw: Any) -> str:
        return f"geometry({self.kind},{self.srid})"


class Base(DeclarativeBase):
    pass


def _id() -> Mapped[int]:
    return mapped_column(BigInteger, primary_key=True, autoincrement=True)


def _fk(table: str, nullable: bool = False) -> Mapped[Any]:
    return mapped_column(BigInteger, ForeignKey(f"{table}.id"), nullable=nullable)


def _created() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


def _in(col: str, values: tuple[str, ...], name: str) -> CheckConstraint:
    return CheckConstraint(f"{col} IN ({', '.join(repr(v) for v in values)})", name=name)


def _pair_ix(name: str, unique: bool = False) -> Index:
    return Index(name, func.least(text("site_a_id"), text("site_b_id")),
                 func.greatest(text("site_a_id"), text("site_b_id")), unique=unique)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (_in("role", ("planner", "admin"), "users_role_ck"),)
    id: Mapped[int] = _id()
    username: Mapped[str] = mapped_column(Text, unique=True)
    display_name: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(Text)
    password_hash: Mapped[str | None] = mapped_column(Text)
    must_change_password: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = _created()


class Site(Base):
    __tablename__ = "sites"
    __table_args__ = (
        _in("kind", ("site", "building", "data_center", "toc"), "sites_kind_ck"),
        Index("sites_geom_gix", "geom", postgresql_using="gist"),
        Index("sites_name_trgm_ix", "name", postgresql_using="gin", postgresql_ops={"name": "gin_trgm_ops"}),
    )
    id: Mapped[int] = _id()
    name: Mapped[str] = mapped_column(Text, unique=True)
    kind: Mapped[str] = mapped_column(Text)
    geom: Mapped[Any] = mapped_column(Geometry("Point"), nullable=True)
    details: Mapped[Any] = mapped_column(JSONB, nullable=True)
    lrd_site_id: Mapped[int | None] = _fk("sites", True)
    active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    state: Mapped[str | None] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()


class Segment(Base):
    __tablename__ = "segments"
    __table_args__ = (
        Index("segments_site_a_id_ix", "site_a_id"),
        Index("segments_site_b_id_ix", "site_b_id"),
        CheckConstraint("site_a_id <> site_b_id", name="segments_sites_differ_ck"),
        _in("region", ("North", "Central", "South", "East Coast"), "segments_region_ck"),
        CheckConstraint("distance_km >= 0", name="segments_distance_ck"),
        CheckConstraint("cable_size > 0", name="segments_cable_size_ck"),
        _pair_ix("segments_site_pair_uq", unique=True),
    )
    id: Mapped[int] = _id()
    site_a_id: Mapped[int] = _fk("sites")
    site_b_id: Mapped[int] = _fk("sites")
    # ponytail: unused since route type is derived from the end sites (app/link_type.py); drop in a later migration
    region: Mapped[str | None] = mapped_column(Text)
    route: Mapped[str | None] = mapped_column(Text)
    section: Mapped[str | None] = mapped_column(Text)
    distance_km: Mapped[Decimal | None] = mapped_column(Numeric(10, 3))
    survey_cores: Mapped[int | None] = mapped_column(Integer)
    cable_size: Mapped[int] = mapped_column(Integer, server_default=text("144"))
    fiber_cut: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))  # whole cable out; set by an admin
    created_at: Mapped[datetime] = _created()


class Route(Base):
    __tablename__ = "routes"
    __table_args__ = (
        Index("routes_site_a_id_ix", "site_a_id"),
        Index("routes_site_b_id_ix", "site_b_id"),
        CheckConstraint("site_a_id <> site_b_id", name="routes_sites_differ_ck"),
        _pair_ix("routes_site_pair_ix"),
    )
    id: Mapped[int] = _id()
    site_a_id: Mapped[int] = _fk("sites")
    site_b_id: Mapped[int] = _fk("sites")
    geom: Mapped[Any] = mapped_column(Geometry("LineString"), nullable=True)
    created_at: Mapped[datetime] = _created()


class RouteSpan(Base):
    __tablename__ = "route_segments"
    __table_args__ = (
        UniqueConstraint("route_id", "position"),
        Index("route_segments_segment_id_ix", "segment_id"),
    )
    route_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("routes.id"), primary_key=True)
    segment_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("segments.id"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)


class Port(Base):
    __tablename__ = "ports"
    __table_args__ = (UniqueConstraint("site_id", "port_id", name="ports_site_port_key"),)
    id: Mapped[int] = _id()
    port_id: Mapped[str] = mapped_column(Text)
    site_id: Mapped[int] = _fk("sites")


class Core(Base):
    __tablename__ = "cores"
    __table_args__ = (
        UniqueConstraint("segment_id", "number"),
        Index("cores_port_a_id_ix", "port_a_id"),
        Index("cores_port_b_id_ix", "port_b_id"),
    )
    id: Mapped[int] = _id()
    segment_id: Mapped[int] = _fk("segments")
    number: Mapped[int] = mapped_column(Integer)
    port_a_id: Mapped[int | None] = _fk("ports", True)
    port_b_id: Mapped[int | None] = _fk("ports", True)
    in_use: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (Index("customers_name_lower_uq", func.lower(text("name")), unique=True),)
    id: Mapped[int] = _id()
    name: Mapped[str] = mapped_column(Text)
    created_by: Mapped[int | None] = _fk("users", True)
    created_at: Mapped[datetime] = _created()


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        Index("reservations_customer_id_ix", "customer_id"),
        Index("reservations_planner_id_ix", "planner_id"),
        Index("reservations_unassigned_segment_id_ix", "unassigned_segment_id"),
        _in("fiber_monitored", ("Y", "N", "WIP"), "reservations_fiber_monitored_ck"),
        CheckConstraint("unassigned_cores >= 0", name="reservations_unassigned_ck"),
        CheckConstraint(
            "unassigned_cores = 0 OR unassigned_segment_id IS NOT NULL",
            name="reservations_unassigned_segment_ck",
        ),
    )
    id: Mapped[int] = _id()
    customer_id: Mapped[int] = _fk("customers")
    planner_id: Mapped[int] = _fk("users")
    planned_date: Mapped[date | None] = mapped_column(Date)
    is_new_customer: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    imported: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = _created()
    group_label: Mapped[str | None] = mapped_column(Text)
    additional: Mapped[bool | None] = mapped_column(Boolean)
    cv_ready_date: Mapped[date | None] = mapped_column(Date)
    contractor: Mapped[str | None] = mapped_column(Text)
    remark: Mapped[str | None] = mapped_column(Text)
    srf_id: Mapped[str | None] = mapped_column(Text)
    opportunity_id: Mapped[str | None] = mapped_column(Text)
    port_info_raw: Mapped[str | None] = mapped_column(Text)
    monitoring_code: Mapped[str | None] = mapped_column(Text)
    fiber_monitored: Mapped[str | None] = mapped_column(Text)
    unassigned_cores: Mapped[int] = mapped_column(Integer, server_default=text("0"))  # set at INSERT only
    unassigned_segment_id: Mapped[int | None] = _fk("segments", True)


class ReservationCore(Base):
    __tablename__ = "reservation_cores"
    __table_args__ = (
        Index("reservation_cores_core_id_ix", "core_id"),
    )
    reservation_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("reservations.id"), primary_key=True)
    core_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cores.id"), primary_key=True)


EVENT_TYPES = ("requested", "approved", "rejected", "withdrawn", "kept", "release_requested",
               "released", "release_declined", "corrected", "assigned", "in_service", "service_undone")


class ReservationEvent(Base):
    __tablename__ = "reservation_events"
    __table_args__ = (
        Index("reservation_events_user_id_ix", "user_id"),
        _in("type", EVENT_TYPES, "reservation_events_type_ck"),
        CheckConstraint("type = 'corrected' OR (customer_id IS NULL AND planned_date IS NULL)",
                        name="reservation_events_correction_ck"),
        CheckConstraint("type <> 'corrected' OR customer_id IS NOT NULL OR planned_date IS NOT NULL",
                        name="reservation_events_corrected_ck"),
        Index("reservation_events_res_created_ix", "reservation_id", "created_at"),
    )
    id: Mapped[int] = _id()
    reservation_id: Mapped[int] = _fk("reservations")
    type: Mapped[str] = mapped_column(Text)
    user_id: Mapped[int] = _fk("users")
    remarks: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created()
    customer_id: Mapped[int | None] = _fk("customers", True)
    planned_date: Mapped[date | None] = mapped_column(Date)


class ReleaseCore(Base):
    __tablename__ = "release_cores"
    __table_args__ = (
        Index("release_cores_core_id_ix", "core_id"),
    )
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("reservation_events.id"), primary_key=True)
    core_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cores.id"), primary_key=True)


class AssignCore(Base):
    __tablename__ = "assign_cores"
    __table_args__ = (
        Index("assign_cores_core_id_ix", "core_id"),
    )
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("reservation_events.id"), primary_key=True)
    core_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cores.id"), primary_key=True)


class ServiceCore(Base):
    __tablename__ = "service_cores"
    __table_args__ = (
        Index("service_cores_core_id_ix", "core_id"),
    )
    event_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("reservation_events.id"), primary_key=True)
    core_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cores.id"), primary_key=True)


class CoreHold(Base):
    __tablename__ = "core_holds"
    __table_args__ = (
        Index("core_holds_reservation_id_ix", "reservation_id"),
    )
    core_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("cores.id"), primary_key=True)
    reservation_id: Mapped[int] = _fk("reservations")


class Upload(Base):
    __tablename__ = "uploads"
    __table_args__ = (
        _in("kind", ("excel", "kmz", "site_master", "segment_list", "data_file"), "uploads_kind_ck"),
        _in("status", ("staged", "confirmed", "discarded"), "uploads_status_ck"),
    )
    id: Mapped[int] = _id()
    user_id: Mapped[int] = _fk("users")
    filename: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default="staged")
    summary: Mapped[Any] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = _created()
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class KmzGroup(Base):
    """One kept KML folder; belongs to exactly one segment or one site. Hidden with hidden_at, never deleted."""

    __tablename__ = "kmz_groups"
    __table_args__ = (
        CheckConstraint("num_nonnulls(segment_id, site_id) = 1", name="kmz_groups_one_target_ck"),
        _in("colour_mode", ("theme", "kmz"), "kmz_groups_colour_mode_ck"),
        CheckConstraint("NOT route OR segment_id IS NOT NULL", name="kmz_groups_route_needs_segment"),
        Index("kmz_groups_upload_id_ix", "upload_id"),
        Index("kmz_groups_segment_id_ix", "segment_id"),
        Index("kmz_groups_site_id_ix", "site_id"),
        Index("kmz_groups_hidden_by_ix", "hidden_by"),
        Index("kmz_groups_created_by_ix", "created_by"),
    )
    id: Mapped[int] = _id()
    upload_id: Mapped[int] = _fk("uploads")
    name: Mapped[str] = mapped_column(Text)
    folder_path: Mapped[str] = mapped_column(Text)
    segment_id: Mapped[int | None] = _fk("segments", True)
    site_id: Mapped[int | None] = _fk("sites", True)
    colour_mode: Mapped[str] = mapped_column(Text, server_default="theme")
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hidden_by: Mapped[int | None] = _fk("users", True)
    created_by: Mapped[int] = _fk("users")
    created_at: Mapped[datetime] = _created()
    route: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))


class KmzElement(Base):
    """One point, line or area of a KmzGroup."""

    __tablename__ = "kmz_elements"
    __table_args__ = (
        _in("kind", ("point", "line", "area"), "kmz_elements_kind_ck"),
        Index("kmz_elements_group_id_ix", "group_id"),
        Index("kmz_elements_geom_ix", "geom", postgresql_using="gist"),
    )
    id: Mapped[int] = _id()
    group_id: Mapped[int] = _fk("kmz_groups")
    name: Mapped[str] = mapped_column(Text, server_default="")
    kind: Mapped[str] = mapped_column(Text)
    geom: Mapped[Any] = mapped_column(Geometry("Geometry"))
    kmz_style: Mapped[Any] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))


class UploadRow(Base):
    __tablename__ = "upload_rows"
    __table_args__ = (
        Index("upload_rows_upload_id_ix", "upload_id"),
        _in(
            "row_group",
            ("new", "changed", "conflict", "missing", "rejected", "needs_review", "unchanged"),
            "upload_rows_group_ck",
        ),
        _in("status", ("ready", "needs_review", "rejected"), "upload_rows_status_ck"),
    )
    id: Mapped[int] = _id()
    upload_id: Mapped[int] = _fk("uploads")
    row_group: Mapped[str] = mapped_column(Text)
    entity: Mapped[str] = mapped_column(Text)
    payload: Mapped[Any] = mapped_column(JSONB)
    warnings: Mapped[Any] = mapped_column(JSONB, nullable=True)
    sheet: Mapped[str | None] = mapped_column(Text)
    row_number: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    raw: Mapped[Any] = mapped_column(JSONB, nullable=True)


class Measurement(Base):
    __tablename__ = "measurements"
    __table_args__ = (
        Index("measurements_segment_created_ix", "segment_id", "created_at"),
        Index("measurements_core_ix", "core_id"),
    )
    id: Mapped[int] = _id()
    segment_id: Mapped[int] = _fk("segments")
    loss_db: Mapped[Decimal] = mapped_column(Numeric(8, 3))
    tested_on: Mapped[date | None] = mapped_column(Date)
    upload_id: Mapped[int | None] = _fk("uploads", True)
    created_at: Mapped[datetime] = _created()
    test_method: Mapped[str | None] = mapped_column(Text)
    field_team: Mapped[str | None] = mapped_column(Text)
    core_id: Mapped[int | None] = _fk("cores", True)
    created_by: Mapped[int | None] = _fk("users", True)


class DataEdit(Base):
    __tablename__ = "data_edits"
    __table_args__ = (
        Index("data_edits_entity_ix", "entity", "entity_id", "field", "created_at"),
        Index("data_edits_upload_id_ix", "upload_id"),
    )
    id: Mapped[int] = _id()
    entity: Mapped[str] = mapped_column(Text)
    entity_id: Mapped[int] = mapped_column(BigInteger)
    field: Mapped[str] = mapped_column(Text)
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)
    remarks: Mapped[str | None] = mapped_column(Text)
    user_id: Mapped[int] = _fk("users")
    upload_id: Mapped[int | None] = _fk("uploads", nullable=True)  # empty = a dashboard edit
    created_at: Mapped[datetime] = _created()


class JobRun(Base):
    __tablename__ = "job_runs"
    job_name: Mapped[str] = mapped_column(Text, primary_key=True)
    run_date: Mapped[date] = mapped_column(Date, primary_key=True)
    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LoginSession(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(Text, primary_key=True)  # SHA-256 hex of the cookie token
    user_id: Mapped[int] = _fk("users")
    created_at: Mapped[datetime] = _created()
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    __table_args__ = (Index("sessions_user_ix", "user_id"),)
