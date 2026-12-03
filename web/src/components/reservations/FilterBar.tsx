import { type ReservationFilter, type Sort } from "@/lib/useReservationFilter";
import { filterLabel, type Shown } from "@/components/reservations/reservation";

const STATUSES: Shown[] = ["pending", "approved", "stale", "release", "inservice", "ended", "rejected", "withdrawn"];
const SORTS: [Sort, string][] = [["newest", "Newest first"], ["oldest", "Oldest first"], ["planned", "Planned date"]];

// Search, planner, status and sort, then the chips with their counts, then "Showing x of y". Counts and list
// come from the same filter.
export function FilterBar({ filter, showPlanner }: { filter: ReservationFilter; showPlanner: boolean }) {
  const { view, set } = filter;
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <input type="search" className="field min-w-64 flex-1" aria-label="Filter this list"
          placeholder="Search by SRF ID, customer or route" value={view.q}
          onChange={(event) => set({ q: event.target.value })} />
        {showPlanner && (
          <select className="field w-auto" aria-label="Planner" value={view.planner}
            onChange={(event) => set({ planner: event.target.value })}>
            <option value="">All planners</option>
            {filter.planners.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
        )}
        <select className="field w-auto" aria-label="Status" value={view.status}
          onChange={(event) => set({ status: event.target.value as "" | Shown })}>
          <option value="">All statuses</option>
          {STATUSES.map((name) => <option key={name} value={name}>{filterLabel(name)}</option>)}
        </select>
        <select className="field w-auto" aria-label="Sort" value={view.sort}
          onChange={(event) => set({ sort: event.target.value as Sort })}>
          {SORTS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>
      <div role="group" aria-label="Filter reservations" className="flex flex-wrap gap-2">
        {filter.chips.map((chip) => (
          <button key={chip.key} type="button" className="chip" aria-pressed={view.chip === chip.key}
            onClick={() => set({ chip: chip.key })}>
            {chip.label} <b>{chip.count}</b>
          </button>
        ))}
      </div>
      <div className="flex items-center justify-between text-body text-muted-foreground">
        <span>Showing {filter.shown.length} of {filter.total} reservations</span>
        {filter.changed && <button type="button" className="link" onClick={filter.reset}>Reset view</button>}
      </div>
    </div>
  );
}
