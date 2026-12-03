import { useState } from "react";
import { type Reservation, reservationRoute, type Shown, shownStatus } from "@/components/reservations/reservation";
import { hopText } from "@/lib/routeChain";

export type Sort = "newest" | "oldest" | "planned";
export type ChipKey = "all" | "needs" | "pending" | "stale";
export type ListView = { q: string; status: "" | Shown; sort: Sort; chip: ChipKey; planner: string };

const START: ListView = { q: "", status: "", sort: "newest", chip: "all", planner: "" };

const CHIPS: Record<ChipKey, { label: string; test: (reservation: Reservation) => boolean }> = {
  all: { label: "All", test: () => true },
  needs: { label: "Needs approval", test: (reservation) => ["pending", "release"].includes(shownStatus(reservation)) },
  pending: { label: "Needs approval", test: (reservation) => shownStatus(reservation) === "pending" },
  stale: { label: "Stale", test: (reservation) => shownStatus(reservation) === "stale" },
};

// The admin's all-planners list works the approval queue; every other list shows its own pending ones.
function chipKeys(allPlanners: boolean): ChipKey[] {
  return allPlanners ? ["all", "needs", "stale"] : ["all", "pending", "stale"];
}

// The one filter: chip counts call it without the chip, the list calls it with the chip.
function matches(reservation: Reservation, view: ListView, withChip: boolean): boolean {
  const text = [reservation.srf_id, reservation.customer, reservation.planner, ...reservationRoute(reservation).hops.map(hopText)]
    .join(" ").toLowerCase();
  const found = !view.q || text.includes(view.q.trim().toLowerCase());
  const status = !view.status || shownStatus(reservation) === view.status;
  const planner = !view.planner || reservation.planner === view.planner;
  const chip = !withChip || CHIPS[view.chip].test(reservation);
  return found && status && planner && chip;
}

function sorted(list: Reservation[], sort: Sort): Reservation[] {
  const copy = [...list];
  if (sort === "planned") {
    return copy.sort((a, b) => (a.planned_date ?? "9999").localeCompare(b.planned_date ?? "9999"));
  }
  const newest = sort === "newest" ? -1 : 1;
  return copy.sort((a, b) => newest * a.created_at.localeCompare(b.created_at));
}

// Search, planner, status, sort and chip over one list. `rows` null while loading.
export function useReservationFilter(rows: Reservation[] | null, allPlanners: boolean) {
  const [view, setView] = useState<ListView>(START);
  const list = rows ?? [];
  const chips = chipKeys(allPlanners).map((key) => ({
    key,
    label: CHIPS[key].label,
    count: list.filter((reservation) => CHIPS[key].test(reservation) && matches(reservation, view, false)).length,
  }));
  const shown = sorted(list.filter((reservation) => matches(reservation, view, true)), view.sort);
  const planners = [...new Set(list.map((reservation) => reservation.planner))].sort();
  return {
    view, chips, shown, total: list.length, planners,
    changed: (Object.keys(START) as (keyof ListView)[]).some((key) => view[key] !== START[key]),
    set: (change: Partial<ListView>) => setView((old) => ({ ...old, ...change })),
    reset: () => setView(START),
  };
}

export type ReservationFilter = ReturnType<typeof useReservationFilter>;
