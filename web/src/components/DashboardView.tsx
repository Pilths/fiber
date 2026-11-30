import { api } from "@/api/client";
import type { components } from "@/api/schema";
import { Card } from "@/components/Card";
import { Icon } from "@/components/Icon";
import { BAR_CLASS, NO_REGION, STATUS, STATUSES, statusLabel, type CoreStatus } from "@/lib/status";
import { useLoad } from "@/lib/useLoad";

type Group = components["schemas"]["CapacityGroup"];

const MIN_LABEL_PERCENT = 8;
const LOSS_DECIMALS = 3;

function countOf(group: Group, status: CoreStatus): number {
  if (status === "Available") {
    return group.available;
  }
  if (status === "Requested") {
    return group.requested;
  }
  if (status === "Reserved") {
    return group.reserved;
  }
  return group.in_use;
}

function lossPerKm(group: Group): string {
  if (group.loss_per_km == null) {
    return "-";
  }
  return `${group.loss_per_km.toFixed(LOSS_DECIMALS)} dB/km`;
}

// One region: the Available share as the big number, a bar split by status (pattern and number, never colour
// alone), the four counts, and the measured loss per km.
function RegionCard({ group }: { group: Group }) {
  const name = group.key ?? NO_REGION;
  const total = group.verified_cores;
  const availablePercent = total === 0 ? null : Math.round((group.available / total) * 100);
  const label = STATUSES.map((status) => `${countOf(group, status)} ${statusLabel(status)}`).join(", ");
  return (
    <Card id={`capacity-${name.replace(/\s+/g, "-").toLowerCase()}`} title={name} className="w-[calc(25%-12px)] min-w-[260px] flex-none">
      <p className="mb-3 flex items-baseline gap-2">
        <span className="text-3xl leading-9 font-semibold tabular-nums">
          {availablePercent == null ? "-" : `${availablePercent}%`}
        </span>
        <span className="text-sm">Available</span>
      </p>
      <div className="mb-4 flex h-6 overflow-hidden rounded-sm" role="img" aria-label={`${name}: ${label}`}>
        {STATUSES.map((status) => {
          const count = countOf(group, status);
          const percent = total === 0 ? 0 : (count / total) * 100;
          return percent === 0 ? null : (
            <div key={status} style={{ width: `${percent}%` }}
              className={`flex items-center justify-center text-xs font-semibold ${BAR_CLASS[status]}`}>
              {percent >= MIN_LABEL_PERCENT ? count : ""}
            </div>
          );
        })}
      </div>
      <ul className="mb-4 space-y-1 text-sm">
        {STATUSES.map((status) => (
          <li key={status} className={`flex items-center justify-between ${STATUS[status].tone}`}>
            <span className="flex items-center gap-1.5"><Icon name={STATUS[status].icon} />{statusLabel(status)}</span>
            <span className="tabular-nums">{countOf(group, status)}</span>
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
  if (capacity.error) {
    return <p className="card empty col-span-12 text-center">The dashboard could not be loaded.</p>;
  }
  if (!capacity.data) {
    return <p className="card empty col-span-12 text-center">Loading the dashboard...</p>;
  }
  return (
    <>
      <div className="col-span-12 flex gap-4 overflow-x-auto pb-2">
        {capacity.data.by_region.map((group) => <RegionCard key={group.key ?? NO_REGION} group={group} />)}
      </div>
    </>
  );
}
