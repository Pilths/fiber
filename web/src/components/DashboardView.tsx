import { useState } from "react";
import { api } from "@/api/client";
import { HotspotsCard } from "@/components/HotspotsCard";
import { SegmentRankingCard } from "@/components/SegmentRankingCard";
import { UtilisationCard } from "@/components/UtilisationCard";
import { avgLossPerKm, segmentsInFocus, sumCells, type Focus } from "@/lib/capacity";
import { DOT_CLASS } from "@/lib/dashStatus";
import { useLoad } from "@/lib/useLoad";

const KPI = "card flex flex-col gap-1";

// Dashboard from GET /api/capacity: KPIs and donuts follow the region and route-type focus; the customer pick
// from the hotspots only filters the segment ranking.
export function DashboardView({ version }: { version: number }) {
  const capacity = useLoad(() => api.get("/api/capacity"), [version]);
  const customers = useLoad(() => api.get("/api/capacity/customers"), [version]);
  const [focus, setFocus] = useState<Focus>({ region: null, route: "" });
  const [customerId, setCustomerId] = useState<number | null>(null);
  if (capacity.error) {
    return <div className="dash"><p className="card empty col-span-12 text-center">The dashboard could not be loaded.</p></div>;
  }
  if (!capacity.data) {
    return <div className="dash"><p className="card empty col-span-12 text-center">Loading the dashboard...</p></div>;
  }
  const { cells, segments } = capacity.data;
  const totals = sumCells(cells, focus);
  const percentOf = (count: number) => (totals.total === 0 ? 0 : Math.round((count / totals.total) * 100));
  // Share of total cores; "<1%" when some cores exist but the share is under 1%.
  const shareOf = (count: number) => (count > 0 && count / totals.total < 0.01 ? "<1%" : `${percentOf(count)}%`);
  const loss = avgLossPerKm(segmentsInFocus(segments, focus));
  const customerName = customers.data?.rows.find((row) => row.customer_id === customerId)?.name ?? "";
  return (
    <div className="dash">
      <div className="col-span-12 grid grid-cols-4 gap-4">
        <div className={KPI}>
          <span className="text-sm">Total cores</span>
          <span className="text-3xl font-semibold tabular-nums">{totals.total}</span>
          <span className="text-sm tabular-nums">Avg loss {loss ? `${loss} dB/km` : "-"}</span>
        </div>
        <div className={KPI}>
          <span className="flex items-center gap-2 text-sm"><span className={`${DOT_CLASS} bg-[var(--s-free)]`} aria-hidden="true" />Available</span>
          <span className="text-3xl font-semibold text-[var(--s-free)] tabular-nums">{totals.available}</span>
          <span className="text-sm tabular-nums">{shareOf(totals.available)} of total cores</span>
        </div>
        <div className={KPI}>
          <span className="flex items-center gap-2 text-sm"><span className={`${DOT_CLASS} bg-[var(--s-req)]`} aria-hidden="true" />Requested</span>
          <span className="text-3xl font-semibold text-[var(--s-req)] tabular-nums">{totals.requested}</span>
          <span className="text-sm tabular-nums">{shareOf(totals.requested)} of total cores</span>
        </div>
        <div className={KPI}>
          <span className="flex items-center gap-2 text-sm"><span className={`${DOT_CLASS} bg-[var(--s-res)]`} aria-hidden="true" />Reserved</span>
          <span className="text-3xl font-semibold text-[var(--s-res)] tabular-nums">{totals.reserved}</span>
          <span className="text-sm tabular-nums">{shareOf(totals.reserved)} of total cores</span>
        </div>
      </div>
      <UtilisationCard cells={cells} segments={segments} focus={focus} onFocus={setFocus} />
      <SegmentRankingCard segments={segments} focus={focus} customerId={customerId} customerName={customerName}
        onClearCustomer={() => setCustomerId(null)} />
      <HotspotsCard hotspots={customers.data} failed={customers.error} focusRegion={focus.region}
        customerId={customerId} onPick={(id) => setCustomerId(id === customerId ? null : id)} />
    </div>
  );
}
