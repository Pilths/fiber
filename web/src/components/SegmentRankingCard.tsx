import { useState } from "react";
import { Card } from "@/components/Card";
import { CARD_HEIGHT, selectSegments, type CapacitySegment, type Focus } from "@/lib/capacity";
import { segmentName } from "@/lib/status";

type Mode = "spare" | "used";
const RED_ABOVE = 75;
const AMBER_FROM = 50;

// Used bar: red above 75%, amber 50 to 75%, green below 50%. The percent is printed beside it.
function barColor(percent: number): string {
  if (percent > RED_ABOVE) {
    return "var(--s-cut)";
  }
  return percent >= AMBER_FROM ? "var(--s-res)" : "var(--s-free)";
}

const MODES: { mode: Mode; label: string }[] = [
  { mode: "spare", label: "Fewest available" },
  { mode: "used", label: "Most utilized" },
];

// Verified segments in the focus (and of the picked customer), worst first, top six.
export function SegmentRankingCard({ segments, focus, customerId, customerName, onClearCustomer, onClearFocus }: {
  segments: CapacitySegment[]; focus: Focus; customerId: number | null; customerName: string; onClearCustomer: () => void;
  onClearFocus: () => void;
}) {
  const [mode, setMode] = useState<Mode>("spare");
  const ranked = selectSegments(segments, { ...focus, customer: customerId })
    .filter((segment) => segment.utilisation_pct != null)
    .sort((a, b) => {
      const usedOrder = (b.utilisation_pct ?? 0) - (a.utilisation_pct ?? 0);
      const spareOrder = a.available - b.available;
      return (mode === "used" ? usedOrder || spareOrder : spareOrder || usedOrder) || segmentName(a).localeCompare(segmentName(b));
    })
  const verified = segments.filter((segment) => segment.utilisation_pct != null).length;
  const focusLabel = [focus.region, focus.route].filter(Boolean).join(" · ");
  const filtered = focusLabel !== "" || customerId != null;
  const chipClass = "inline-flex items-center gap-1.5 rounded-full border border-[var(--d-border)] bg-[var(--d-fill)] py-0.5 pr-1 pl-2.5 text-sm";
  const focusChip = focusLabel !== "" && (
    <span className={chipClass}>
      {focusLabel}
      <button type="button" aria-label="Clear filter" className="cursor-pointer rounded-full px-1.5" onClick={onClearFocus}>x</button>
    </span>
  );
  const chip = customerId != null && (
    <span className={chipClass}>
      {customerName}
      <button type="button" aria-label="Clear customer" className="cursor-pointer rounded-full px-1.5" onClick={onClearCustomer}>x</button>
    </span>
  );
  return (
    <Card id="ranking" title="Segment ranking" className={`col-span-7 ${CARD_HEIGHT}`} titleExtra={<>{focusChip}{chip}</>}
      action={
        <div className="flex gap-1" role="group" aria-label="Rank by">
          {MODES.map((each) => (
            <button key={each.mode} type="button" aria-pressed={mode === each.mode}
              className={`btn btn-sm ${mode === each.mode ? "btn-p" : ""}`} onClick={() => setMode(each.mode)}>
              {each.label}
            </button>
          ))}
          <button type="button" disabled className="btn btn-sm">Highest loss</button>
        </div>
      }>
      {filtered && <p className="mb-2 text-xs text-[var(--d-muted)]" data-testid="ranking-count">Showing {ranked.length} of {verified}</p>}
      {ranked.length === 0 ? <p className="empty">No segments</p> : (
        <div className="min-h-0 flex-1 overflow-auto">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="sticky top-0 z-10 bg-white text-left text-xs text-[var(--d-muted)]">
              <th scope="col" className="w-6 py-1.5 font-medium">#</th>
              <th scope="col" className="py-1.5 font-medium">Segment</th>
              <th scope="col" className="py-1.5 text-right font-medium">Available</th>
              <th scope="col" className="py-1.5 pl-4 font-medium">Used</th>
              <th scope="col" className="py-1.5 text-right font-medium">%</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-rule">
            {ranked.map((segment, index) => {
              const percent = segment.utilisation_pct ?? 0;
              return (
                <tr key={segment.segment_id}>
                  <td className="py-2 text-xs tabular-nums">{index + 1}</td>
                  <td className="py-2">
                    <span className="flex items-center gap-2 font-medium">
                      {segmentName(segment)}
                      {segment.fiber_cut && <span className="h-red flex-none rounded border px-1.5 text-xs">Cut</span>}
                    </span>
                    <span className="text-xs">{segment.region ?? "No region"} · {segment.route_type}</span>
                  </td>
                  <td className="py-2 text-right tabular-nums"><b>{segment.available}</b> / {segment.verified_cores}</td>
                  <td className="py-2 pl-4">
                    <div className="h-1.5 w-24 overflow-hidden rounded-sm bg-[var(--d-fill)]" aria-hidden="true">
                      <div className="h-full" style={{ width: `${percent}%`, backgroundColor: barColor(percent) }} />
                    </div>
                  </td>
                  <td className="py-2 text-right tabular-nums">{Math.round(percent)}%</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        </div>
      )}
    </Card>
  );
}
