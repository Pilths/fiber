import { useEffect, useState } from "react";
import { api } from "@/api/client";
import type { components } from "@/api/schema";
import { formatDateTime } from "@/lib/format";
import { EVENT_WORD } from "@/lib/status";

export type Event = components["schemas"]["EventOut"];

function EventLine({ event }: { event: Event }) {
  const nowParts = [event.customer, event.planned_date && `planned ${event.planned_date}`].filter(Boolean);
  return (
    <li className="relative pb-4 last:pb-0">
      <span aria-hidden className="absolute top-1.5 -left-[21px] h-2 w-2 rounded-full bg-muted-foreground" />
      <span className="font-medium">{EVENT_WORD[event.type] ?? event.type}</span>{" "}
      <span className="ml-1 text-xs text-muted-foreground">
        by {event.user} · {formatDateTime(event.at)}
        {(event.customer || event.planned_date) && ` · now ${nowParts.join(", ")}`}
      </span>
      {event.remarks && (
        <blockquote className="mt-1 border-l-2 border-border pl-2 text-muted-foreground">{event.remarks}</blockquote>
      )}
    </li>
  );
}

export function HistoryBody({ events, error }: { events: Event[] | null; error: boolean }) {
  if (error) {
    return <p role="alert" className="mt-2 text-red">Could not load the history.</p>;
  }
  if (!events) {
    return <p className="mt-2 text-muted-foreground">Loading…</p>;
  }
  return (
    <ol className="mt-3 ml-1 border-l-2 border-rule pl-4">
      {events.map((event) => <EventLine key={event.id} event={event} />)}
    </ol>
  );
}

// Events newest first as a table. Planned shows only on a correction (the API gives no other per-event date);
// `fallbackPlanned` fills the Requested row when nothing was ever corrected.
export function HistoryTable({ events, error, fallbackPlanned }: {
  events: Event[] | null; error: boolean; fallbackPlanned: string | null;
}) {
  if (error || !events) {
    return <HistoryBody events={events} error={error} />;
  }
  const corrected = events.some((event) => event.type === "corrected");
  return (
    <table className="tbl mt-2 bg-white" data-testid="res-history">
      <thead><tr>
        <th scope="col" className="w-40">Date</th><th scope="col" className="w-28">Action</th>
        <th scope="col" className="w-32">By</th><th scope="col" className="w-24">Cores</th>
        <th scope="col" className="w-28">Planned</th><th scope="col">Remark</th>
      </tr></thead>
      <tbody>
        {[...events].reverse().map((event) => (
          <tr key={event.id}>
            <td>{formatDateTime(event.at)}</td>
            <td>{EVENT_WORD[event.type] ?? event.type}</td>
            <td>{event.user}</td>
            <td>{event.cores.length ? event.cores.map((core) => core.number).join(", ") : "—"}</td>
            <td>{event.planned_date ?? (event.type === "requested" && !corrected ? fallbackPlanned : null) ?? "—"}</td>
            <td>{event.remarks ?? "—"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// The reservation's events, loaded again when `version` (its last event time) changes.
export function useReservationEvents(reservationId: number, version: string | null) {
  const [events, setEvents] = useState<Event[] | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    let stale = false;
    api.get("/api/reservations/{reservation_id}/history", { path: { reservation_id: reservationId } })
      .then((loaded) => {
        if (!stale) {
          setEvents(loaded);
          setError(false);
        }
      })
      .catch(() => {
        if (!stale) {
          setError(true);
        }
      });
    return () => {
      stale = true;
    };
  }, [reservationId, version]);
  return { events, error };
}

// "History" disclosure: the reservation's events in order, loaded on first open.
export function ReservationHistory({ reservationId }: { reservationId: number }) {
  const [events, setEvents] = useState<Event[] | null>(null);
  const [error, setError] = useState(false);
  const load = (event: React.SyntheticEvent<HTMLDetailsElement>) => {
    if (!event.currentTarget.open) {
      return;
    }
    api.get("/api/reservations/{reservation_id}/history", { path: { reservation_id: reservationId } })
      .then((loaded) => {
        setEvents(loaded);
        setError(false);
      })
      .catch(() => setError(true));
  };
  return (
    <details className="text-sm" onToggle={load} data-testid="res-history">
      <summary className="w-fit cursor-pointer font-semibold text-blue underline underline-offset-2">History</summary>
      <HistoryBody events={events} error={error} />
    </details>
  );
}
