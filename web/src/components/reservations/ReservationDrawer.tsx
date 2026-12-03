import { useState } from "react";
import { DRAWER_CLASS } from "@/components/CoreDrawer";
import { Dialog } from "@/components/upload-parts";
import { formatDate, formatDateTime } from "@/lib/format";
import { hopText } from "@/lib/routeChain";
import { db, errorCls, inputCls } from "@/lib/status";
import { HistoryBody, useReservationEvents } from "@/components/reservations/ReservationHistory";
import { ReleaseBox } from "@/components/reservations/ReleaseBox";
import { StatusBadge } from "@/components/reservations/ReservationRow";
import {
  coreCount, coreStatus, groupCores, listedCores, type Reservation, reservationRoute, shownStatus,
  useReservationAction,
} from "@/components/reservations/reservation";

type Core = Reservation["cores"][number];

// Open Inventory on a segment and core.
export type ViewCores = (segmentId: number, coreId: number) => void;

function Fact({ label, children, span }: { label: string; children: React.ReactNode; span: 2 | 3 | 6 }) {
  const spans = { 2: "col-span-2", 3: "col-span-3", 6: "col-span-6" };
  return (
    <div className={spans[span]}>
      <dt className="lbl">{label}</dt>
      <dd className="mt-1 text-body font-medium">{children}</dd>
    </div>
  );
}

function CoreRow({ reservation, core, flip, ticking, ticked, onTick }: {
  reservation: Reservation; core: Core; flip: boolean; ticking: boolean; ticked: boolean; onTick: () => void;
}) {
  const status = coreStatus(reservation, core);
  // Ports read along the route: a segment that runs against the path shows its far end first.
  const [near, far] = flip ? [core.port_b, core.port_a] : [core.port_a, core.port_b];
  return (
    <tr>
      {ticking && (
        <td>
          {core.held && !core.in_service && (
            <input type="checkbox" checked={ticked} onChange={onTick} aria-label={`Core ${core.number}`} />
          )}
        </td>
      )}
      <td className="num">{core.number}</td>
      <td className="whitespace-nowrap text-xs text-muted-foreground">
        <span className="block">{near ?? "-"}</span>
        <span className="block">{far ?? "-"}</span>
      </td>
      <td className="num">{core.calculated_db == null ? "-" : db(core.calculated_db)}</td>
      <td className="num">{core.measured_db == null ? "Not tested" : db(core.measured_db)}</td>
      <td>
        <span className={`pill ${status.cls}`}>{status.label}</span>
      </td>
    </tr>
  );
}

// Everything below the title. Its state (open form, ticks, remark) belongs to one reservation. Every action that
// goes through reloads the list and closes the drawer; the toast says what happened.
function DrawerBody({ reservation, admin, events, error, onChanged, onClose, notify, onViewCores }: {
  reservation: Reservation; admin: boolean; events: ReturnType<typeof useReservationEvents>["events"];
  error: boolean; onChanged: () => void; onClose: () => void; notify: (text: string) => void;
  onViewCores: ViewCores;
}) {
  const afterAction = () => {
    onChanged();
    onClose();
  };
  const action = useReservationAction(reservation.id, afterAction, (word) => notify(`${reservation.srf_id}: ${word}`));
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
      ? button("Mark in service", () => run("mark-in-service", "", notInService), "btn btn-p") : null;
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
  const route = reservationRoute(reservation);
  // One card per segment in route order; the card number is the number of the Route line.
  const stored = new Map(groupCores({ ...reservation, cores: listed }));
  const cards = route.hops.map((hop, index) => {
    const forward = stored.get(`${hop.from} - ${hop.to}`);
    const backward = stored.get(`${hop.to} - ${hop.from}`);
    return { hop, number: index + 1, cores: forward ?? backward ?? [], flip: !forward && Boolean(backward) };
  }).filter((card) => card.cores.length > 0);
  const first = listed[0] ?? reservation.cores[0];
  // "Release requested" is the longest core pill: give Status room for it, the loss columns wrap their headers.
  const wideStatus = listed.some((core) => coreStatus(reservation, core).label === "Release requested");
  // Footer only when there is something to do (a button, an open form or a message).
  const hasFooter = Boolean(left || right || remarkLabel !== "" || requesting || missing || action.message);
  return (
    <>
      <div className="-mr-6 min-h-0 flex-1 space-y-6 overflow-x-hidden overflow-y-auto py-6 pr-6 text-body">
        {decidingRelease && releaseRemark && (
          <blockquote className="border-l-4 border-blue bg-subtle px-3 py-2">
            <b>{releaseRemark}</b>
            <small className="block text-muted-foreground">Planner remark</small>
          </blockquote>
        )}
        <dl className="grid grid-cols-6 gap-x-8 gap-y-5">
          <Fact label="SRF ID" span={3}>{reservation.srf_id ?? "-"}</Fact>
          <Fact label="Customer" span={3}>
            {reservation.customer}{reservation.is_new_customer && " (new customer)"}
          </Fact>
          <Fact label="Opportunity ID" span={3}>{reservation.opportunity_id ?? "-"}</Fact>
          <Fact label="Planner" span={3}>{reservation.planner}</Fact>
          <Fact label="Route" span={6}>
            {route.hops.map((hop, index) => (
              <span key={hopText(hop)} className="block">
                {route.hops.length > 1 && <span className="mr-3 text-muted-foreground">{index + 1}</span>}
                {hopText(hop)}
              </span>
            ))}
          </Fact>
          <Fact label="Cores" span={2}>{coreCount(reservation)}</Fact>
          <Fact label="Planned date" span={2}>{reservation.planned_date ? formatDate(reservation.planned_date) : "-"}</Fact>
          <Fact label="Requested on" span={2}>{formatDateTime(reservation.created_at)}</Fact>
        </dl>
        <section className="border-t border-border pt-6">
          <h3 className="text-body font-semibold">Core details</h3>
          {listed.length === 0 && reservation.status === "ended" && (
            <p className="mt-2 text-muted-foreground">All cores released.</p>
          )}
          {cards.length > 0 && (
            <div className="mt-3 space-y-4">
              {cards.map((card) => (
                <div key={card.number} className="tbox">
                  {route.hops.length > 1 && (
                    <div className="border-b border-border bg-raised px-3 py-2 text-xs font-semibold">
                      Segment {card.number} · {hopText(card.hop)}
                    </div>
                  )}
                  <table className={`tbl [&_td]:h-11 [&_td]:py-2 [&_td]:text-[13px] [&_th]:whitespace-normal ${
                    wideStatus ? "[&_td]:px-1 [&_th]:px-1" : "[&_td]:px-2 [&_th]:px-2"}`}>
                    <colgroup>
                      {ticking && <col className={wideStatus ? "w-9" : "w-10"} />}
                      <col className={wideStatus ? "w-10" : "w-12"} /><col />
                      <col className={wideStatus ? "w-[72px]" : "w-[104px]"} /><col className={wideStatus ? "w-[72px]" : "w-[104px]"} />
                      <col className={wideStatus ? "w-[140px]" : "w-[100px]"} />
                    </colgroup>
                    <thead>
                      <tr>
                        {ticking && <th scope="col"><span className="sr-only">Release</span></th>}
                        <th scope="col">Core</th><th scope="col">Ports</th>
                        <th scope="col">Calculated loss</th><th scope="col">Measured loss</th><th scope="col">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {card.cores.map((core) => (
                        <CoreRow key={core.core_id} reservation={reservation} core={core} flip={card.flip}
                          ticking={ticking} ticked={ticks.has(core.core_id)} onTick={() => tick(core.core_id)} />
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}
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
      {hasFooter && (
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
      )}
      {releasing && (
        <ReleaseBox reservation={reservation} onClose={() => setReleasing(false)} onChanged={afterAction}
          notify={(word) => notify(`${reservation.srf_id}: ${word}`)} />
      )}
    </>
  );
}

export function ReservationDrawer({ reservation, admin, onClose, onChanged, notify, onViewCores }: {
  reservation: Reservation; admin: boolean; onClose: () => void; onChanged: () => void;
  notify: (text: string) => void; onViewCores: ViewCores;
}) {
  const { events, error } = useReservationEvents(reservation.id, reservation.last_event_at);
  const title = (
    <span className="flex items-center justify-between gap-3">
      <span>Details</span>
      <StatusBadge reservation={reservation} />
    </span>
  );
  const cls = DRAWER_CLASS.replace("w-[460px]", "w-[560px]").replace("[&>h2]:pr-20", "");
  return (
    <Dialog title={title} onClose={onClose} cls={`${cls} flex flex-col`} backdrop>
      <DrawerBody key={reservation.id} reservation={reservation} admin={admin} events={events} error={error}
        onChanged={onChanged} onClose={onClose} notify={notify} onViewCores={onViewCores} />
    </Dialog>
  );
}
