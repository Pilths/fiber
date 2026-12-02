import { useEffect, useRef, useState } from "react";
import { api } from "@/api/client";
import { useLoad } from "@/lib/useLoad";
import { NeedsReview } from "@/components/reservations/NeedsReview";
import { ReservationDrawer } from "@/components/reservations/ReservationDrawer";
import { ReservationRow, STATUS_BADGE } from "@/components/reservations/ReservationRow";
import type { Me, Reservation } from "@/components/reservations/reservation";

type Chip = "All" | "Action needed" | "Awaiting approval" | "Stale";
type Sort = "newest" | "oldest" | "updated";

const SORTS: [Sort, string][] = [["newest", "Newest first"], ["oldest", "Oldest first"], ["updated", "Recently updated"]];
const STATUSES: Reservation["status"][] = ["pending", "approved", "rejected", "withdrawn", "ended"];

const CHIPS: Chip[] = ["All", "Action needed", "Awaiting approval", "Stale"];

const EMPTY_TEXT: Record<Chip, string> = {
  All: "No reservations.",
  "Action needed": "Nothing needs action.",
  "Awaiting approval": "No reservations awaiting approval.",
  Stale: "No stale reservations.",
};

// Which of the planner's reservations each chip shows. Action needed = the ones in GET /api/needs-review.
function chipFilter(chip: Chip, needsAction: Set<number>): (reservation: Reservation) => boolean {
  if (chip === "Action needed") {
    return (reservation) => needsAction.has(reservation.id);
  }
  if (chip === "Awaiting approval") {
    return (reservation) => reservation.status === "pending";
  }
  if (chip === "Stale") {
    return (reservation) => reservation.stale;
  }
  return () => true;
}

function readId(): number | null {
  const id = Number(new URLSearchParams(location.search).get("id"));
  return Number.isInteger(id) && id > 0 ? id : null;
}

function withId(id: number | null): string {
  const url = new URL(location.href);
  if (id === null) {
    url.searchParams.delete("id");
  } else {
    url.searchParams.set("id", String(id));
  }
  return url.toString();
}

function sorted(list: Reservation[], sort: Sort): Reservation[] {
  const copy = [...list];
  if (sort === "oldest") {
    return copy.sort((a, b) => a.id - b.id);
  }
  if (sort === "updated") {
    return copy.sort((a, b) => (b.last_event_at ?? "").localeCompare(a.last_event_at ?? ""));
  }
  return copy.sort((a, b) => b.id - a.id);
}

// The open drawer lives in the URL (?id=): opening adds a history entry, Back or Esc closes it.
function useDrawerId() {
  const [openId, setOpenId] = useState(readId);
  const pushed = useRef(false);
  useEffect(() => {
    const sync = () => setOpenId(readId());
    addEventListener("popstate", sync);
    return () => {
      removeEventListener("popstate", sync);
      history.replaceState(null, "", withId(null));
    };
  }, []);
  const open = (id: number) => {
    history.pushState(null, "", withId(id));
    pushed.current = true;
    setOpenId(id);
  };
  const close = () => {
    if (pushed.current) {
      pushed.current = false;
      history.back();
      return;
    }
    history.replaceState(null, "", withId(null));
    setOpenId(null);
  };
  return { openId, open, close };
}

// My reservations: loaded once, filtered on the client by chip. The needs-review list is loaded here too and
// shared with the Action needed section below, so it is fetched once. Only admins get that section: it lists
// every planner's items, while for a planner it would repeat the Action needed chip.
export function MyReservations({ me, onChanged }: { me: Me; onChanged: () => void }) {
  const [chip, setChip] = useState<Chip>("All");
  const [term, setTerm] = useState("");
  const [status, setStatus] = useState<"" | Reservation["status"]>("");
  const [sort, setSort] = useState<Sort>("newest");
  const drawer = useDrawerId();
  const mine = useLoad(() => api.get("/api/reservations", { query: { mine: true } }));
  const review = useLoad(() => api.get("/api/needs-review"));
  const needsAction = new Set((review.data ?? []).map((item) => item.reservation.id));
  const reloadAll = () => {
    mine.reload();
    review.reload();
    onChanged();
  };
  const countOf = (name: Chip) => (mine.data ?? []).filter(chipFilter(name, needsAction)).length;
  // ponytail: matches against all of a reservation's text (customer, segments, cores, ports); no per-field index
  const needle = term.trim().toLowerCase();
  const filtered = mine.data
    ?.filter(chipFilter(chip, needsAction))
    .filter((reservation) => !status || reservation.status === status)
    .filter((reservation) => !needle || JSON.stringify(reservation).toLowerCase().includes(needle));
  const shown = filtered && sorted(filtered, sort);
  const opened = mine.data?.find((reservation) => reservation.id === drawer.openId);
  return (
    <>
      <section aria-labelledby="mine-h" className="card mx-auto w-full max-w-4xl space-y-3">
        <h2 id="mine-h" className="text-base leading-6 font-semibold">My reservations</h2>
        <input type="search" className="field" aria-label="Search my reservations"
          placeholder="Search customer, site, segment or core" value={term}
          onChange={(event) => setTerm(event.target.value)} />
        <div role="group" aria-label="Filter reservations" className="flex gap-2">
          {CHIPS.filter((name) => name === "All" || name === chip || !mine.data || countOf(name) > 0).map((name) => (
            <button key={name} type="button" className="chip" aria-pressed={chip === name} onClick={() => setChip(name)}>
              {name} {mine.data ? countOf(name) : ""}
            </button>
          ))}
          <select className="field ml-auto w-auto" aria-label="Status" value={status}
            onChange={(event) => setStatus(event.target.value as "" | Reservation["status"])}>
            <option value="">All statuses</option>
            {STATUSES.map((name) => <option key={name} value={name}>{STATUS_BADGE[name].label}</option>)}
          </select>
          <select className="field w-auto" aria-label="Sort" value={sort}
            onChange={(event) => setSort(event.target.value as Sort)}>
            {SORTS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </div>
        {mine.error && <p role="alert">Could not load reservations.</p>}
        {shown && shown.length === 0 && <p>{EMPTY_TEXT[chip]}</p>}
        <ul className="space-y-3">
          {shown?.map((reservation) => (
            <ReservationRow key={reservation.id} reservation={reservation} onOpen={() => drawer.open(reservation.id)}
              onChanged={reloadAll} />
          ))}
        </ul>
      </section>
      {opened && <ReservationDrawer reservation={opened} onClose={drawer.close} onChanged={reloadAll} />}
      {me.role === "admin" && (
        <NeedsReview data={review.data} error={review.error} onChanged={reloadAll} />
      )}
    </>
  );
}
