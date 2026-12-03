import { useState } from "react";
import { formatDate } from "@/lib/format";
import { errorCls } from "@/lib/status";
import {
  coreCount, rowAction, type Reservation, segmentNames, type Shown, shownStatus, STATUS_LABEL, useReservationAction,
} from "@/components/reservations/reservation";

const STATUS_CLASS: Record<Shown, string> = {
  pending: "h-amber",
  approved: "h-green",
  stale: "h-amber",
  release: "h-blue",
  inservice: "h-plain",
  ended: "border-border text-muted-foreground",
  rejected: "h-red",
  withdrawn: "border-border text-muted-foreground",
};

// One label per reservation; the word carries the status, colour only backs it up.
export function StatusBadge({ reservation }: { reservation: Reservation }) {
  const shown = shownStatus(reservation);
  return <span className={`pill ${STATUS_CLASS[shown]}`}>{STATUS_LABEL[shown]}</span>;
}

const COLUMNS = ["SRF", "Customer", "Planner", "Route", "Cores", "Status", "Planned date", "Action"];
// Fixed widths in px, Route takes the rest.
const WIDTHS = ["w-[160px]", "w-[170px]", "w-[120px]", "", "w-[64px]", "w-[140px]", "w-[120px]", "w-[190px]"];
const ALIGN: Record<string, string> = {
  SRF: "text-left", Customer: "text-left", Planner: "text-left", Route: "text-left", Cores: "px-2", Status: "px-2", Action: "text-right px-0",
};
// The first cell starts at the card's content edge (same x as the title), the last ends at the right edge.
const EDGES = "first:pl-0 last:pr-0";

// The table every reservation list uses: one header, one set of column widths. Planner shows only when asked.
export function ReservationTable({ showPlanner, children }: { showPlanner: boolean; children: React.ReactNode }) {
  const shown = COLUMNS.map((name, index) => ({ name, width: WIDTHS[index] })).filter(
    (column) => showPlanner || column.name !== "Planner",
  );
  return (
    <table className="tbl">
      <caption className="sr-only">Reservations</caption>
      <colgroup>{shown.map((column) => <col key={column.name} className={column.width} />)}</colgroup>
      <thead>
        <tr>
          {shown.map((column) => (
            <th key={column.name} scope="col" className={`${ALIGN[column.name] ?? ""} ${EDGES}`}>{column.name}</th>
          ))}
        </tr>
      </thead>
      <tbody>{children}</tbody>
    </table>
  );
}

// Text cells keep one line and show the full text on hover, so every row stays 40px.
function Clip({ text }: { text: string }) {
  return <span className="block truncate" title={text}>{text}</span>;
}

// One table row of main facts; the drawer holds the rest. Only Keep runs at once; Withdraw asks to confirm first.
export function ReservationRow({ reservation, showPlanner, onOpen, onChanged, notify }: {
  reservation: Reservation; showPlanner: boolean; onOpen: () => void; onChanged: () => void;
  notify: (text: string) => void;
}) {
  const action = useReservationAction(reservation.id, onChanged, (word) => notify(`${reservation.srf_id}: ${word}`));
  const [confirming, setConfirming] = useState(false);
  const names = segmentNames(reservation);
  const route = names[0]?.replace(" - ", " → ");
  const cores = coreCount(reservation);
  const primary = rowAction(reservation);
  const stop = (then: () => void) => (event: React.MouseEvent) => {
    event.stopPropagation();
    then();
  };
  const press = () => {
    if (primary?.name === "keep") {
      action.run("keep");
    } else if (primary?.name === "withdraw") {
      setConfirming(true);
    } else {
      onOpen();
    }
  };
  const openOnKey = (event: React.KeyboardEvent) => {
    if (event.target === event.currentTarget && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      onOpen();
    }
  };
  return (
    <>
      <tr className="cursor-pointer hover:bg-subtle focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-blue"
        data-testid="reservation" tabIndex={0} onClick={onOpen} onKeyDown={openOnKey}>
        <td className={`text-left font-semibold ${EDGES}`}><Clip text={reservation.srf_id ?? "-"} /></td>
        <td className="text-left"><Clip text={reservation.customer} /></td>
        {showPlanner && <td className="text-left"><Clip text={reservation.planner} /></td>}
        <td className="text-left">
          <span className="flex gap-1" title={names.join(", ")}>
            <span className="truncate">{route}</span>
            {names.length > 1 && <span className="shrink-0 text-muted-foreground">+{names.length - 1} more</span>}
          </span>
        </td>
        <td className="num px-2">{cores}</td>
        <td className="px-2"><StatusBadge reservation={reservation} /></td>
        <td className="num">{reservation.planned_date ? formatDate(reservation.planned_date) : "-"}</td>
        <td className="px-0 text-right">
          <span className="inline-flex gap-2">
            {primary && !confirming && (
              <button type="button" className="btn btn-sm" disabled={action.busy} onClick={stop(press)}>
                {primary.label}
              </button>
            )}
            {confirming && (
              <>
                <button type="button" className="btn btn-sm btn-danger" disabled={action.busy}
                  onClick={stop(() => action.run("withdraw"))}>Confirm withdraw</button>
                <button type="button" className="btn btn-sm" onClick={stop(() => setConfirming(false))}>Cancel</button>
              </>
            )}
          </span>
        </td>
      </tr>
      {action.message && (
        <tr>
          <td colSpan={showPlanner ? 8 : 7}><p role="alert" className={errorCls}>{action.message}</p></td>
        </tr>
      )}
    </>
  );
}
