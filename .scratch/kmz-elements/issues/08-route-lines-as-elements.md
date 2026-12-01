# 08 Route lines as KMZ elements, stored as drawn

Type: task
Status: done (backend, additive; see Answer)
Blocked by: 03

Backend, per spec "Decisions (24 Nov 2026)".
- A kept line can be a route line of a segment (kmz_elements on a kmz_group targeting the segment, marked as route,
  e.g. a `route` boolean on kmz_groups or kmz_elements; pick one in a migration). Several per segment.
- Preview: every element listed with its own key so single elements can be ticked; each line gets a suggested
  segment from its title (`AAAA-BBBB`), flagged suggested, never applied without the admin's tick.
- POST suggest-by-location for an upload: for lines on "-", the segment whose two sites are both near the line's
  two ends (distance threshold a constant, start 200 m); returns suggestions only, saves nothing.
- Apply saves ticked elements with their target as drawn. No join, no cut, no km.
- Map: segment lines come from the segment's route elements (all drawn), chip on the longest; none: straight line
  between the sites. `routes.geom` is no longer read for the map. Routing unchanged.
- Segment export KMZ: the stored elements as they are; 404 when none.
- Remove the title join / cut code paths that only served the old flow (keep load_kmz CLI working or retire it).
Done when: tests for several lines on one segment, suggestion by title and by location, export as stored, map
falls back to straight lines.

## Answer (24 Nov 2026)

Built additive, per owner "as long as it does not interfere": `routes.geom` is still read and the old title join
still runs when apply gets no `route_lines`. Stored route lines win on the map and in export once a segment has
one. Left for 09: map must skip the chip on features with `extra_line: true`; stop reading `routes.geom` and
retire the title join once the assign screen ships.
