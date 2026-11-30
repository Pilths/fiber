import { Card } from "@/components/Card";
import { CARD_HEIGHT, type Hotspots } from "@/lib/capacity";
import { NO_REGION } from "@/lib/status";

const MIN_SHADE_PERCENT = 12;
const MAX_SHADE_PERCENT = 34;

// Bigger counts get a darker cell; the number is always printed, so shade is only a bonus.
function shade(count: number, biggest: number): React.CSSProperties | undefined {
  if (count === 0 || biggest === 0) {
    return undefined;
  }
  const percent = MIN_SHADE_PERCENT + Math.round((count / biggest) * (MAX_SHADE_PERCENT - MIN_SHADE_PERCENT));
  return { backgroundColor: `rgb(var(--s-hot) / ${percent}%)` };
}

const HEAD_CELL = "sticky top-0 z-10 bg-white px-2 py-2 text-sm font-semibold";
const TOTAL_TIP_ID = "hotspot-total-tip";

// "Total" with a tooltip on hover and on keyboard focus (Esc closes it); screen readers read it as the description.
function TotalHeading() {
  return (
    <span tabIndex={0} aria-describedby={TOTAL_TIP_ID} className="group relative cursor-help rounded-sm"
      onKeyDown={(event) => event.key === "Escape" && event.currentTarget.blur()}>
      Total
      <span id={TOTAL_TIP_ID} role="tooltip"
        className="pointer-events-none absolute top-full right-0 z-20 mt-1 hidden rounded-sm border border-line bg-white px-2 py-1 text-xs font-normal whitespace-nowrap group-hover:block group-focus:block">
        Cores counted per segment
      </span>
    </span>
  );
}

const NUMBER_CELL = "px-2 py-2 text-right text-sm tabular-nums";

function HotspotTable({ hotspots }: { hotspots: Hotspots }) {
  const biggest = Math.max(0, ...hotspots.rows.flatMap((row) => row.counts));
  return (
    <table className="w-full border-collapse">
      <thead>
        <tr>
          <th scope="col" className={`${HEAD_CELL} text-left`}>Customer</th>
          {hotspots.regions.map((region) => (
            <th key={region ?? NO_REGION} scope="col" className={`${HEAD_CELL} text-right`}>{region ?? NO_REGION}</th>
          ))}
          <th scope="col" className={`${HEAD_CELL} text-right`}><TotalHeading /></th>
        </tr>
      </thead>
      <tbody className="divide-y divide-rule">
        {hotspots.rows.map((row) => (
          <tr key={row.customer_id}>
            <th scope="row" className="max-w-[9rem] truncate px-2 py-2 text-left text-sm font-semibold" title={row.name}>
              {row.name}
            </th>
            {row.counts.map((count, index) => (
              <td key={hotspots.regions[index] ?? NO_REGION} className={NUMBER_CELL} style={shade(count, biggest)}>
                {count === 0 ? "" : count}
              </td>
            ))}
            <td className={`${NUMBER_CELL} font-semibold`}>{row.total}</td>
          </tr>
        ))}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row" className="sticky bottom-0 border-t border-line bg-white px-2 py-2 text-left text-sm font-semibold">
            Total
          </th>
          {hotspots.totals.counts.map((count, index) => (
            <td key={hotspots.regions[index] ?? NO_REGION}
              className={`${NUMBER_CELL} sticky bottom-0 border-t border-line bg-white font-semibold`}>
              {count}
            </td>
          ))}
          <td className={`${NUMBER_CELL} sticky bottom-0 border-t border-line bg-white font-semibold`}>
            {hotspots.totals.total}
          </td>
        </tr>
      </tfoot>
    </table>
  );
}

// Cores each customer holds or has requested per region (Requested, Reserved and In service, one per core and
// segment), biggest customer first. The table scrolls inside the card, its header and totals row stay in view.
export function HotspotsCard({ hotspots, failed }: { hotspots: Hotspots | null; failed: boolean }) {
  let body: React.ReactNode;
  if (failed) {
    return <Card id="hotspots" title="Customer hotspots" className={`col-span-5 ${CARD_HEIGHT}`}>
      <p className="empty">Customer hotspots could not be loaded.</p>
    </Card>;
  }
  if (!hotspots) {
    body = <p className="empty">Loading customer hotspots...</p>;
  } else if (hotspots.rows.length === 0) {
    body = <p className="empty">No customer holds cores.</p>;
  } else {
    body = <HotspotTable hotspots={hotspots} />;
  }
  return (
    <Card id="hotspots" title="Customer hotspots" className={`col-span-5 ${CARD_HEIGHT}`}>
      <div className="min-h-0 flex-1 overflow-auto">{body}</div>
    </Card>
  );
}
