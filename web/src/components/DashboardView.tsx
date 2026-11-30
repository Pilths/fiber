import { api } from "@/api/client";
import { Card } from "@/components/Card";
import { HotspotsCard } from "@/components/HotspotsCard";
import { UtilisationCard } from "@/components/UtilisationCard";
import { lossPerKm, statusCount, type CapacityGroup } from "@/lib/capacity";
import { DASH_COLOR, DOT_CLASS } from "@/lib/dashStatus";
import { NO_REGION, STATUSES, statusLabel } from "@/lib/status";
import { useLoad } from "@/lib/useLoad";

const MIN_LABEL_PERCENT = 8;

// One region: the Available share as the big number, a bar split by status (plain colours on a grey track), the four counts, and the measured loss per km.
function RegionCard({ group }: { group: CapacityGroup }) {
  const name = group.key ?? NO_REGION;
  const total = group.verified_cores;
  const availablePercent = total === 0 ? null : Math.round((group.available / total) * 100);
  const label = STATUSES.map((status) => `${statusCount(group, status)} ${statusLabel(status)}`).join(", ");
  return (
    <Card id={`capacity-${name.replace(/\s+/g, "-").toLowerCase()}`} title={name} className="w-[calc(25%-12px)] min-w-[260px] flex-none">
      <p className="mb-3 flex items-baseline gap-2">
        <span className="text-[40px] leading-[48px] font-bold tabular-nums">
          {availablePercent == null ? "-" : `${availablePercent}%`}
        </span>
        <span className="text-sm">Available</span>
      </p>
      <div className="mb-4 flex h-6 overflow-hidden rounded-sm bg-[var(--d-fill)]" role="img" aria-label={`${name}: ${label}`}>
        {STATUSES.map((status) => {
          const count = statusCount(group, status);
          const percent = total === 0 ? 0 : (count / total) * 100;
          return percent === 0 ? null : (
            <div key={status} style={{ width: `${percent}%`, backgroundColor: DASH_COLOR[status] }}
              className="flex items-center justify-center text-xs font-semibold text-white">
              {percent >= MIN_LABEL_PERCENT ? count : ""}
            </div>
          );
        })}
      </div>
      <ul className="mb-4 space-y-1 text-sm">
        {STATUSES.map((status) => (
          <li key={status} className="flex items-center justify-between">
            <span className="flex items-center gap-2">
              <span className={DOT_CLASS} style={{ backgroundColor: DASH_COLOR[status] }} aria-hidden="true" />
              {statusLabel(status)}
            </span>
            <span className="tabular-nums">{statusCount(group, status)}</span>
          </li>
        ))}
      </ul>
      <p className="flex items-center justify-between border-t border-rule pt-3 text-sm">
        <span>Measured loss per km</span>
        <span className="font-semibold tabular-nums">{lossPerKm(group)}</span>
      </p>
    </Card>
  );
}

// Dashboard: one card per region from GET /api/capacity. The "No region" card shows only when the API sends it.
export function DashboardView({ version }: { version: number }) {
  const capacity = useLoad(() => api.get("/api/capacity"), [version]);
  const customers = useLoad(() => api.get("/api/capacity/customers"), [version]);
  if (capacity.error) {
    return <div className="dash"><p className="card empty col-span-12 text-center">The dashboard could not be loaded.</p></div>;
  }
  if (!capacity.data) {
    return <div className="dash"><p className="card empty col-span-12 text-center">Loading the dashboard...</p></div>;
  }
  return (
    <div className="dash">
      <div className="col-span-12 flex gap-4 overflow-x-auto pb-2">
        {capacity.data.by_region.map((group) => <RegionCard key={group.key ?? NO_REGION} group={group} />)}
      </div>
      <UtilisationCard routeTypes={capacity.data.by_route_type} segments={capacity.data.segments} />
      <HotspotsCard hotspots={customers.data} failed={customers.error} />
    </div>
  );
}
