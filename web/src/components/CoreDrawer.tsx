import { useCallback, useEffect, useState, type ReactNode } from "react";
import { api, errorText, resAction } from "@/api/client";
import type { components } from "@/api/schema";
import { Icon } from "@/components/Icon";
import { Blank } from "@/components/LossCard";
import { MeasurementDialog } from "@/components/MeasurementDialog";
import { PortsDialog } from "@/components/PortsDialog";
import { ReleaseBox } from "@/components/reservations/ReleaseBox";
import type { Reservation } from "@/components/reservations/reservation";
import { Dialog } from "@/components/upload-parts";
import { LossDeviation } from "@/lib/lossLevel";
import { parsePortLabel } from "@/lib/portLabel";
import { db, EVENT_WORD, segmentName, STATUS, statusLabel } from "@/lib/status";
import { formatDate, formatDateTime } from "@/lib/format";
import type { Detail, Inventory } from "@/lib/useInventory";

type Core = components["schemas"]["CoreDetail"];
type Holder = components["schemas"]["Holder"];
type Item = components["schemas"]["CoreHistoryItem"];
type Me = components["schemas"]["CurrentUser"];
type CoreLoss = components["schemas"]["CoreLoss"];

// The side drawer box; the reservation drawer uses it too.
export const DRAWER_CLASS =
  "fixed inset-y-0 right-0 left-auto m-0 h-dvh max-h-dvh w-[460px] max-w-none overflow-y-auto rounded-none " +
  "border-y-0 border-r-0 [&>h2]:pr-20";
const ERROR_CLASS = "mt-4 rounded-md border border-red bg-red-bg px-3 py-2 text-body font-semibold text-red";

function dataEditText(item: Item): string {
  if (item.type !== "status") {
    return `${item.type} changed to ${item.new_value ?? "blank"}`;
  }
  if (item.new_value == null) {
    return "Marked -";
  }
  return `Marked ${statusLabel(item.new_value)}`;
}

function historyLine(item: Item): string {
  if (item.kind === "data_edit") {
    return `${dataEditText(item)} by ${item.user}`;
  }
  return `${EVENT_WORD[item.type] ?? item.type} by ${item.user}`;
}

// The drawer's data (history and holder) and its reservation actions.
function useCoreDrawer(core: Core, me: Me, onChanged: () => void) {
  const [items, setItems] = useState<Item[] | null>(null);
  const [holder, setHolder] = useState<Holder | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const admin = me.role === "admin";

  const load = useCallback(() => {
    api.get("/api/cores/{core_id}/history", { path: { core_id: core.id } })
      .then(setItems)
      .catch(() => setError("Could not load the history."));
    api.get("/api/cores/{core_id}", { path: { core_id: core.id } })
      .then((detail) => setHolder(detail.holder))
      .catch(() => setHolder(null));
  }, [core.id]);
  useEffect(load, [load, core.status]);

  const act = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
      onChanged();
      load();
    } catch (failure) {
      setError(errorText(failure, "Action failed. Try again."));
    } finally {
      setBusy(false);
    }
  };
  const changedAndReload = () => {
    onChanged();
    load();
  };

  return { items, holder, error, setError, busy, admin, act, changedAndReload };
}

type Drawer = ReturnType<typeof useCoreDrawer>;

// Core detail: right-side drawer on the native <dialog> (Esc closes, focus returns to the cell or row that opened it).
// The holder comes from GET /api/cores/{id}: everyone sees who holds a core; buttons follow holder.actions.
// Loss is per core: `calc` is the core's calculated loss (the segment's formula when the core has no row),
// `loss` its tests.
export function CoreDrawer({ core, segment, ends, me, onClose, onChanged, loss, calc }: {
  core: Core;
  segment: string;
  ends: [string, string];
  me: Me;
  onClose: () => void;
  onChanged: () => void;
  loss: CoreLoss | null;
  calc: number | null;
}) {
  const drawer = useCoreDrawer(core, me, onChanged);
  const [editingPorts, setEditingPorts] = useState(false);
  const [addingTest, setAddingTest] = useState(false);
  const look = STATUS[core.status];
  const holder = drawer.holder;
  const hasPorts = core.port_a || core.port_b;

  return (
    <Dialog title={`Core ${core.number} on ${segment}`} onClose={onClose} cls={DRAWER_CLASS} backdrop>
      <button type="button" className="btn btn-sm absolute top-4 right-4" onClick={onClose}
        aria-label="Close core detail">
        Close
      </button>
      <div className="mt-3 flex flex-wrap items-center gap-2" data-testid="core-status">
        <span className={`inline-flex items-center gap-1.5 font-semibold ${look.tone}`}>
          <Icon name={look.icon} />{statusLabel(core.status)}
        </span>
        {holder?.stale && <span className="pill h-amber"><Icon name="lo" />Stale</span>}
        {holder?.state === "release_requested" && (
          <span className="pill h-blue"><Icon name="ex" />Release requested</span>
        )}
      </div>
      <CoreFacts core={core} ends={ends} loss={loss} calc={calc} />
      {drawer.admin && (
        <div className="mt-3 flex gap-2">
          <button type="button" className="btn btn-sm" onClick={() => setEditingPorts(true)}>
            {hasPorts ? "Edit ports" : "Add ports"}
          </button>
          <button type="button" className="btn btn-sm" onClick={() => setAddingTest(true)}>Add test</button>
        </div>
      )}
      {editingPorts && (
        <PortsDialog core={core} ends={ends} onClose={() => setEditingPorts(false)}
          onSaved={drawer.changedAndReload} />
      )}
      {addingTest && (
        <MeasurementDialog core={core} onClose={() => setAddingTest(false)} onSaved={drawer.changedAndReload} />
      )}

      {drawer.error && <p role="alert" className={ERROR_CLASS}>{drawer.error}</p>}

      <ReservationActions core={core} drawer={drawer} />
      <CoreHistory items={drawer.items} admin={drawer.admin} />
    </Dialog>
  );
}

const EMPTY = "-"; // same dash as the reservation drawer

// One label/value cell, same look as the reservation drawer. An empty value is a dash, so every core has the same layout.
function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="lbl">{label}</dt>
      <dd className="mt-1 min-w-0 break-words text-body font-medium">{children ?? EMPTY}</dd>
    </div>
  );
}

function FactGroup({ children, cols = 2 }: { children: ReactNode; cols?: 2 | 4 }) {
  const grid = cols === 4 ? "grid-cols-[2fr_1fr_1fr_1fr]" : "grid-cols-2";
  return <dl className={`mt-5 grid ${grid} gap-x-8 gap-y-5 border-t border-border pt-5`}>{children}</dl>;
}

// One end's port, split into frame, module, tray and port. An ODF has no module or tray (dashes). A label that does not
// parse (older free text) shows whole in the first cell.
function PortFacts({ site, label }: { site: string; label: string | null }) {
  const parts = label ? parsePortLabel(label) : null;
  const frame = parts ? `${parts.kind}${parts.values[0]}` : label;
  const module = parts?.kind === "FDF" ? `MOD${parts.values[1]}` : null;
  const tray = parts?.kind === "FDF" ? `T${parts.values[2]}` : null;
  const port = parts ? `P${parts.values[parts.values.length - 1]}` : null;
  return (
    <>
      <Fact label={site}>{frame}</Fact>
      <Fact label="Module">{module}</Fact>
      <Fact label="Tray">{tray}</Fact>
      <Fact label="Port">{port}</Fact>
    </>
  );
}

function CoreFacts({ core, ends, loss, calc }: {
  core: Core; ends: [string, string]; loss: CoreLoss | null; calc: number | null;
}) {
  return (
    <>
      <FactGroup>
        <Fact label="Customer">{core.customer}</Fact>
        <Fact label="Planner">{core.planner}</Fact>
        <Fact label="SRF ID">{core.srf_id}</Fact>
        <Fact label="Opportunity ID">{core.opportunity_id}</Fact>
      </FactGroup>
      <FactGroup>
        <Fact label="Requested on">{core.requested_at ? formatDateTime(core.requested_at) : null}</Fact>
        <Fact label="Planned date">{core.planned_date ? formatDate(core.planned_date) : null}</Fact>
        <Fact label="Approved on">{core.approved_at ? formatDateTime(core.approved_at) : null}</Fact>
        <Fact label="Days held">{core.age_days}</Fact>
      </FactGroup>
      <FactGroup cols={4}>
        <PortFacts site={ends[0]} label={core.port_a} />
        <PortFacts site={ends[1]} label={core.port_b} />
      </FactGroup>
      <FactGroup>
        <Fact label="Calculated loss">{calc == null ? null : db(calc)}</Fact>
        <Fact label="Measured loss">{loss ? db(loss.measured_db) : <Blank>Not tested</Blank>}</Fact>
        <Fact label="Deviation">
          {loss ? <LossDeviation loss={loss} detail={loss.difference_db == null ? undefined : db(loss.difference_db)} /> : null}
        </Fact>
        <Fact label="Test method">{loss?.test_method}</Fact>
        <Fact label="Tested on">{loss?.tested_on ? formatDate(loss.tested_on) : null}</Fact>
      </FactGroup>
    </>
  );
}

// Keep, Request release (planner, this core) and Release (admin, opens the Release box), as holder.actions allows.
function ReservationActions({ core, drawer }: { core: Core; drawer: Drawer }) {
  const [releasing, setReleasing] = useState<Reservation | null>(null);
  const holder = drawer.holder;
  if (!holder) {
    return null;
  }
  const allows = (name: string) => holder.actions.includes(name);
  const markable = allows("mark-in-service") && core.status === "Reserved";
  const undoable = allows("undo-in-service") && core.status === "In use";
  if (!allows("keep") && !allows("request-release") && !allows("release") && !markable && !undoable) {
    return null;
  }
  const reservationId = holder.reservation_id;
  const keep = () => drawer.act(() => resAction(reservationId, "keep"));
  const requestRelease = () => drawer.act(() => resAction(reservationId, "request-release", { cores: [core.id] }));
  const setService = (action: "mark-in-service" | "undo-in-service") => {
    drawer.act(() => resAction(reservationId, action, { cores: [core.id] }));
  };
  const openRelease = () => {
    drawer.setError(null);
    api.get("/api/reservations/{rid}", { path: { rid: reservationId } })
      .then(setReleasing)
      .catch((failure) => drawer.setError(errorText(failure, "Could not load the reservation. Try again.")));
  };
  return (
    <div className="mt-4 flex flex-wrap gap-2 border-t pt-4">
      {allows("keep") && <button type="button" className="btn" disabled={drawer.busy} onClick={keep}>Keep</button>}
      {allows("request-release") && core.status !== "In use" && (
        <button type="button" className="btn" disabled={drawer.busy} onClick={requestRelease}>
          Request release of core {core.number}
        </button>
      )}
      {allows("release") && core.status !== "In use" && (
        <button type="button" className="btn btn-p" disabled={drawer.busy} onClick={openRelease}>Release</button>
      )}
      {markable && (
        <button type="button" className="btn" disabled={drawer.busy} onClick={() => setService("mark-in-service")}>
          Mark In service
        </button>
      )}
      {undoable && (
        <button type="button" className="btn" disabled={drawer.busy} onClick={() => setService("undo-in-service")}>
          Set back to Reserved
        </button>
      )}
      {releasing && (
        <ReleaseBox reservation={releasing} onClose={() => setReleasing(null)} onChanged={drawer.changedAndReload} />
      )}
    </div>
  );
}

function CoreHistory({ items, admin }: { items: Item[] | null; admin: boolean }) {
  return (
    <>
      <h3 className="mt-5 border-t pt-4 text-sm font-semibold">History</h3>
      <HistoryList items={items} admin={admin} />
    </>
  );
}

function HistoryList({ items, admin }: { items: Item[] | null; admin: boolean }) {
  if (!items) {
    return <p className="mt-2 text-body text-muted-foreground">Loading…</p>;
  }
  if (items.length === 0) {
    return (
      <p className="mt-2 text-body text-muted-foreground">
        No events on this core{admin ? "" : " that you can see"}.
      </p>
    );
  }
  return (
    <ol className="mt-2 text-body" aria-label="Core history, newest first">
      {items.map((item, i) => (
        <li key={i} className="border-b border-rule py-2 last:border-b-0">
          <span className="font-semibold">{historyLine(item)}</span>
          {item.reservation_id != null && (
            <span className="text-muted-foreground"> (reservation #{item.reservation_id})</span>
          )}
          <span className="block text-muted-foreground">{formatDateTime(item.at)}</span>
          {item.remarks && <span className="block">Remarks: {item.remarks}</span>}
        </li>
      ))}
    </ol>
  );
}

// The drawer for one core of the open segment, with that core's loss row (or the segment's formula).
export function CoreDrawerForSegment({ inventory, detail, coreId, me, onChanged }: {
  inventory: Inventory;
  detail: Detail;
  coreId: number;
  me: Me;
  onChanged: () => void;
}) {
  const core = detail.cores.find((each) => each.id === coreId)!;
  const segmentLoss = inventory.segmentLoss;
  const coreLoss = segmentLoss?.cores.find((row) => row.core_id === coreId) ?? null;
  const calculated = coreLoss?.calculated_db ?? segmentLoss?.calculated_db ?? null;
  return (
    <CoreDrawer key={coreId} core={core} segment={segmentName(detail)} ends={[detail.site_a, detail.site_b]}
      me={me} onClose={() => inventory.setDrawerCore(null)} onChanged={onChanged} loss={coreLoss}
      calc={calculated} />
  );
}
