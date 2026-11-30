import type { components } from "@/api/schema";
import type { CoreStatus } from "@/lib/status";

export type CapacityGroup = components["schemas"]["CapacityGroup"];
export type CapacitySegment = components["schemas"]["CapacitySegment"];

export type Hotspots = components["schemas"]["Hotspots"];

// Utilisation and Customer hotspots share this fixed height; their content scrolls inside it.
export const CARD_HEIGHT = "flex h-[33rem] flex-col";

const LOSS_DECIMALS = 3;

// The core count of one status in a capacity group (region or route type).
export function statusCount(group: CapacityGroup, status: CoreStatus): number {
  if (status === "Available") {
    return group.available;
  }
  if (status === "Requested") {
    return group.requested;
  }
  if (status === "Reserved") {
    return group.reserved;
  }
  return group.in_use;
}

export function lossPerKm(group: CapacityGroup): string {
  if (group.loss_per_km == null) {
    return "-";
  }
  return `${group.loss_per_km.toFixed(LOSS_DECIMALS)} dB/km`;
}
