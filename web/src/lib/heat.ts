// Heatmap colours: a sequential ramp lo -> mid -> hi (CSS-var stops). Each cell's text colour is chosen from the
// WCAG contrast against that cell's own background, 4.5:1 minimum; shades where neither white nor ink reach it
// are skipped (the ramp moves to the nearest shade that does).
const MIN_CONTRAST = 4.5;
const STEP = 0.01;
const WHITE = "#ffffff";

type Rgb = [number, number, number];

const parse = (hex: string): Rgb => [1, 3, 5].map((index) => parseInt(hex.slice(index, index + 2), 16)) as Rgb;

function luminance([red, green, blue]: Rgb): number {
  const [r, g, b] = [red, green, blue].map((value) => {
    const unit = value / 255;
    return unit <= 0.03928 ? unit / 12.92 : ((unit + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(first: Rgb, second: Rgb): number {
  const [light, dark] = [luminance(first), luminance(second)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

const mix = (low: Rgb, high: Rgb, at: number): Rgb => low.map((value, index) => Math.round(value + (high[index] - value) * at)) as Rgb;

export type HeatCell = { background: string; color: string; ratio: number };

// `at` is 0 (fewest) to 1 (most); `ink` is the dark text colour as hex.
export function heatCell(at: number, low: string, middle: string, high: string, ink: string): HeatCell {
  const [lowRgb, middleRgb, highRgb, inkRgb, whiteRgb] = [parse(low), parse(middle), parse(high), parse(ink), parse(WHITE)];
  const best = (shade: number) => {
    const clamped = Math.min(Math.max(shade, 0), 1);
    const background = clamped < 0.5 ? mix(lowRgb, middleRgb, clamped * 2) : mix(middleRgb, highRgb, (clamped - 0.5) * 2);
    const [onWhite, onInk] = [contrast(background, whiteRgb), contrast(background, inkRgb)];
    return { background, onWhite, onInk, ratio: Math.max(onWhite, onInk) };
  };
  let found = best(at);
  for (let distance = STEP; found.ratio < MIN_CONTRAST && distance <= 1; distance += STEP) {
    const toward = [best(at + distance), best(at - distance)].find((each) => each.ratio >= MIN_CONTRAST);
    found = toward ?? found;
  }
  return {
    background: `rgb(${found.background.join(",")})`,
    color: found.onWhite >= found.onInk ? WHITE : ink,
    ratio: found.ratio,
  };
}
