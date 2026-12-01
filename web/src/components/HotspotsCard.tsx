import { useLayoutEffect, useRef, useState } from "react";
import { Card } from "@/components/Card";
import { CARD_HEIGHT, type Hotspots } from "@/lib/capacity";
import { heatCell } from "@/lib/heat";
import { NO_REGION } from "@/lib/status";

const HEAD_CELL = "sticky top-0 z-10 bg-white h-10 text-xs font-medium whitespace-nowrap text-[var(--d-muted)]";
const NUMBER_CELL = "pr-3 pl-1 py-2 text-right text-sm tabular-nums";
const FOOT_HEIGHT = "h-10"; // the sticky Total row; opaque and above the body, nothing is padded below it
const FOOT_CELL = `sticky bottom-0 z-10 ${FOOT_HEIGHT} border-t border-line bg-white text-sm font-semibold tabular-nums`;
const MIN_SHADE = 0.12;
// Region columns are equal: a quarter of what the Customer column (26%) and the two number columns leave, but never
// narrower than "East Coast" on one line. The Customer column takes the rest. A <col> width cannot hold a max() or
// calc(), so the table's width is measured and the widths are set in pixels. Total and Share are 72px each; on a
// narrow card (a 1280px screen) they give up 16px each so the Customer column keeps room for a name.
const MIN_REGION_WIDTH = 64;
const WIDE_TABLE = 560;
const numberWidth = (tableWidth: number) => (tableWidth >= WIDE_TABLE ? 72 : 56);
const regionWidth = (tableWidth: number) => Math.max(MIN_REGION_WIDTH, (tableWidth * 0.74 - 2 * numberWidth(tableWidth)) / 4);

// t = 0.12 + 0.88 * sqrt(count / biggest): the square root spreads small counts into visibly different steps.
const shade = (count: number, biggest: number) => MIN_SHADE + (1 - MIN_SHADE) * Math.sqrt(count / biggest);

// Heat ramp endpoints and ink come from CSS variables defined on the .dash wrapper, so read them from an
// element inside it, not from <html>.
function readRamp(element: Element) {
  const style = getComputedStyle(element);
  const read = (name: string) => style.getPropertyValue(name).trim();
  return { low: read("--heat-lo"), middle: read("--heat-mid"), high: read("--heat-hi"), ink: read("--heat-ink") };
}

function HotspotTable({ hotspots, focusRegion, customerId, onPick }: {
  hotspots: Hotspots; focusRegion: string | null; customerId: number | null; onPick: (customerId: number) => void;
}) {
  const table = useRef<HTMLTableElement>(null);
  const [ramp, setRamp] = useState<ReturnType<typeof readRamp> | null>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const element = table.current;
    if (!element) {
      return undefined;
    }
    setRamp(readRamp(element));
    setWidth(element.clientWidth);
    const watch = new ResizeObserver(() => setWidth(element.clientWidth));
    watch.observe(element);
    return () => watch.disconnect();
  }, []);
  const biggest = Math.max(0, ...hotspots.rows.flatMap((row) => row.counts));
  const grandTotal = hotspots.totals.total;
  // Region focus only fades the other columns.
  const columnClass = (region: string | null) => (focusRegion == null || focusRegion === region ? "" : "opacity-30");
  return (
    <table ref={table} className="w-full table-fixed border-separate border-spacing-0">
      <colgroup>
        <col />
        {hotspots.regions.map((region) => <col key={region ?? NO_REGION} style={{ width: regionWidth(width) }} />)}
        <col style={{ width: numberWidth(width) }} />
        <col style={{ width: numberWidth(width) }} />
      </colgroup>
      <thead>
        <tr>
          <th scope="col" className={`${HEAD_CELL} px-2 text-left`}>Customer</th>
          {hotspots.regions.map((region) => (
            <th key={region ?? NO_REGION} scope="col" className={`${HEAD_CELL} px-0 text-center ${columnClass(region)}`}>{region ?? NO_REGION}</th>
          ))}
          <th scope="col" className={`${HEAD_CELL} pr-3 pl-1 text-right`}>Total</th>
          <th scope="col" className={`${HEAD_CELL} pr-3 pl-1 text-right`}>Share</th>
        </tr>
      </thead>
      <tbody>
        {hotspots.rows.map((row) => {
          const picked = customerId === row.customer_id;
          return (
            <tr key={row.customer_id} className={customerId != null && !picked ? "opacity-40" : ""}>
              <th scope="row" className="truncate p-0 text-left text-sm" title={row.name}>
                <button type="button" aria-pressed={picked}
                  className={`w-full cursor-pointer truncate px-2 py-2 text-left hover:underline ${picked ? "font-semibold" : "font-medium"}`}
                  onClick={() => onPick(row.customer_id)}>
                  {row.name}
                </button>
              </th>
              {row.counts.map((count, index) => {
                const region = hotspots.regions[index];
                if (count === 0 || !ramp) {
                  return <td key={region ?? NO_REGION} className={`px-0 py-1.5 text-center text-sm text-[var(--d-muted)] ${columnClass(region)}`}>·</td>;
                }
                const cell = heatCell(shade(count, biggest), ramp.low, ramp.middle, ramp.high, ramp.ink);
                return (
                  <td key={region ?? NO_REGION} className={`px-0 py-1.5 ${columnClass(region)}`}>
                    <div data-heat
                      className={`mx-auto flex h-10 w-14 items-center justify-center rounded-md text-sm font-semibold tabular-nums ${picked ? "ring-2 ring-[var(--d-text)]" : ""}`}
                      style={{ backgroundColor: cell.background, color: cell.color }}>
                      {count}
                    </div>
                  </td>
                );
              })}
              <td className={`${NUMBER_CELL} font-semibold`}>{row.total}</td>
              <td className={NUMBER_CELL}>{grandTotal === 0 ? "-" : `${Math.round((row.total / grandTotal) * 100)}%`}</td>
            </tr>
          );
        })}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row" className={`${FOOT_CELL} px-2 text-left`}>Total</th>
          {hotspots.totals.counts.map((count, index) => (
            <td key={hotspots.regions[index] ?? NO_REGION}
              className={`${FOOT_CELL} px-0 text-center ${columnClass(hotspots.regions[index])}`}>
              {count}
            </td>
          ))}
          <td className={`${FOOT_CELL} pr-3 pl-1 text-right`}>{grandTotal}</td>
          <td className={`${FOOT_CELL} pr-3 pl-1`} />
        </tr>
      </tfoot>
    </table>
  );
}

// Cores each customer holds or has requested per region (Requested, Reserved and In service, one per core and
// segment), ascending by total, ties by name. Clicking a customer filters the segment ranking; donuts and KPIs stay as they are.
export function HotspotsCard({ hotspots, failed, focusRegion, customerId, onPick }: {
  hotspots: Hotspots | null; failed: boolean; focusRegion: string | null; customerId: number | null; onPick: (customerId: number) => void;
}) {
  let body: React.ReactNode;
  if (failed) {
    body = <p className="empty">Customer hotspots could not be loaded.</p>;
  } else if (!hotspots) {
    body = <p className="empty">Loading customer hotspots...</p>;
  } else if (hotspots.rows.length === 0) {
    body = <p className="empty">No customer holds cores.</p>;
  } else {
    body = <HotspotTable hotspots={hotspots} focusRegion={focusRegion} customerId={customerId} onPick={onPick} />;
  }
  return (
    <Card id="hotspots" title="Customer hotspots" className={`col-span-5 ${CARD_HEIGHT}`}>
      <div className="min-h-0 flex-1 overflow-auto">{body}</div>
    </Card>
  );
}
