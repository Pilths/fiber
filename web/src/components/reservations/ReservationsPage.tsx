import { useEffect, useRef, useState } from "react";
import { api } from "@/api/client";
import { Card } from "@/components/Card";
import { Toast } from "@/components/Toast";
import { FilterBar } from "@/components/reservations/FilterBar";
import { ReservationDrawer, type ViewCores } from "@/components/reservations/ReservationDrawer";
import { ReservationRow, ReservationTable } from "@/components/reservations/ReservationRow";
import type { Me } from "@/components/reservations/reservation";
import { useLoad } from "@/lib/useLoad";
import { useReservationFilter } from "@/lib/useReservationFilter";

type Scope = "all" | "mine";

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
  // Stepping inside the drawer swaps the id without adding a history entry.
  const swap = (id: number) => {
    history.replaceState(null, "", withId(id));
    setOpenId(id);
  };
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
  return { openId, open, swap, close };
}

// Reservations: one list loaded once. The server decides the scope (a planner gets only their own, an admin gets
// every planner's); an admin's My reservations tab is that list narrowed to their own on the client.
export function ReservationsPage({ me, onChanged, onViewCores }: {
  me: Me; onChanged: () => void; onViewCores: ViewCores;
}) {
  const admin = me.role === "admin";
  const [scope, setScope] = useState<Scope>("all");
  const drawer = useDrawerId();
  const [toast, setToast] = useState<string | null>(null);
  const list = useLoad(() => api.get("/api/reservations"));
  const all = list.data;
  const mine = all?.filter((reservation) => reservation.planner_id === me.id) ?? null;
  const allPlanners = admin && scope === "all";
  const filter = useReservationFilter(admin && scope === "mine" ? mine : all, allPlanners);
  const reloadAll = () => {
    list.reload();
    onChanged();
  };
  const pickScope = (next: Scope) => {
    setScope(next);
    filter.reset();
  };
  const opened = all?.find((reservation) => reservation.id === drawer.openId);
  const position = filter.shown.findIndex((reservation) => reservation.id === drawer.openId);
  const stepTo = (offset: number) => {
    const target = filter.shown[position + offset];
    return target ? () => drawer.swap(target.id) : null;
  };
  const pager = admin && position >= 0 && filter.shown.length > 1
    ? { position: position + 1, total: filter.shown.length, onPrev: stepTo(-1), onNext: stepTo(1) }
    : null;
  return (
    <>
      <Card id="res-h" title="Reservations" className="w-full">
        {admin && (
          <div role="group" aria-label="Reservations shown" className="mb-6 flex gap-2">
            <button type="button" className="chip" aria-pressed={scope === "all"} onClick={() => pickScope("all")}>
              All reservations <b>{all?.length ?? 0}</b>
            </button>
            <button type="button" className="chip" aria-pressed={scope === "mine"} onClick={() => pickScope("mine")}>
              My reservations <b>{mine?.length ?? 0}</b>
            </button>
          </div>
        )}
        <FilterBar filter={filter} showPlanner={allPlanners} />
        {list.error && <p role="alert" className="mt-4">Could not load reservations.</p>}
        {all && filter.shown.length === 0 && (
          <p className="empty mt-4">
            {filter.total === 0 ? "No reservations." : "No reservations match this view."}
          </p>
        )}
        {filter.shown.length > 0 && (
          <div className="mt-4">
            <ReservationTable showPlanner={allPlanners}>
              {filter.shown.map((reservation) => (
                <ReservationRow key={reservation.id} reservation={reservation} showPlanner={allPlanners}
                  onOpen={() => drawer.open(reservation.id)} onChanged={reloadAll} notify={setToast} />
              ))}
            </ReservationTable>
          </div>
        )}
      </Card>
      {opened && (
        <ReservationDrawer reservation={opened} admin={admin} pager={pager} onClose={drawer.close}
          onChanged={reloadAll} notify={setToast} onViewCores={onViewCores} />
      )}
      {toast && <Toast text={toast} onGone={() => setToast(null)} />}
    </>
  );
}
