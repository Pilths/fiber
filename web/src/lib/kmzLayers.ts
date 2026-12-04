import type { FeatureCollection, Geometry } from "geojson";
import type { ExpressionSpecification, GeoJSONSource, Map as MlMap } from "maplibre-gl";

// Saved KMZ elements (GET /api/map/kmz-elements) as MapLibre layers. They sit on the GL map, so the SVG overlay
// (segment lines, chips, site markers) always draws above them and keeps every click. Hover only: a tooltip with
// the element and group name. Only type imports here, so the SVG fallback never loads MapLibre.
// ponytail: GL only; the SVG fallback (no WebGL or no tiles) does not draw KMZ elements.

export type KmzElementProps = {
  element_id: number;
  element_name: string;
  kind: "point" | "line" | "area";
  group_id: number;
  group_name: string;
  target: "segment" | "site";
};
export type KmzElements = FeatureCollection<Geometry, KmzElementProps>;
export type KmzTip = { x: number; y: number; name: string; group: string };

const SOURCE = "kmz";
const HOVER_LAYERS = ["kmz-fill", "kmz-solid", "kmz-dashed", "kmz-points"];
const EMPTY: FeatureCollection = { type: "FeatureCollection", features: [] };

// Theme look: a quiet grey that does not compete with the route-type colours.
const THEME_FILL_OPACITY = 0.08;
const THEME_LINE_OPACITY = 0.9;
const THEME_LINE_WIDTH = 1.5;
const FALLBACK_INK = "#5b6068";

function themeColour(): string {
  const value = getComputedStyle(document.documentElement).getPropertyValue("--muted-ink").trim();
  if (value) {
    return value;
  }
  return FALLBACK_INK;
}

// The look every element is drawn with, as flat properties the layers read with ["get", ...].
function look(theme: string) {
  return {
    fill_colour: theme,
    fill_opacity: THEME_FILL_OPACITY,
    line_colour: theme,
    line_opacity: THEME_LINE_OPACITY,
    line_width: THEME_LINE_WIDTH,
  };
}

function drawnData(elements: KmzElements): FeatureCollection {
  const theme = themeColour();
  const features = elements.features.map((feature) => {
    const properties = { ...feature.properties, ...look(theme) };
    return { ...feature, properties };
  });
  return { type: "FeatureCollection", features };
}

const isKind = (kind: string): ExpressionSpecification => ["==", ["get", "kind"], kind];

// Adds the (empty) source and layers once the style has loaded.
export function addKmzLayers(map: MlMap, onHover: (tip: KmzTip | null) => void) {
  map.addSource(SOURCE, { type: "geojson", data: EMPTY });
  map.addLayer({
    id: "kmz-fill", type: "fill", source: SOURCE, filter: isKind("area"),
    paint: { "fill-color": ["get", "fill_colour"], "fill-opacity": ["get", "fill_opacity"] },
  });
  // Area outlines: solid.
  map.addLayer({
    id: "kmz-solid", type: "line", source: SOURCE,
    filter: isKind("area"),
    paint: {
      "line-color": ["get", "line_colour"],
      "line-opacity": ["get", "line_opacity"],
      "line-width": ["get", "line_width"],
    },
  });
  // Lines: thin dashed, so they never read as a segment.
  map.addLayer({
    id: "kmz-dashed", type: "line", source: SOURCE, filter: isKind("line"),
    paint: {
      "line-color": ["get", "line_colour"],
      "line-opacity": ["get", "line_opacity"],
      "line-width": ["get", "line_width"],
      "line-dasharray": [3, 2],
    },
  });
  map.addLayer({
    id: "kmz-points", type: "circle", source: SOURCE, filter: isKind("point"),
    paint: {
      "circle-radius": 4,
      "circle-color": "#fff",
      "circle-stroke-color": ["get", "line_colour"],
      "circle-stroke-width": 1.5,
    },
  });
  map.on("mousemove", HOVER_LAYERS, (event) => {
    const props = event.features?.[0]?.properties as KmzElementProps | undefined;
    if (!props) {
      return;
    }
    onHover({ x: event.point.x, y: event.point.y, name: props.element_name, group: props.group_name });
  });
  map.on("mouseleave", HOVER_LAYERS, () => onHover(null));
  // the pointer moved onto the overlay (a line, chip or site) or off the map
  map.on("mouseout", () => onHover(null));
}

// Fills the layers added by addKmzLayers and shows or hides them; does nothing before they exist.
export function showKmzElements(map: MlMap, elements: KmzElements | null, on: boolean) {
  const source = map.getSource<GeoJSONSource>(SOURCE);
  if (!source) {
    return;
  }
  const empty: KmzElements = { type: "FeatureCollection", features: [] };
  const shown = elements ?? empty;
  source.setData(drawnData(shown));
  const visibility = on ? "visible" : "none";
  for (const id of HOVER_LAYERS) {
    if (map.getLayer(id)) {
      map.setLayoutProperty(id, "visibility", visibility);
    }
  }
}
