"""Capacity report: requested, reserved and in-use cores per segment, rolled up by region and route type.

Reads only. Counts are corrected for count-only reservations (no cores picked yet): their remaining cores are
Available in status_mix, so they are moved to Requested (pending) or Reserved (approved) here.
Only verified segments (verified_cores > 0) count in utilisation; cut segments count normally.
"""
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.inventory.service import list_segments

REGIONS: tuple[str | None, ...] = ("North", "Central", "South", "East Coast", None)
ROUTE_TYPES: tuple[str, ...] = ("Trunk", "Metro", "DC-DC", "DC-TOC")

COUNT_ONLY_SQL = """
SELECT u.segment_id, st.status, sum(u.remaining)::int AS remaining
FROM reservation_unassigned_v u
JOIN reservation_state_v st ON st.reservation_id = u.reservation_id
WHERE u.remaining > 0 AND u.segment_id IS NOT NULL
GROUP BY u.segment_id, st.status
"""


def route_group(segment: dict[str, Any]) -> str | None:
    """The one place that decides which route group a segment belongs to. Today: the type derived from the end sites."""
    return segment["route_type"]


def _count_only(db: Session) -> dict[int, dict[str, int]]:
    by_segment: dict[int, dict[str, int]] = {}
    for row in db.execute(text(COUNT_ONLY_SQL)).mappings():
        by_segment.setdefault(row["segment_id"], {})[row["status"]] = row["remaining"]
    return by_segment


def _counts(segment: dict[str, Any], count_only: dict[str, int]) -> dict[str, int]:
    """Verified cores split into available, requested, reserved and in use; all 0 when the segment is not verified."""
    verified = segment["verified_cores"] or 0
    if verified == 0:
        return {"available": 0, "requested": 0, "reserved": 0, "in_use": 0}
    mix = segment["status_mix"]
    pending = count_only.get("pending", 0)
    approved = count_only.get("approved", 0)
    return {
        "available": max(mix.get("Available", 0) - pending - approved, 0),
        "requested": mix.get("Requested", 0) + pending,
        "reserved": mix.get("Reserved", 0) + approved,
        "in_use": mix.get("In use", 0),
    }


# Per segment: the mean of each core's latest reading (a reading with no core counts as one core).
# Latest = same order as the loss service: tested_date (else created day), created_at, id.
LATEST_LOSS_SQL = """
SELECT segment_id, avg(loss_db) AS latest_db
FROM (
  SELECT DISTINCT ON (segment_id, coalesce(core_id, -1)) segment_id, loss_db
  FROM measurements
  ORDER BY segment_id, coalesce(core_id, -1),
           coalesce(tested_date, (created_at AT TIME ZONE 'Asia/Kuala_Lumpur')::date) DESC, created_at DESC, id DESC
) latest
GROUP BY segment_id
"""


def _utilisation(used: int, verified: int) -> float | None:
    if verified == 0:
        return None
    return round(used / verified * 100, 1)


def segment_report(db: Session) -> list[dict[str, Any]]:
    count_only = _count_only(db)
    loss = {row["segment_id"]: row["latest_db"] for row in db.execute(text(LATEST_LOSS_SQL)).mappings()}
    customers = _segment_customers(db)
    report = []
    for segment in list_segments(db, None, None, None):
        counts = _counts(segment, count_only.get(segment["id"], {}))
        verified = segment["verified_cores"] or 0
        used = counts["requested"] + counts["reserved"] + counts["in_use"]
        report.append({
            "segment_id": segment["id"],
            "site_a": segment["site_a"],
            "site_b": segment["site_b"],
            "region": segment["region"],
            "route_type": route_group(segment),
            "verified_cores": verified,
            "fiber_cut": segment["fiber_cut"],
            **counts,
            "utilisation_pct": _utilisation(used, verified),
            "distance_km": segment["distance_km"],
            "latest_db": loss.get(segment["id"]),
            "customer_ids": customers.get(segment["id"], []),
        })
    return report


def _loss_per_km(rows: list[dict[str, Any]]) -> tuple[Decimal | None, int]:
    """Sum of segment latest dB over sum of km, only for segments with a reading and a distance above 0."""
    usable = [r for r in rows if r["latest_db"] is not None and r["distance_km"] and r["distance_km"] > 0]
    if not usable:
        return None, 0
    total_km = sum((r["distance_km"] for r in usable), Decimal(0))
    total_db = sum((Decimal(r["latest_db"]) for r in usable), Decimal(0))
    return total_db / total_km, len(usable)


def _group(key: str | None, rows: list[dict[str, Any]]) -> dict[str, Any]:
    verified_rows = [r for r in rows if r["verified_cores"] > 0]
    sums = {name: sum(r[name] for r in verified_rows)
            for name in ("verified_cores", "available", "requested", "reserved", "in_use")}
    used = sums["requested"] + sums["reserved"] + sums["in_use"]
    loss_per_km, loss_segments = _loss_per_km(rows)
    return {
        "key": key,
        "segments": len(rows),
        "not_verified_segments": len(rows) - len(verified_rows),
        "cut_segments": sum(1 for r in rows if r["fiber_cut"]),
        **sums,
        "utilisation_pct": _utilisation(used, sums["verified_cores"]),
        "loss_per_km": loss_per_km,
        "loss_segments": loss_segments,
    }


def _cells(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One group per region x route type (empty ones too): the UI sums these for any focus."""
    return [{**_group(region, [r for r in rows if r["region"] == region and r["route_type"] == route_type]),
             "route_type": route_type}
            for region in REGIONS if region is not None for route_type in ROUTE_TYPES]


def capacity(db: Session) -> dict[str, Any]:
    rows = segment_report(db)
    return {"cells": _cells(rows), "segments": rows}


# One row per held core or per count-only core, with the customer of record: the latest 'corrected' customer
# on the reservation, else the reservation's own. Unit = core-segments (a core on a segment is one).
_HELD_FROM = """
FROM (
  SELECT h.reservation_id, c.segment_id, 1 AS n
  FROM core_holds h
  JOIN cores c ON c.id = h.core_id
  JOIN core_status_v v ON v.core_id = c.id
  JOIN segments sp ON sp.id = c.segment_id
  WHERE v.status IN ('Requested', 'Reserved', 'In use')
    AND (sp.verified_cores IS NULL OR c.number <= sp.verified_cores)
  UNION ALL
  SELECT reservation_id, segment_id, remaining AS n
  FROM reservation_unassigned_v
  WHERE remaining > 0 AND segment_id IS NOT NULL
) u
JOIN segments seg ON seg.id = u.segment_id
JOIN reservations r ON r.id = u.reservation_id
LEFT JOIN LATERAL (
  SELECT e.customer_id FROM reservation_events e
  WHERE e.reservation_id = r.id AND e.type = 'corrected' AND e.customer_id IS NOT NULL
  ORDER BY e.created_at DESC, e.id DESC LIMIT 1
) corr ON true
JOIN customers cust ON cust.id = COALESCE(corr.customer_id, r.customer_id)
"""
HOTSPOT_SQL = ("SELECT cust.id AS customer_id, cust.name, seg.region, sum(u.n)::int AS cores" + _HELD_FROM
               + "GROUP BY cust.id, cust.name, seg.region")
SEGMENT_CUSTOMERS_SQL = ("SELECT seg.id AS segment_id, array_agg(DISTINCT cust.id ORDER BY cust.id) AS customer_ids"
                         + _HELD_FROM + "GROUP BY seg.id")


def _segment_customers(db: Session) -> dict[int, list[int]]:
    return {row["segment_id"]: row["customer_ids"] for row in db.execute(text(SEGMENT_CUSTOMERS_SQL)).mappings()}


def customer_hotspots(db: Session) -> dict[str, Any]:
    """Cores held or requested per customer per region: rows sorted by total, row totals, column totals.

    `regions` are the columns; each row's and the totals' `counts` line up with them.
    """
    cells = list(db.execute(text(HOTSPOT_SQL)).mappings())
    present = {c["region"] for c in cells}
    regions: list[str | None] = [r for r in REGIONS if r is not None]
    regions += sorted(r for r in present if r is not None and r not in regions)
    if None in present:
        regions.append(None)
    by_customer: dict[int, dict[str, Any]] = {}
    for cell in cells:
        row = by_customer.setdefault(cell["customer_id"], {
            "customer_id": cell["customer_id"], "name": cell["name"], "counts": [0] * len(regions), "total": 0})
        row["counts"][regions.index(cell["region"])] += cell["cores"]
        row["total"] += cell["cores"]
    rows = sorted(by_customer.values(), key=lambda r: (r["total"], r["name"].lower(), r["customer_id"]))
    counts = [sum(r["counts"][i] for r in rows) for i in range(len(regions))]
    return {"regions": regions, "rows": rows, "totals": {"counts": counts, "total": sum(counts)}}
