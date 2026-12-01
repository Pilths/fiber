import { Card } from "@/components/Card";
import { avgLossPerKm, DONUT_REGIONS, ROUTE_TYPES, segmentsInFocus, sumCells, usedPercent, type CapacityGroup, type CapacitySegment, type Focus, type Totals } from "@/lib/capacity";
import { DASH_COLOR, DOT_CLASS } from "@/lib/dashStatus";

const DONUT_RADIUS = 48;
const DONUT_STROKE = 13;
const DONUT_SIZE = 124;
const CENTER = DONUT_SIZE / 2;
const CIRCUMFERENCE = 2 * Math.PI * DONUT_RADIUS;
const SLICE_GAP = 2;

const SLICES: { label: string; color: string; pick: (totals: Totals) => number }[] = [
  { label: "Available", color: DASH_COLOR.Available, pick: (totals) => totals.available },
  { label: "Requested", color: DASH_COLOR.Requested, pick: (totals) => totals.requested },
  { label: "Reserved", color: DASH_COLOR.Reserved, pick: (totals) => totals.reserved },
  { label: "In service", color: DASH_COLOR["In use"], pick: (totals) => totals.in_use },
];

// A ring split by status with the used share in the middle; a dash in the ring when the region has no cores.
function Donut({ totals }: { totals: Totals }) {
  const starts = SLICES.map((_, index) => SLICES.slice(0, index).reduce((sum, earlier) => sum + earlier.pick(totals), 0));
  return (
    <svg width={DONUT_SIZE} height={DONUT_SIZE} viewBox={`0 0 ${DONUT_SIZE} ${DONUT_SIZE}`} className="mx-auto block" aria-hidden="true">
      <circle cx={CENTER} cy={CENTER} r={DONUT_RADIUS} fill="none" stroke="var(--d-fill)" strokeWidth={DONUT_STROKE} />
      {SLICES.map((slice, index) => {
        const count = slice.pick(totals);
        if (count === 0 || totals.total === 0) {
          return null;
        }
        const length = (count / totals.total) * CIRCUMFERENCE;
        const draw = Math.max(length - SLICE_GAP, 1.2);
        const start = (starts[index] / totals.total) * CIRCUMFERENCE;
        return (
          <circle key={slice.label} cx={CENTER} cy={CENTER} r={DONUT_RADIUS} fill="none" stroke={slice.color}
            strokeWidth={DONUT_STROKE} strokeDasharray={`${draw} ${CIRCUMFERENCE - draw}`} strokeDashoffset={-start}
            transform={`rotate(-90 ${CENTER} ${CENTER})`} />
        );
      })}
      {totals.total === 0 ? (
        <text x={CENTER} y="71" textAnchor="middle" fontSize="24" fill="var(--d-muted)">-</text>
      ) : (
        <>
          <text x={CENTER} y="64" textAnchor="middle" fontSize="22" fontWeight="600" fill="var(--d-text)">{usedPercent(totals)}%</text>
          <text x={CENTER} y="80" textAnchor="middle" fontSize="11" fill="var(--d-muted)">used</text>
        </>
      )}
    </svg>
  );
}

function RegionDonut({ region, cells, segments, focus, onFocus }: {
  region: string; cells: CapacityGroup[]; segments: CapacitySegment[]; focus: Focus; onFocus: (focus: Focus) => void;
}) {
  const totals = sumCells(cells, { region, route: focus.route });
  const empty = totals.total === 0;
  const loss = avgLossPerKm(segmentsInFocus(segments, { region, route: focus.route }));
  const on = focus.region === region;
  const value = (count: number) => (empty ? "-" : count);
  return (
    <button type="button" disabled={empty} aria-pressed={on}
      className={`flex flex-col items-center rounded-xl border px-2 pt-3 pb-2.5 text-center enabled:cursor-pointer enabled:hover:bg-[var(--d-fill)] disabled:opacity-60 ${on ? "border-[var(--d-text)] bg-[var(--d-fill)]" : "border-transparent"}`}
      onClick={() => onFocus({ ...focus, region: on ? null : region })}>
      <span className="mb-1.5 text-sm font-semibold">{region}</span>
      <Donut totals={totals} />
      <table className="mx-auto mt-2.5 w-[170px] border-collapse text-xs">
        <tbody>
          {SLICES.map((slice) => (
            <tr key={slice.label}>
              <td className="py-0.5 text-left"><span className={`${DOT_CLASS} mr-1.5`} style={{ backgroundColor: slice.color }} aria-hidden="true" />{slice.label}</td>
              <td className="text-right font-semibold tabular-nums">{value(slice.pick(totals))}</td>
            </tr>
          ))}
          <tr className="border-t border-rule">
            <td className="pt-1.5 pl-3.5 text-left">Avg loss/km</td>
            <td className="pt-1.5 text-right font-semibold tabular-nums">{empty || loss == null ? "-" : `${loss} dB`}</td>
          </tr>
        </tbody>
      </table>
    </button>
  );
}

function RouteSwitch({ route, onRoute }: { route: string; onRoute: (route: string) => void }) {
  return (
    <div className="flex items-center gap-2 text-sm">
      Route type
      <div className="flex gap-1" role="group" aria-label="Route type">
        {["", ...ROUTE_TYPES].map((each) => (
          <button key={each} type="button" aria-pressed={route === each}
            className={`btn btn-sm ${route === each ? "btn-p" : ""}`} onClick={() => onRoute(each)}>
            {each || "All"}
          </button>
        ))}
      </div>
    </div>
  );
}

// Utilization: one donut per region for the chosen route type; clicking a region focuses the dashboard on it.
export function UtilisationCard({ cells, segments, focus, onFocus }: {
  cells: CapacityGroup[]; segments: CapacitySegment[]; focus: Focus; onFocus: (focus: Focus) => void;
}) {
  const label = [focus.region, focus.route].filter(Boolean).join(" · ");
  return (
    <Card id="utilisation" title="Utilization" className="col-span-12"
      action={<RouteSwitch route={focus.route} onRoute={(route) => onFocus({ ...focus, route })} />}>
      <div className="grid grid-cols-4 gap-2">
        {DONUT_REGIONS.map((region) => (
          <RegionDonut key={region} region={region} cells={cells} segments={segments} focus={focus} onFocus={onFocus} />
        ))}
      </div>
      {label && (
        <p className="mt-2.5 flex items-center gap-2 text-sm">
          Focused on
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--d-border)] bg-[var(--d-fill)] py-0.5 pr-1 pl-2.5">
            {label}
            <button type="button" aria-label="Clear focus" className="cursor-pointer rounded-full px-1.5"
              onClick={() => onFocus({ region: null, route: "" })}>x</button>
          </span>
        </p>
      )}
    </Card>
  );
}
