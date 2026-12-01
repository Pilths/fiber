import type { components } from "@/api/schema";

export type CapacityGroup = components["schemas"]["CapacityGroup"];
export type CapacitySegment = components["schemas"]["CapacitySegment"];

export type Hotspots = components["schemas"]["Hotspots"];

// The bottom cards share this fixed height; their content scrolls inside it.
export const CARD_HEIGHT = "flex h-[33rem] flex-col";

export const DONUT_REGIONS = ["North", "Central", "South", "East Coast"];
export const ROUTE_TYPES = ["Trunk", "Metro", "DC-DC", "DC-TOC"];

// The dashboard focus: a region and/or a route type ("" = all). Customer is separate: it only filters the ranking.
export type Focus = { region: string | null; route: string };

const matches = (item: { region?: string | null; key?: string | null; route_type?: string | null }, focus: Focus) =>
  (focus.region == null || (item.region ?? item.key) === focus.region) && (focus.route === "" || item.route_type === focus.route);

export type Totals = { total: number; available: number; requested: number; reserved: number; in_use: number };

// Region cards and KPIs sum the region x route-type cells that match the focus.
export function sumCells(cells: CapacityGroup[], focus: Focus): Totals {
  const matching = cells.filter((cell) => matches(cell, focus));
  const add = (pick: (cell: CapacityGroup) => number) => matching.reduce((sum, cell) => sum + pick(cell), 0);
  return {
    total: add((cell) => cell.verified_cores),
    available: add((cell) => cell.available),
    requested: add((cell) => cell.requested),
    reserved: add((cell) => cell.reserved),
    in_use: add((cell) => cell.in_use),
  };
}

export const usedPercent = (totals: Totals) =>
  totals.total === 0 ? 0 : Math.round(((totals.requested + totals.reserved + totals.in_use) / totals.total) * 100);

export const segmentsInFocus = (segments: CapacitySegment[], focus: Focus) => segments.filter((segment) => matches(segment, focus));

// The one selector for the Segment ranking: region, route type and customer combine with AND; empty = all.
export function selectSegments(segments: CapacitySegment[], pick: Focus & { customer: number | null }) {
  return segmentsInFocus(segments, pick).filter((segment) => pick.customer == null || segment.customer_ids.includes(pick.customer));
}

// Sum of the segments' latest dB over their km, only segments with a reading and a distance; "-" when none.
export function avgLossPerKm(segments: CapacitySegment[]): string | null {
  const usable = segments.filter((segment) => segment.latest_db != null && (segment.distance_km ?? 0) > 0);
  const km = usable.reduce((sum, segment) => sum + (segment.distance_km ?? 0), 0);
  if (km === 0) {
    return null;
  }
  return (usable.reduce((sum, segment) => sum + (segment.latest_db ?? 0), 0) / km).toFixed(2);
}
