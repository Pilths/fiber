import { useState } from "react";
import { api } from "@/api/client";
import { Icon } from "@/components/Icon";
import { useLoad } from "@/lib/useLoad";
import { HistoryTable, useReservationEvents } from "@/components/reservations/ReservationHistory";
import { ReleaseBox } from "@/components/reservations/ReleaseBox";
import { ReservationChips } from "@/components/reservations/ReservationSummary";
import {
  groupCores, lastEventText, lastRemarksLabel, type Me, type Mode, type Reservation, useReservationAction,
} from "@/components/reservations/reservation";
import { formatDate } from "@/lib/format";

// Segment or route of a request: one segment name, or the first segment and how many more (all of them in the
// details row).
function segmentText(reservation: Reservation) {
  const segments = groupCores(reservation).map(([segment]) => segment);
  if (!segments.length) {
    return reservation.unassigned_segment ?? "—";
  }
  return segments.length === 1 ? segments[0] : `${segments[0]} +${segments.length - 1} more`;
}

// Approvals (admin): one table of waiting requests, oldest first. Approve / Reject (or Release / Decline for a release
// request) sit at the right of each row; Reject and Decline open the row to ask for remarks, Release opens the
// Release box. The chevron opens the row for its cores, notes and history.
export function Approvals({ me, onChanged, onViewCores }: {
  me: Me; onChanged: () => void; onViewCores: (segmentId: number, coreId: number) => void;
}) {
  const { data, error, reload } = useLoad(() => api.get("/api/approvals"));
  // Opened outside the table, so the box does not take the table's cell styles.
  const [releasing, setReleasing] = useState<Reservation | null>(null);
  const rowChanged = () => {
    reload();
    onChanged();
  };
  return (
    <section aria-labelledby="appr-h" className="card mx-auto w-full max-w-6xl">
      <div className="card-h">
        <h2 id="appr-h">Approvals{data ? ` (${data.length})` : ""}</h2>
      </div>
      {me.role !== "admin" && <p role="alert">Admins only.</p>}
      {error && me.role === "admin" && <p role="alert">Could not load approvals.</p>}
      {data && data.length === 0 && <p className="text-body text-muted-foreground">Nothing is waiting.</p>}
      {data && data.length > 0 && (
        <div className="tbox">
          <table className="tbl band" data-testid="approvals-table">
            <caption className="sr-only">Requests waiting for an admin, oldest first</caption>
            <ApprovalsHead />
            {data.map((reservation) => (
              <ApprovalRow key={reservation.id} reservation={reservation} onChanged={rowChanged}
                onRelease={setReleasing} onViewCores={onViewCores} />
            ))}
          </table>
        </div>
      )}
      {releasing && (
        <ReleaseBox reservation={releasing} onClose={() => setReleasing(null)} onChanged={rowChanged} />
      )}
    </section>
  );
}

function ApprovalsHead() {
  return (
    <thead><tr>
      <th scope="col" className="w-12"><span className="sr-only">Details</span></th>
      <th scope="col" className="w-[140px]">Requested</th>
      <th scope="col" className="w-28">SRF ID</th>
      <th scope="col" className="w-20">Type</th>
      <th scope="col" className="w-32">Planner</th>
      <th scope="col" className="w-44">Customer</th>
      <th scope="col">Segment or route</th>
      <th scope="col" className="num w-24">Cores</th>
      <th scope="col" className="w-28">Planned</th>
      <th scope="col" className="w-[200px]"><span className="sr-only">Actions</span></th>
    </tr></thead>
  );
}

type Action = ReturnType<typeof useReservationAction>;

// The buttons the API allows: Approve / Reject on a new request, Release / Decline on a release request.
function RowButtons({ reservation, action, onAsk, onRelease }: {
  reservation: Reservation; action: Action; onAsk: (mode: Mode) => void; onRelease: () => void;
}) {
  const allows = (name: string) => reservation.actions.includes(name);
  return (
    <>
      {allows("approve") && (
        <button type="button" className="btn btn-p btn-sm" disabled={action.busy} onClick={() => action.run("approve")}>
          Approve
        </button>
      )}
      {allows("reject") && <button type="button" className="btn btn-sm" onClick={() => onAsk("reject")}>Reject</button>}
      {allows("release") && <button type="button" className="btn btn-sm" onClick={onRelease}>Release</button>}
      {allows("decline-release") && (
        <button type="button" className="btn btn-sm" onClick={() => onAsk("decline-release")}>Decline</button>
      )}
    </>
  );
}

function RemarksForm({ action }: { action: Action }) {
  const { mode, remarks, setRemarks, busy, run } = action;
  if (!mode) {
    return null;
  }
  const submit = (event: React.FormEvent) => {
    event.preventDefault();
    run(mode, { remarks: remarks.trim() });
  };
  return (
    <form className="flex items-end gap-2 pt-1" onSubmit={submit}>
      <label className="w-[420px] font-medium">Remarks (optional)
        <input className="field mt-1 bg-white" value={remarks} onChange={(event) => setRemarks(event.target.value)}
          autoFocus />
      </label>
      <button type="submit" className="btn btn-p" disabled={busy}>
        Confirm {mode === "reject" ? "rejection" : "decline"}
      </button>
      <button type="button" className="btn" onClick={action.cancel}>Cancel</button>
    </form>
  );
}

// "Request #12 · Imported · Last Approved · 12 d"
function detailsText(reservation: Reservation) {
  const parts = [`Request #${reservation.id}`];
  if (reservation.imported) {
    parts.push("Imported");
  }
  parts.push(lastEventText(reservation));
  return parts.join(" · ");
}

function ApprovalDetails({ reservation, action, onViewCores }: {
  reservation: Reservation; action: Action; onViewCores: (segmentId: number, coreId: number) => void;
}) {
  const message = action.message;
  const { events, error } = useReservationEvents(reservation.id, reservation.last_event_at);
  const first = reservation.cores[0];
  return (
    <div className="space-y-1.5 text-body">
      <p className="text-xs text-muted-foreground">{detailsText(reservation)}</p>
      <ReservationChips reservation={reservation} showWaiting={false} />
      {reservation.cores.length > 0 && (
        <p className="flex flex-wrap items-center gap-1.5" data-testid="approval-cores">
          {reservation.cores.map((core) => (
            <span key={core.core_id} className="pill">{core.number}{core.held ? "" : " (released)"}</span>
          ))}
          <button type="button" className="ml-2 font-semibold text-blue underline underline-offset-2"
            onClick={() => onViewCores(first.segment_id, first.core_id)}>View in Core inventory</button>
        </p>
      )}
      {reservation.last_remarks && <p role="note">{lastRemarksLabel(reservation)}: {reservation.last_remarks}</p>}
      <RemarksForm action={action} />
      {message && <p role="alert" className="font-medium text-destructive">{message}</p>}
      <p className="pt-1 font-semibold">History</p>
      <HistoryTable events={events} error={error} fallbackPlanned={reservation.planned_date} />
    </div>
  );
}

function ApprovalRow({ reservation, onChanged, onRelease, onViewCores }: {
  reservation: Reservation; onChanged: () => void; onRelease: (reservation: Reservation) => void;
  onViewCores: (segmentId: number, coreId: number) => void;
}) {
  const action = useReservationAction(reservation.id, onChanged);
  const [open, setOpen] = useState(false);
  const release = reservation.awaiting === "release";
  const cores = release
    ? reservation.release_requested_cores.length
    : reservation.cores.length + reservation.unassigned_cores;
  const detailId = `appr-d-${reservation.id}`;
  const allSegments = groupCores(reservation).map(([segment]) => segment).join(", ");
  const ask = (mode: Mode) => {
    action.setMode(mode);
    action.setRemarks("");
    action.setMessage(null);
    setOpen(true);
  };
  return (
    <tbody data-testid="approval" className="border-b border-rule last:border-b-0 [&>tr>*]:border-b-0!">
      <tr className={open ? "bg-subtle" : ""}>
        <td>
          <button type="button" className="grid size-7 place-items-center rounded-md hover:bg-rule"
            aria-expanded={open} aria-controls={detailId} aria-label={`Details of request #${reservation.id}`}
            onClick={() => setOpen((wasOpen) => !wasOpen)}>
            <svg viewBox="0 0 16 16" aria-hidden="true"
              className={`ni size-3.5! transition-transform ${open ? "rotate-90" : ""}`}><path d="M6 4l4 4-4 4" /></svg>
          </button>
        </td>
        <td>
          {formatDate(reservation.last_event_at)} <span className="text-muted-foreground">· {reservation.age_days} d</span>
        </td>
        <td>{reservation.srf_id ?? "—"}</td>
        <td>{release ? "Release" : "New"}</td>
        <td>{reservation.planner}</td>
        <th scope="row" className="font-semibold">
          {reservation.customer}
          {reservation.is_new_customer && (
            <span className="ml-2 inline-flex items-center gap-1 text-xs font-semibold text-amber">
              <Icon name="lo" />New customer
            </span>
          )}
        </th>
        <td className="max-w-0 truncate" title={allSegments || undefined}>{segmentText(reservation)}</td>
        <td className="num">
          {cores}
          {!release && reservation.unassigned_cores > 0 && <span className="text-muted-foreground"> by count</span>}
        </td>
        <td>{reservation.planned_date ?? "—"}</td>
        <td>
          <span className="inline-flex gap-2">
            <RowButtons reservation={reservation} action={action} onAsk={ask}
              onRelease={() => onRelease(reservation)} />
          </span>
        </td>
      </tr>
      <tr id={detailId} hidden={!open} className="bg-subtle">
        <td />
        <td colSpan={9} className="h-auto! py-3! whitespace-normal!">
          {open && <ApprovalDetails reservation={reservation} action={action} onViewCores={onViewCores} />}
        </td>
      </tr>
      {action.message && !open && (
        <tr><td colSpan={10}><p role="alert" className="font-medium text-destructive">{action.message}</p></td></tr>
      )}
    </tbody>
  );
}
