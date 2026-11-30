import { useState } from "react";
import { Card } from "@/components/Card";
import { CARD_HEIGHT, lossPerKm, statusCount, type CapacityGroup, type CapacitySegment } from "@/lib/capacity";
import { DASH_COLOR, DOT_CLASS } from "@/lib/dashStatus";
import { STATUSES, segmentName, statusLabel } from "@/lib/status";
import type { CoreStatus } from "@/lib/status";

type UtilisationView = "type" | "segment";
const VIEW_LABEL: Record<UtilisationView, string> = { type: "Route type", segment: "Segment" };

const DONUT_RADIUS = 52;
const DONUT_STROKE = 20;
const DONUT_SIZE = 140;
const CIRCUMFERENCE = 2 * Math.PI * DONUT_RADIUS;
// Slice order around the ring, starting at the top; Available is the rest.
const RING_ORDER: CoreStatus[] = ["In use", "Reserved", "Requested", "Available"];

function ViewSwitch({ view, onView }: { view: UtilisationView; onView: (view: UtilisationView) => void }) {
  return (
    <div className="flex gap-1" role="group" aria-label="Utilisation view">
      {(["type", "segment"] as const).map((each) => (
        <button key={each} type="button" aria-pressed={view === each}
          className={`btn btn-sm ${view === each ? "btn-p" : ""}`} onClick={() => onView(each)}>
          {VIEW_LABEL[each]}
        </button>
      ))}
    </div>
  );
}

// A ring split by status with the used share in the middle (Requested + Reserved + In service of verified cores).
function Donut({ group }: { group: CapacityGroup }) {
  const total = group.verified_cores;
  const label = STATUSES.map((status) => `${statusCount(group, status)} ${statusLabel(status)}`).join(", ");
  const slices = RING_ORDER.map((status, index) => ({
    status,
    length: total === 0 ? 0 : (statusCount(group, status) / total) * CIRCUMFERENCE,
    start: RING_ORDER.slice(0, index).reduce(
      (sum, earlier) => sum + (total === 0 ? 0 : (statusCount(group, earlier) / total) * CIRCUMFERENCE), 0),
  }));
  return (
    <div className="relative mx-auto mb-4" style={{ width: DONUT_SIZE, height: DONUT_SIZE }}>
      <svg width={DONUT_SIZE} height={DONUT_SIZE} viewBox={`0 0 ${DONUT_SIZE} ${DONUT_SIZE}`} role="img"
        aria-label={`${group.key}: ${group.utilisation_pct ?? 0}% used. ${label}`}>
        <g transform={`rotate(-90 ${DONUT_SIZE / 2} ${DONUT_SIZE / 2})`}>
          <circle cx={DONUT_SIZE / 2} cy={DONUT_SIZE / 2} r={DONUT_RADIUS} fill="none" stroke="var(--d-fill)"
            strokeWidth={DONUT_STROKE} />
          {slices.map(({ status, length, start }) => length === 0 ? null : (
            <circle key={status} cx={DONUT_SIZE / 2} cy={DONUT_SIZE / 2} r={DONUT_RADIUS} fill="none"
              stroke={DASH_COLOR[status]} strokeWidth={DONUT_STROKE}
              strokeDasharray={`${length} ${CIRCUMFERENCE - length}`} strokeDashoffset={-start} />
          ))}
        </g>
      </svg>
      <span className="absolute inset-0 flex flex-col items-center justify-center leading-tight">
        <span className="text-xl font-semibold tabular-nums">
          {group.utilisation_pct == null ? "-" : `${Math.round(group.utilisation_pct)}%`}
        </span>
        <span className="text-xs">used</span>
      </span>
    </div>
  );
}

function RouteTypeColumn({ group }: { group: CapacityGroup }) {
  const name = group.key ?? "";
  return (
    <div>
      <h3 className="mb-3 text-center text-sm font-semibold">{name}</h3>
      <Donut group={group} />
      <ul className="mb-3 space-y-1 text-sm">
        {STATUSES.map((status) => (
          <li key={status} className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-2">
              <span className={DOT_CLASS} style={{ backgroundColor: DASH_COLOR[status] }} aria-hidden="true" />
              {statusLabel(status)}
            </span>
            <span className="tabular-nums">{statusCount(group, status)}</span>
          </li>
        ))}
      </ul>
      <p className="flex flex-wrap items-baseline justify-between gap-x-2 border-t border-rule pt-2 text-sm">
        <span>Loss per km</span>
        <span className="font-semibold tabular-nums">{lossPerKm(group)}</span>
      </p>
    </div>
  );
}

// Verified segments only (utilisation_pct is null otherwise), most used first; a cut segment keeps its Cut chip.
function SegmentRanking({ segments }: { segments: CapacitySegment[] }) {
  const ranked = segments
    .filter((segment) => segment.utilisation_pct != null)
    .sort((a, b) => (b.utilisation_pct ?? 0) - (a.utilisation_pct ?? 0) || segmentName(a).localeCompare(segmentName(b)));
  if (ranked.length === 0) {
    return <p className="empty">No verified segments.</p>;
  }
  return (
    <ul className="divide-y divide-rule">
      {ranked.map((segment) => {
        const percent = segment.utilisation_pct ?? 0;
        return (
          <li key={segment.segment_id} className="grid grid-cols-[minmax(0,1.3fr)_minmax(0,1.4fr)_3rem] items-center gap-4 py-2.5">
            <span className="flex min-w-0 items-center gap-2 text-sm font-semibold">
              <span className="truncate">{segmentName(segment)}</span>
              {segment.fiber_cut && <span className="h-red flex-none rounded border px-1.5 text-xs">Cut</span>}
            </span>
            <div className="h-2.5 overflow-hidden rounded-sm bg-[var(--d-fill)]" aria-hidden="true">
              <div className="h-full" style={{ width: `${percent}%`, backgroundColor: DASH_COLOR.Reserved }} />
            </div>
            <span className="text-right text-sm font-semibold tabular-nums">{Math.round(percent)}%</span>
          </li>
        );
      })}
    </ul>
  );
}

// Utilisation = (Requested + Reserved + In service) / verified cores. Route type view: one donut per type;
// Segment view: every verified segment ranked.
export function UtilisationCard({ routeTypes, segments }: { routeTypes: CapacityGroup[]; segments: CapacitySegment[] }) {
  const [view, setView] = useState<UtilisationView>("type");
  return (
    <Card id="utilisation" title="Utilisation" className={`col-span-7 ${CARD_HEIGHT}`}
      action={<ViewSwitch view={view} onView={setView} />}>
      <div className="min-h-0 flex-1 overflow-y-auto">
        {view === "type" ? (
          <div className="grid grid-cols-4 gap-4">
            {routeTypes.map((group) => <RouteTypeColumn key={group.key} group={group} />)}
          </div>
        ) : <SegmentRanking segments={segments} />}
      </div>
    </Card>
  );
}
