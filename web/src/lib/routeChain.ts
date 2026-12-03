// A reservation's segments in path order. The API keeps no path order or direction (cores come back by segment id,
// each segment as stored), so the chain is rebuilt: the two end sites are the ones in exactly one segment; walk
// from one end through the shared sites and read each segment from the site we arrive at. Anything that is not a
// simple chain keeps its stored order and direction.
export type Hop = { from: string; to: string };

export function orderRoute(links: Hop[]): { hops: Hop[]; chain: boolean } {
  if (links.length < 2) {
    return { hops: links, chain: true };
  }
  const degree = new Map<string, number>();
  for (const link of links) {
    degree.set(link.from, (degree.get(link.from) ?? 0) + 1);
    degree.set(link.to, (degree.get(link.to) ?? 0) + 1);
  }
  const ends = [...degree].filter(([, count]) => count === 1).map(([site]) => site);
  const simple = ends.length === 2 && [...degree.values()].every((count) => count <= 2);
  if (!simple) {
    return { hops: links, chain: false };
  }
  // Start at the end that the first stored segment touches, else at the first end.
  const first = links[0];
  let site = ends.find((end) => end === first.from || end === first.to) ?? ends[0];
  const left = [...links];
  const hops: Hop[] = [];
  while (left.length > 0) {
    const index = left.findIndex((link) => link.from === site || link.to === site);
    if (index < 0) {
      return { hops: links, chain: false };
    }
    const [link] = left.splice(index, 1);
    const next = link.from === site ? link.to : link.from;
    hops.push({ from: site, to: next });
    site = next;
  }
  return { hops, chain: true };
}

export const hopText = (hop: Hop) => `${hop.from} → ${hop.to}`;

// "A → C" for a chain; for anything else the first segment.
export function routeEnds(route: { hops: Hop[]; chain: boolean }): string {
  const { hops, chain } = route;
  if (hops.length === 0) {
    return "";
  }
  if (chain) {
    return `${hops[0].from} → ${hops[hops.length - 1].to}`;
  }
  return hopText(hops[0]);
}
