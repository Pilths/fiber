import { useState } from "react";
import { DRAWER_CLASS } from "@/components/CoreDrawer";
import { Dialog } from "@/components/upload-parts";
import { formatDate, formatDateTime } from "@/lib/format";
import { db, errorCls, inputCls } from "@/lib/status";
import { HistoryBody, useReservationEvents } from "@/components/reservations/ReservationHistory";
import { ReleaseBox } from "@/components/reservations/ReleaseBox";
import { StatusBadge } from "@/components/reservations/ReservationRow";
import {
  coreCount, coreStatus, groupCores, listedCores, type Reservation, segmentNames, shownStatus, useReservationAction,
} from "@/components/reservations/reservation";

type Core = Reservation["cores"][number];

// Open Inventory on a segment and core.
export type ViewCores = (segmentId: number, coreId: number) => void;

// "3 of 10" with Previous and Next, for an admin stepping through the list that is on screen.
export type Pager = { position: number; total: number; onPrev: (() => void) | null; onNext: (() => void) | null };

function Fact({ label, children, wide }: { label: string; children: React.ReactNode; wide?: boolean }) {
  return (
    <div className={wide ? "col-span-2" : ""}>
      <dt className="lbl">{label}</dt>
      <dd className="mt-1 text-body font-medium">{children}</dd>
    </div>
  );
}

function PagerBar({ pager }: { pager: Pager }) {
  return (
    <div className="flex items-center gap-2 text-body">
      <button type="button" className="btn btn-sm" aria-label="Previous reservation" disabled={!pager.onPrev}
        onClick={() => pager.onPrev?.()}>‹</button>
      <span>{pager.position} of {pager.total}</span>
      <button type="button" className="btn btn-sm" aria-label="Next reservation" disabled={!pager.onNext}
        onClick={() => pager.onNext?.()}>›</button>
    </div>
  );
}

function CoreRow({ reservation, core, ticking, ticked, onTick, toggle }: {
  reservation: Reservation; core: Core; ticking: boolean; ticked: boolean; onTick: () => void;
  toggle: { label: string; run: () => void; busy: boolean } | null;
}) {
  const status = coreStatus(reservation, core);
  return (
    <tr>
      <td className="num">
        <span className="flex items-center justify-center gap-2">
          {ticking && (
            <span className="inline-block w-4">
              {core.held && !core.in_service && (
                <input type="checkbox" checked={ticked} onChange={onTick} aria-label={`Core ${core.number}`} />
              )}
            </span>
          )}
          {core.number}
        </span>
      </td>
      <td className="break-all text-xs text-muted-foreground">
        <span className="block">{core.port_a ?? "-"}</span>
        <span className="block">{core.port_b ?? "-"}</span>
      </td>
      <td className="num">{core.calculated_db == null ? "-" : db(core.calculated_db)}</td>
      <td className="num">{core.measured_db == null ? "Not tested" : db(core.measured_db)}</td>
      <td>
        <span className={`pill ${status.cls}`}>{status.label}</span>
        {toggle && (
          <button type="button" className="btn btn-sm mx-auto mt-1 block px-2 text-xs" disabled={toggle.busy} onClick={toggle.run}>
            {toggle.label}
          </button>
        )}
      </td>
    </tr>
  );
}

// Everything below the title. Its state (open form, ticks, remark) belongs to one reservation, so the parent
// gives it a key and stepping to another reservation starts clean.
function DrawerBody({ reservation, admin, events, error, onChanged, notify, onViewCores }: {
  reservation: Reservation; admin: boolean; events: ReturnType<typeof useReservationEvents>["events"]; error: boolean; onChanged: () => void; notify: (text: string) => void;
  onViewCores: ViewCores;
}) {
  const action = useReservationAction(reservation.id, onChanged, (word) => notify(`${reservation.srf_id}: ${word}`));
  const [releasing, setReleasing] = useState(false);
  const [confirmingWithdraw, setConfirmingWithdraw] = useState(false);
  const [missing, setMissing] = useState<string | null>(null);
  const shown = shownStatus(reservation);
  const allows = (name: string) => reservation.actions.includes(name);
  const held = reservation.cores.filter((core) => core.held);
  const decidingRelease = admin && shown === "release";
  // A release request starts with the cores the planner asked for ticked.
  const [ticks, setTicks] = useState<Set<number>>(
    () => new Set(decidingRelease ? reservation.release_requested_cores : []),
  );
  const requesting = action.mode === "request-release";
  const ticking = decidingRelease || requesting;
  const control = admin && !decidingRelease && (allows("mark-in-service") || allows("undo-in-service"));
  let remarkLabel = "";
  if (admin && shown === "pending") {
    remarkLabel = "Remark (required to reject)";
  } else if (decidingRelease) {
    remarkLabel = "Remark (optional)";
  }
  const releaseRemark = reservation.release_request_remarks;

  const startTicks = (cores: Core[]) => setTicks(new Set(cores.map((core) => core.core_id)));
  const tick = (coreId: number) => {
    const next = new Set(ticks);
    if (!next.delete(coreId)) {
      next.add(coreId);
    }
    setTicks(next);
  };

  const run = (name: Parameters<typeof action.run>[0], remarks?: string, cores?: number[]) => {
    setMissing(null);
    action.run(name, { remarks: remarks?.trim() ?? "", cores });
  };
  const reject = () => {
    if (!action.remarks.trim()) {
      setMissing("Add a remark to reject this request.");
      return;
    }
    run("reject", action.remarks);
  };
  const inService = (core: Core) => ({
    label: core.in_service ? "Set back" : "Mark in service",
    busy: action.busy,
    run: () => run(core.in_service ? "undo-in-service" : "mark-in-service", "", [core.core_id]),
  });
  const notInService = held.filter((core) => !core.in_service).map((core) => core.core_id);
  const inServiceIds = held.filter((core) => core.in_service).map((core) => core.core_id);

  // Footer buttons: secondary on the left, primary on the right.
  let left: React.ReactNode = null;
  let right: React.ReactNode = null;
  const button = (label: string, onClick: () => void, cls = "btn", disabled = false) => (
    <button type="button" className={`${cls} btn-sm`} disabled={disabled || action.busy} onClick={onClick}>{label}</button>
  );
  if (confirmingWithdraw) {
    left = button("Cancel", () => setConfirmingWithdraw(false));
    right = button("Confirm withdraw", () => run("withdraw"), "btn btn-danger");
  } else if (requesting) {
    left = button("Cancel", () => {
      action.cancel();
      setTicks(new Set());
    });
    right = button("Send release request", () => run("request-release", action.remarks, [...ticks]), "btn btn-p",
      held.length > 0 && ticks.size === 0);
  } else if (admin && shown === "pending") {
    left = button("Reject", reject, "btn btn-danger");
    right = button("Approve", () => run("approve", action.remarks), "btn btn-p");
  } else if (decidingRelease) {
    const count = held.length === 0 ? "" : ` ${ticks.size} ${ticks.size === 1 ? "core" : "cores"}`;
    left = button("Decline release", () => run("decline-release", action.remarks));
    right = button(`Release${count}`, () => run("release", "", [...ticks]), "btn btn-p", held.length > 0 && ticks.size === 0);
  } else if (admin) {
    const keep = allows("keep") ? button("Keep for 3 months", () => run("keep"), "btn btn-p") : null;
    const markAll = allows("mark-in-service") && notInService.length > 0
      ? button("Mark all in service", () => run("mark-in-service", "", notInService), "btn btn-p") : null;
    const setBack = shown === "inservice" && allows("undo-in-service")
      ? button("Set back to Reserved", () => run("undo-in-service", "", inServiceIds)) : null;
    const primary = keep ?? markAll;
    const release = allows("release")
      ? button("Release", () => setReleasing(true), primary ? "btn" : "btn btn-p") : null;
    left = primary ? release : setBack;
    right = primary ?? release;
  } else {
    if (allows("request-release")) {
      left = button("Request release", () => {
        action.setMode("request-release");
        startTicks(held.filter((core) => !core.in_service));
      });
    }
    if (allows("keep")) {
      right = button("Keep for 3 months", () => run("keep"), "btn btn-p");
    }
    if (allows("withdraw")) {
      left = button("Withdraw", () => setConfirmingWithdraw(true));
    }
  }

  const listed = listedCores(reservation);
  const groups = groupCores({ ...reservation, cores: listed });
  const first = listed[0] ?? reservation.cores[0];
  const columns = 5;
  // Status is 110px, Calculated and Measured 90px; with the per-core toggle button the loss columns give some width to Status. The Core column is wider beside a tick box.
  const statusWidth = control ? "w-[132px]" : "w-[110px]";
  return (
    <>
      <div className="-mr-6 min-h-0 flex-1 space-y-6 overflow-x-hidden overflow-y-auto py-6 pr-6 text-body">
        {decidingRelease && releaseRemark && (
          <blockquote className="border-l-4 border-blue bg-subtle px-3 py-2">
            <b>{releaseRemark}</b>
            <small className="block text-muted-foreground">Planner remark</small>
          </blockquote>
        )}
        <dl className="grid grid-cols-2 gap-x-8 gap-y-5">
          <Fact label="SRF">{reservation.srf_id ?? "-"}</Fact>
          <Fact label="Opportunity ID">{reservation.opportunity_id ?? "-"}</Fact>
          <Fact label="Route" wide>
            {segmentNames(reservation).map((name) => <span key={name} className="block">{name.replace(" - ", " → ")}</span>)}
          </Fact>
          <Fact label="Cores">{coreCount(reservation)}</Fact>
          <Fact label="Planned date">{reservation.planned_date ? formatDate(reservation.planned_date) : "-"}</Fact>
          <Fact label="Planner">{reservation.planner}</Fact>
          <Fact label="Requested on">{formatDateTime(reservation.created_at)}</Fact>
        </dl>
        <section className="border-t border-border pt-6">
          <h3 className="text-body font-semibold">Core details</h3>
          {listed.length > 0 && (
            <div className="tbox mt-3">
            <table className="tbl [&_td]:h-11 [&_td]:px-3 [&_td]:py-2 [&_td]:text-[13px] [&_th]:px-3">
              <colgroup>
                <col className={ticking ? "w-[72px]" : "w-14"} /><col /><col className={control ? "w-[86px]" : "w-[90px]"} /><col className={control ? "w-[86px]" : "w-[90px]"} />
                <col className={statusWidth} />
              </colgroup>
              <thead>
                <tr>
                  <th scope="col">Core</th><th scope="col">Ports</th>
                  <th scope="col">Calculated</th><th scope="col">Measured</th><th scope="col">Status</th>
                </tr>
              </thead>
              {groups.map(([segment, cores]) => (
                <tbody key={segment}>
                  {groups.length > 1 && (
                    <tr><td colSpan={columns} className="text-left font-normal text-muted-foreground">{segment}</td></tr>
                  )}
                  {cores.map((core) => (
                    <CoreRow key={core.core_id} reservation={reservation} core={core} ticking={ticking}
                      ticked={ticks.has(core.core_id)} onTick={() => tick(core.core_id)}
                      toggle={control && core.held ? inService(core) : null} />
                  ))}
                </tbody>
              ))}
            </table>
            </div>
          )}
          {reservation.remaining_unassigned > 0 && (
            <p className="mt-1">{reservation.remaining_unassigned} not assigned</p>
          )}
          {reservation.cores.length > 0 && (
            <button type="button" className="link mt-2 block" onClick={() => onViewCores(first.segment_id, first.core_id)}>
              View in Core inventory
            </button>
          )}
        </section>
        <section className="border-t border-border pt-6">
          <h3 className="text-body font-semibold">History</h3>
          <HistoryBody events={events} error={error} />
        </section>
      </div>
      <div className="-mx-6 -mb-6 space-y-3 border-t border-border px-6 py-4">
        {(remarkLabel !== "" || requesting) && !confirmingWithdraw && (
          <textarea className={`${inputCls} block h-auto w-full py-2`} rows={3} aria-label="Remark"
            placeholder={requesting ? "Remark (optional)" : remarkLabel} value={action.remarks}
            onChange={(event) => action.setRemarks(event.target.value)} />
        )}
        {(missing || action.message) && <p role="alert" className={errorCls}>{missing ?? action.message}</p>}
        <div className="flex justify-between gap-2">
          <span>{left}</span>
          <span>{right}</span>
        </div>
      </div>
      {releasing && (
        <ReleaseBox reservation={reservation} onClose={() => setReleasing(false)} onChanged={onChanged}
          notify={(word) => notify(`${reservation.srf_id}: ${word}`)} />
      )}
    </>
  );
}

export function ReservationDrawer({ reservation, admin, pager, onClose, onChanged, notify, onViewCores }: {
  reservation: Reservation; admin: boolean; pager: Pager | null; onClose: () => void; onChanged: () => void;
  notify: (text: string) => void; onViewCores: ViewCores;
}) {
  const { events, error } = useReservationEvents(reservation.id, reservation.last_event_at);
  const title = `${reservation.srf_id ?? "-"} · ${reservation.customer}${reservation.is_new_customer ? " (new customer)" : ""}`;
  return (
    <Dialog title={title} onClose={onClose} cls={`${DRAWER_CLASS.replace("w-[460px]", "w-[560px]")} flex flex-col`} backdrop>
      <div className="mt-3 flex items-center justify-between gap-3">
        <StatusBadge reservation={reservation} />
        {pager && <PagerBar pager={pager} />}
      </div>
      <DrawerBody key={reservation.id} reservation={reservation} admin={admin} events={events} error={error}
        onChanged={onChanged} notify={notify} onViewCores={onViewCores} />
    </Dialog>
  );
}
