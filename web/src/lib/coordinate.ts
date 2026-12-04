// Latitude/longitude text to a decimal number. Accepts 3.1425, -3.14, 3.1425 N, 3°8'30.5"N, 3 8 30 S, 3d8m30s.
// Returns null for blank text and NaN for text that is not a coordinate or is out of range.
export function parseCoordinate(text: string, kind: "lat" | "lon"): number | null {
  const clean = text.trim().toUpperCase();
  if (clean === "") {
    return null;
  }
  const hemisphere = clean.match(/[NSEW]/g) ?? [];
  const allowed = kind === "lat" ? "NS" : "EW";
  if (hemisphere.length > 1 || (hemisphere.length === 1 && !allowed.includes(hemisphere[0]))) {
    return NaN;
  }
  const numbers = clean.replace(/[NSEW]/g, " ").match(/-?\d+(?:\.\d+)?/g);
  const leftover = clean.replace(/[NSEW]|-?\d+(?:\.\d+)?|[°º'’′"”″DMS\s,]/g, "");
  if (!numbers || numbers.length > 3 || leftover !== "") {
    return NaN;
  }
  const [degrees, minutes = "0", seconds = "0"] = numbers;
  if (Number(minutes) >= 60 || Number(seconds) >= 60 || minutes.startsWith("-") || seconds.startsWith("-")) {
    return NaN;
  }
  const magnitude = Math.abs(Number(degrees)) + Number(minutes) / 60 + Number(seconds) / 3600;
  const negative = degrees.startsWith("-") || hemisphere[0] === "S" || hemisphere[0] === "W";
  const value = negative ? -magnitude : magnitude;
  const limit = kind === "lat" ? 90 : 180;
  return Math.abs(value) <= limit ? Math.round(value * 1e7) / 1e7 : NaN;
}

// First problem in a lat/long pair, or null when both are fine (blank is fine).
export function coordinateError(lat: string, lon: string): string | null {
  if (Number.isNaN(parseCoordinate(lat, "lat"))) {
    return "Latitude is not valid. Use 3.1425 or 3°8'30\"N.";
  }
  if (Number.isNaN(parseCoordinate(lon, "lon"))) {
    return "Longitude is not valid. Use 101.6869 or 101°41'12\"E.";
  }
  return null;
}
