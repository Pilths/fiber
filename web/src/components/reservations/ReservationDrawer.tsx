import { useState } from "react";
import { Dialog } from "@/components/upload-parts";
import { formatDate, formatDateTime } from "@/lib/format";
import { inputCls } from "@/lib/status";
import { HistoryBody, useReservationEvents } from "@/components/reservations/ReservationHistory";
import { CardButtons, CorePicker, pickerFor } from "@/components/reservations/ReservationCard";
import { ReleaseBox } from "@/components/reservations/ReleaseBox";
import { StatusBadge } from "@/components/reservations/ReservationRow";
import { ReservationSummary } from "@/components/reservations/ReservationSummary";
import {
  lastRemarksLabel, type Reservation, useReservationAction,
} from "@/components/reservations/reservation";

const DRAWER_CLASS =
  "fixed inset-y-0 right-0 left-auto m-0 flex h-dvh max-h-dvh w-[460px] max-w-none flex-col overflow-hidden " +
  "rounded-none border-y-0 border-r-0 [&>h2]:pr-20";

const TABS = ["Overview", "Segments", "History"] as const;
type Tab = (typeof TABS)[number];

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex gap-3 py-1">
      <dt className="w-28 shrink-0 font-semibold">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

function Overview({ reservation, created }: { reservation: Reservation; created: string | null }) {
  return (
    <dl className="text-sm">
      <Row label="Customer">{reservation.customer}{reservation.is_new_customer && " (new customer)"}</Row>
      <Row label="Status"><StatusBadge status={reservation.status} /></Row>
      <Row label="Source">{reservation.imported ? "Excel import" : "Dashboard"}</Row>
      <Row label="Planned date">{formatDate(reservation.planned_date)}</Row>
      <Row label="Created">{formatDateTime(created)}</Row>
      <Row label="Updated">{formatDateTime(reservation.last_event_at)}</Row>
      {reservation.last_remarks && (
        <Row label={lastRemarksLabel(reservation)}>{reservation.last_remarks}</Row>
      )}
    </dl>
  );
}

// The footer holds the form and buttons that used to sit on the card, unchanged.
function Footer({ reservation, onChanged }: { reservation: Reservation; onChanged: () => void }) {
  const action = useReservationAction(reservation.id, onChanged);
  const [releasing, setReleasing] = useState(false);
  const held = reservation.cores.filter((core) => core.held);
  const pickable = pickerFor(action.mode, held);
  const toggle = (coreId: number) => {
    action.setPick((old) => {
      const next = new Set(old);
      if (!next.delete(coreId)) {
        next.add(coreId);
      }
      return next;
    });
  };
  return (
    <div className="space-y-2 border-t border-border pt-3">
      {pickable && (
        <CorePicker reservation={reservation} held={pickable.cores} pick={action.pick} legend={pickable.legend}
          onToggle={toggle} />
      )}
      {action.mode && (
        <label className="block text-sm font-medium">Remarks (optional)
          <input className={`${inputCls} mt-1 block w-full`} value={action.remarks}
            onChange={(event) => action.setRemarks(event.target.value)} />
        </label>
      )}
      {action.message && <p role="alert" className="text-sm font-medium text-destructive">{action.message}</p>}
      <div className="flex flex-wrap gap-2">
        <CardButtons reservation={reservation} action={action} held={held} onRelease={() => setReleasing(true)} />
      </div>
      {releasing && (
        <ReleaseBox reservation={reservation} onClose={() => setReleasing(false)} onChanged={onChanged} />
      )}
    </div>
  );
}

export function ReservationDrawer({ reservation, onClose, onChanged }: {
  reservation: Reservation; onClose: () => void; onChanged: () => void;
}) {
  const [tab, setTab] = useState<Tab>("Overview");
  const { events, error } = useReservationEvents(reservation.id, reservation.last_event_at);
  return (
    <Dialog title={`#${reservation.id} ${reservation.customer}`} onClose={onClose} cls={DRAWER_CLASS}>
      <button type="button" className="btn btn-sm absolute top-4 right-4" onClick={onClose}>Close</button>
      <div role="tablist" className="mt-3 flex gap-2">
        {TABS.map((name) => (
          <button key={name} type="button" role="tab" className="chip" aria-selected={tab === name}
            aria-pressed={tab === name} onClick={() => setTab(name)}>{name}</button>
        ))}
      </div>
      <div role="tabpanel" className="min-h-0 flex-1 space-y-2 overflow-y-auto py-3">
        {tab === "Overview" && <Overview reservation={reservation} created={events?.[0]?.at ?? null} />}
        {tab === "Segments" && <ReservationSummary reservation={reservation} variant="card" />}
        {tab === "History" && <HistoryBody events={events} error={error} />}
      </div>
      <Footer key={reservation.id} reservation={reservation} onChanged={onChanged} />
    </Dialog>
  );
}
