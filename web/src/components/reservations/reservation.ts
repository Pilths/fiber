import { useState } from "react";
import { errorText, resAction, type Action } from "@/api/client";
import type { components } from "@/api/schema";
import { orderRoute } from "@/lib/routeChain";
import { EVENT_WORD } from "@/lib/status";

export type Reservation = components["schemas"]["ReservationOut"];
export type Me = components["schemas"]["CurrentUser"];

// The one label a reservation shows. Release requested and Stale replace Approved; In service means every held
// core is in service. The API status stays the base (pending, approved, rejected, withdrawn, ended).
export type Shown = Reservation["status"] | "stale" | "release" | "inservice";

// The one label map: the word and the pill class of each shown status, on every page. Requested is blue,
// Reserved amber, In service grey (the core colours); the others only where the data needs them.
export const STATUS_LABEL: Record<Shown, string> = {
  pending: "Requested",
  approved: "Reserved",
  stale: "Stale",
  release: "Release requested",
  inservice: "In service",
  ended: "Released",
  rejected: "Rejected",
  withdrawn: "Withdrawn",
};

export const STATUS_CLASS: Record<Shown, string> = {
  pending: "st-req",
  approved: "st-res",
  stale: "h-amber",
  release: "h-blue",
  inservice: "st-use",
  ended: "border-border text-muted-foreground",
  rejected: "h-red",
  withdrawn: "border-border text-muted-foreground",
};

// The status filter names the waiting requests by what the viewer does with them.
export const filterLabel = (shown: Shown) => (shown === "pending" ? "Needs approval" : STATUS_LABEL[shown]);

export function shownStatus(reservation: Reservation): Shown {
  if (reservation.status !== "approved") {
    return reservation.status;
  }
  if (reservation.awaiting === "release") {
    return "release";
  }
  if (reservation.stale) {
    return "stale";
  }
  const held = reservation.cores.filter((core) => core.held);
  return held.length > 0 && held.every((core) => core.in_service) ? "inservice" : "approved";
}

// The one labelled button of a row: the first action the API allows for this status. Only Keep runs at once;
// the others open the drawer (Withdraw asks to confirm first).
const ROW_ACTIONS: Partial<Record<Shown, [string, string][]>> = {
  pending: [["approve", "Review"], ["withdraw", "Withdraw"]],
  release: [["decline-release", "Review release"]],
  stale: [["keep", "Keep for 3 months"]],
  approved: [["mark-in-service", "Mark in service"], ["request-release", "Request release"]],
  inservice: [["release", "Release"], ["request-release", "Request release"]],
};

export function rowAction(reservation: Reservation): { name: string; label: string } | null {
  const found = ROW_ACTIONS[shownStatus(reservation)]?.find(([name]) => reservation.actions.includes(name));
  return found ? { name: found[0], label: found[1] } : null;
}

// The open form of one reservation: reject or decline-release ask for remarks; the other three ask for cores.
export type Mode = "reject" | "decline-release" | "request-release" | "mark-in-service" | "undo-in-service" | null;

// The cores that are on a reservation: all of them when it was withdrawn or rejected (nothing is held then), the
// held ones otherwise (a core that is not held on an approved or ended reservation was released).
export function listedCores(reservation: Reservation): Reservation["cores"] {
  if (reservation.status === "withdrawn" || reservation.status === "rejected") {
    return reservation.cores;
  }
  return reservation.cores.filter((core) => core.held);
}

// The one Cores number of the list and the drawer: the listed cores plus the ones not assigned yet.
export function coreCount(reservation: Reservation): number {
  return listedCores(reservation).length + reservation.remaining_unassigned;
}

// The reservation's named cores grouped by segment, in order of first appearance.
export function groupCores(reservation: Reservation) {
  const bySegment = new Map<string, Reservation["cores"]>();
  for (const core of reservation.cores) {
    bySegment.set(core.segment, [...(bySegment.get(core.segment) ?? []), core]);
  }
  return [...bySegment.entries()];
}

// Segment names of a reservation: the named cores' segments, then the count-only segment.
export function segmentNames(reservation: Reservation): string[] {
  const names = groupCores(reservation).map(([segment]) => segment);
  const counted = reservation.unassigned_segment;
  if (counted && !names.includes(counted)) {
    names.push(counted);
  }
  return names;
}

// The one route of a reservation: its segments in path order, each read along the path (see routeChain.ts).
export function reservationRoute(reservation: Reservation) {
  const links = segmentNames(reservation).map((name) => {
    const [from, to] = name.split(" - ");
    return { from, to };
  });
  return orderRoute(links);
}

// Label of the last event's remarks: "Rejected: ...", "Declined: ...", else "Remarks: ...".
export function lastRemarksLabel(reservation: Reservation) {
  if (reservation.last_event === "rejected") {
    return "Rejected";
  }
  if (reservation.last_event === "release_declined") {
    return "Declined";
  }
  return "Remarks";
}

// "Last Approved · 12 d": the last event's word and its age in days.
export function lastEventText(reservation: Reservation) {
  const word = reservation.last_event ? (EVENT_WORD[reservation.last_event] ?? reservation.last_event) : "-";
  return `Last ${word} · ${reservation.age_days} d`;
}

// The word the toast shows after each action.
const ACTION_WORD: Record<Action, string> = {
  approve: "Approved",
  reject: "Rejected",
  withdraw: "Withdrawn",
  keep: "Kept for 3 months",
  "request-release": "Release requested",
  release: "Cores released",
  "decline-release": "Release declined",
  "mark-in-service": "Marked in service",
  "undo-in-service": "Set back to Reserved",
};

// One core's state word and pill class: it follows the reservation (Rejected, Withdrawn), a released core says
// Released, and in a release request the cores the planner asked to free say Release requested.
export function coreStatus(reservation: Reservation, core: Reservation["cores"][number]): { label: string; cls: string } {
  const quiet = "border-border text-muted-foreground";
  if (reservation.status === "pending") {
    return { label: "Requested", cls: "st-req" };
  }
  if (reservation.status === "rejected") {
    return { label: "Rejected", cls: "h-red" };
  }
  if (reservation.status === "withdrawn") {
    return { label: "Withdrawn", cls: quiet };
  }
  if (!core.held) {
    return { label: "Released", cls: quiet };
  }
  if (reservation.awaiting === "release" && reservation.release_requested_cores.includes(core.core_id)) {
    return { label: "Release requested", cls: "h-blue" };
  }
  return core.in_service ? { label: "In service", cls: "st-use" } : { label: "Reserved", cls: "st-res" };
}

// One reservation's actions: run an action, then reset the open form, tell the parent to reload and say what happened.
export function useReservationAction(reservationId: number, onChanged: () => void, notify?: (text: string) => void) {
  const [mode, setMode] = useState<Mode>(null);
  const [remarks, setRemarks] = useState("");
  const [pick, setPick] = useState<Set<number>>(new Set());
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const run = async (action: Action, body?: { remarks?: string; cores?: number[] }) => {
    setBusy(true);
    setMessage(null);
    try {
      await resAction(reservationId, action, body);
      setMode(null);
      setRemarks("");
      setPick(new Set());
      onChanged();
      notify?.(ACTION_WORD[action]);
    } catch (err) {
      setMessage(errorText(err, "Action failed. Try again."));
    } finally {
      setBusy(false);
    }
  };
  const cancel = () => {
    setMode(null);
    setMessage(null);
  };
  return { mode, setMode, remarks, setRemarks, pick, setPick, message, setMessage, busy, run, cancel };
}
