import type { ReactNode } from "react";
import { ROUTE_LAYERS, SITE_LAYERS, trunkRoutesOf } from "@/lib/mapLayers";
import type { NetworkMapState } from "@/lib/useNetworkMap";

// The network map's toolbar, and the map filters shown at the foot of the Site A to B panel.

// Compact on purpose: at 1280x720 the route options above still get room for one row.
const FILTERS_CLASS =
  "mt-auto flex flex-none flex-col gap-1.5 border-t border-border pt-2 [&_.lrow]:min-h-5!";

// The set with `name` added, or removed when it was in already.
function toggled(names: Set<string>, name: string): Set<string> {
  const next = new Set(names);
  if (next.has(name)) {
    next.delete(name);
  } else {
    next.add(name);
  }
  return next;
}

// Route types: tick boxes with their line swatch; the Trunk row also has one chip per trunk route.
function RouteLayerRows({ state }: { state: NetworkMapState }) {
  const { routeLayers, trunkOff } = state;
  const trunkRoutes = trunkRoutesOf(state.features);
  const toggleTrunk = (route: string) => {
    state.setTrunkOff(toggled(trunkOff, route));
  };
  return (
    <fieldset>
      <legend className="sr-only">Routes</legend>
      {ROUTE_LAYERS.map(([type, swatch]) => (
        <div key={type} className="flex items-center gap-2">
          <label className="lrow flex-1">
            <input type="checkbox" checked={routeLayers[type]}
              onChange={(event) => {
                state.setRouteLayers({ ...routeLayers, [type]: event.target.checked });
              }} />
            <i className="slot" aria-hidden="true"><i className={swatch} /></i>
            {type}
          </label>
          {type === "Trunk" && trunkRoutes.map((route) => (
            <button key={route} type="button" className="chip h-6! px-2! text-xs"
              aria-pressed={!trunkOff.has(route)} aria-label={`Trunk ${route}`}
              disabled={!routeLayers.Trunk}
              onClick={() => toggleTrunk(route)}>
              {route}
            </button>
          ))}
        </div>
      ))}
    </fieldset>
  );
}

// Saved KMZ elements (areas, lines and points from KMZ uploads), drawn under the segments.
function KmzLayerRow({ state }: { state: NetworkMapState }) {
  return (
    <label className="lrow">
      <input type="checkbox" checked={state.kmzOn} onChange={(event) => state.setKmzOn(event.target.checked)} />
      <i className="slot" aria-hidden="true"><i className="ll k" /></i>
      KMZ drawings
    </label>
  );
}

// Site kinds: tick boxes with their marker shape, then the key's Selected line.
function SiteLayerRows({ state }: { state: NetworkMapState }) {
  const siteLayers = state.siteLayers;
  return (
    <fieldset>
      <legend className="sr-only">Sites</legend>
      {SITE_LAYERS.map(([kind, label, shape]) => (
        <label key={kind} className="lrow">
          <input type="checkbox" checked={siteLayers[kind]}
            onChange={(event) => state.setSiteLayers({ ...siteLayers, [kind]: event.target.checked })} />
          <i className="slot" aria-hidden="true"><i className={shape} /></i>
          {label}
        </label>
      ))}
      {/* indented by a tick box and its gap so the swatch lines up with the rows above */}
      <span className="lrow pl-[22px]">
        <i className="slot" aria-hidden="true"><i className="ll s" /></i>Selected
      </span>
    </fieldset>
  );
}

// The map filters (Region, then the layers, which double as the map key), pinned to the panel's foot.
export function MapFilterPanel({ state, region }: { state: NetworkMapState; region: ReactNode }) {
  return (
    <div role="group" aria-label="Map filters" data-testid="map-filters" className={FILTERS_CLASS}>
      {region}
      <p className="text-xs text-muted-foreground">Number on a line = free cores</p>
      <div className="grid grid-cols-2 gap-x-3">
        <div>
          <RouteLayerRows state={state} />
          <KmzLayerRow state={state} />
        </div>
        <SiteLayerRows state={state} />
      </div>
    </div>
  );
}

export function MapControls({ state, tools }: { state: NetworkMapState; tools?: ReactNode }) {
  // The toolbar spans the map's width so the controls wrap onto a second row instead of running past the right
  // edge; the gaps between them let clicks through to the map.
  return (
    <div className="pointer-events-none absolute top-3 right-3 left-3 z-10 flex flex-wrap items-start gap-2
      *:pointer-events-auto">
      <div className="flex" role="group" aria-label="Zoom">
        <button type="button" className="mbtn w-[34px] justify-center rounded-r-none! px-0! text-base"
          aria-label="Zoom out" onClick={() => state.zoomBy(-1)}>&minus;</button>
        <button type="button" className="mbtn -ml-px w-[34px] justify-center rounded-l-none! px-0! text-base"
          aria-label="Zoom in" onClick={() => state.zoomBy(1)}>+</button>
      </div>
      <button type="button" className="mbtn" onClick={state.fitSelection}>Fit selection</button>
      {tools}
    </div>
  );
}
