import { formatDate, plural } from "@/lib/format";
import { groupCores, type Reservation, useReservationAction } from "@/components/reservations/reservation";
import { ReservationChips } from "@/components/reservations/ReservationSummary";

// Status is always a word; colour only backs it up.
export const STATUS_BADGE: Record<Reservation["status"], { label: string; cls: string }> = {
  pending: { label: "Pending approval", cls: "h-amber" },
  approved: { label: "Approved", cls: "h-green" },
  rejected: { label: "Rejected", cls: "h-red" },
  withdrawn: { label: "Withdrawn", cls: "border-border text-muted-foreground" },
  ended: { label: "Ended (released)", cls: "border-border text-muted-foreground" },
};

const ACTION_LABEL: Record<string, string> = {
  withdraw: "Withdraw",
  keep: "Keep",
  "request-release": "Request release",
  release: "Release",
  "mark-in-service": "Mark In service",
  "undo-in-service": "Set back to Reserved",
};
// These two run at once; every other action needs cores or remarks, so its button opens the drawer.
const RUNS_AT_ONCE = new Set(["withdraw", "keep"]);

function segmentNames(reservation: Reservation): string[] {
  const names = groupCores(reservation).map(([segment]) => segment);
  const counted = reservation.unassigned_segment;
  if (counted && !names.includes(counted)) {
    names.push(counted);
  }
  return names;
}

function ageText(days: number) {
  return days === 0 ? "today" : `${days} d ago`;
}

export function StatusBadge({ status }: { status: Reservation["status"] }) {
  const badge = STATUS_BADGE[status];
  return <span className={`pill ${badge.cls}`}>{badge.label}</span>;
}

// One line of main facts; the drawer holds the rest.
export function ReservationRow({ reservation, onOpen, onChanged }: {
  reservation: Reservation; onOpen: () => void; onChanged: () => void;
}) {
  const action = useReservationAction(reservation.id, onChanged);
  const names = segmentNames(reservation);
  const route = names[0]?.replace(" - ", " → ");
  const cores = reservation.cores.filter((core) => core.held).length + reservation.remaining_unassigned;
  const first = reservation.actions.find((name) => name in ACTION_LABEL);
  const press = (event: React.MouseEvent) => {
    event.stopPropagation();
    if (first && RUNS_AT_ONCE.has(first)) {
      action.run(first as "withdraw" | "keep");
      return;
    }
    onOpen();
  };
  return (
    <li className="cursor-pointer space-y-2 rounded-xl border border-border bg-white p-4" data-testid="reservation"
      onClick={onOpen}>
      <div className="flex items-center justify-between gap-2">
        <h3 className="font-semibold">
          <button type="button" className="text-left" onClick={(event) => { event.stopPropagation(); onOpen(); }}>
            #{reservation.id} {reservation.customer}
          </button>
        </h3>
        <div className="flex items-center gap-2">
          <StatusBadge status={reservation.status} />
          {first && (
            <button type="button" className="btn btn-sm" disabled={action.busy} onClick={press}>
              {ACTION_LABEL[first]}
            </button>
          )}
          <button type="button" className="btn btn-sm" aria-label={`Details of reservation ${reservation.id}`}
            onClick={(event) => { event.stopPropagation(); onOpen(); }}>⋯</button>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2 text-sm">
        {route && <span>{route}</span>}
        {names.length > 1 && <span className="pill border-border">+{names.length - 1} more</span>}
        <span className="pill border-border">{plural(cores, "core")}</span>
        {reservation.remaining_unassigned > 0 && (
          <span className="pill h-amber">{reservation.remaining_unassigned} unassigned</span>
        )}
        <ReservationChips reservation={reservation} />
        <time className="ml-auto text-muted-foreground" title={ageText(reservation.age_days)}>
          {formatDate(reservation.last_event_at)}
        </time>
      </div>
      {action.message && <p role="alert" className="text-sm font-medium text-destructive">{action.message}</p>}
    </li>
  );
}
