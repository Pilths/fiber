# KMZ elements: pick what to keep, attach it, change it later

Status: decided 23 Nov 2026. Tickets in issues/. Nothing implemented.

Origin: owner request 23 Nov 2026. Goal: move away from Excel and rely on the dashboard. KMZ comes first,
because the admin needs room to choose what a KMZ brings in.

## Problem

Today a KMZ upload reads only the lines of one or more KML folders. It matches each line to a segment by its title
`AAAA-BBBB`, and it ignores everything else.

Real files are richer. A cluster KMZ from 23 Nov 2026 holds the route line plus several other elements, for example
Point of Entrance markers, building blocks and the cluster area. One area is drawn as many pieces (several polygons
and lines), not as one shape.

## What the owner wants

1. When uploading a KMZ, the admin sees each element, or each folder of elements, and ticks which to include.
2. The admin attaches the included elements to a segment (and, from the earlier answer, to a site or a cluster).
3. Later, the admin changes what a segment carries from that segment's screen: hide an element, add elements from a
   new KMZ, or replace the route line.
4. A cluster exists only when a KMZ brings its area. No KMZ, no clusters. A cluster has many sites; the admin manages
   them in a tree (cluster as parent, sites as children).

## Decisions (owner, 23 Nov 2026)

- One KML folder is the unit the admin keeps or drops. An area drawn in many pieces stays together.
- No element type is special. POE, blocks, cluster areas and anything else are just folders of elements.
- Targets: Route lines (today's behaviour), Segment, Site, Cluster, Skip.
- Colours: the app theme by default. Per folder the admin can switch to "KMZ colours".
- Everyone sees the elements on the map.

## Model

- `kmz_groups`: one row per kept folder. id, upload_id, name (folder name, editable), folder_path
  ("Cluster A / Blocks"), exactly one of segment_id, site_id, cluster_id, colour_mode ('theme' or 'kmz'),
  hidden_at, hidden_by, created_by, created_at.
- `kmz_elements`: id, group_id, name (Placemark title), geom (any geometry, SRID 4326: Point, LineString, Polygon,
  or Multi* from a MultiGeometry), kind ('point', 'line', 'area'), kmz_style (jsonb: line colour, line width, fill
  colour, fill opacity, resolved from Style, styleUrl and StyleMap normal).
- `clusters` (id, name unique, created_by, created_at) and `cluster_sites` (cluster_id, site_id, unique pair).
  A cluster is created only from a KMZ upload. Its area is its kmz_groups.
- Hiding is not deleting: hidden_at and hidden_by are set and a `data_edits` row is written. Every change to a
  group (hide, show, colour mode, target, name) is a `data_edits` row (entity 'kmz_group').
- Route lines stay in `routes.geom` as today, so routing and the segment lines on the map are unchanged.
  A replaced route line is recorded in `data_edits` (old geometry as GeoJSON text in old_value).

## Upload flow

1. Pick file. Folder tree: each folder with counts (lines, areas, points). Folders open and close. Select all or none.
2. Preview: one row per ticked folder (expand to see its elements, read only). Each row: target and picker,
   colour mode (Theme / KMZ colours), a small colour swatch. Defaults:
   - every line titled `AAAA-BBBB` and matching a segment: Route lines (as today);
   - folder name equal to a site name: Site, that site;
   - folder name equal to an existing cluster: Cluster, that cluster;
   - anything else: Skip, status Needs review. Never guess a target.
   Cluster target: pick an existing cluster or type a new name. For a new cluster, the preview ticks the sites whose
   point lies inside its areas as members; the admin can untick.
3. Apply: saves the rows not on Skip, in one transaction. Nothing already saved is removed.

## Changing it later

- Edit segment gets "Map elements": the segment's groups (name, counts, upload file and date) with Hide/Show,
  colour mode, move to another segment, and "Add from KMZ" (same flow, target fixed to this segment).
  The route line row shows the upload it came from; replace it by uploading again with Route lines.
- Sites get the same list in their edit box.
- Clusters screen (admin, Upload tab area): tree of cluster, then its sites. Add or remove a site, rename,
  hide its areas.

## Map

- New layer "KMZ elements" in Layers, on by default, drawn under segment lines and site markers.
- Theme mode: one style per kind from the theme tokens (area: tint fill and outline, line: thin dashed, point: small
  dot). KMZ mode: the element's own colours. Status is never colour alone: element names show on hover.
- Cluster areas also get the cluster name as a label.

## Out of scope here

Replacing the Excel feed for sites, segments, cores and reservations. That is the next step after this one.

## Decisions (owner, 24 Nov 2026): assign, do not calculate

Supersedes "Route lines" in the upload flow above.

- No calculation. A route line is stored exactly as drawn, on the segment the admin assigns. No joining of pieces
  with the same title, no cutting at sites, no km from the line (the segment km stays from the Excel).
- A segment can carry several route lines; the admin ticks which to include. No "Main" line: the map draws every
  route line of the segment in the segment style; the free-core chip sits on the longest one. A segment with no
  route line shows a straight line between its two sites.
- Export KMZ of a segment returns what is stored for it, unchanged. Nothing stored: export is off.
- Ticking: every folder and every element has its own tick (folder box shows all / some / none). Target is set per
  folder for its ticked elements; a line inside a route folder has its own segment dropdown.
- Every target dropdown starts on "-" (not "Skip"). Rows on "-" are not saved.
- Suggestions: the title pre-fill (`AAAA-BBBB` naming a segment) and a "Suggest by location" button (segment whose
  two sites lie near the two ends of the line; fills only rows on "-", never overwrites a pick) both mark the row
  Suggested. Suggested rows look different from picked rows: colour and bold, plus the word "Suggested" (a symbol
  is to be tried in testing). Picking from the dropdown or "Accept suggestions" makes them picked. Apply saves
  suggested rows too; its label counts both ("Apply 1 + 2 suggested").
- Old lines in `routes` are not copied into the new form. The map stops reading them; the owner uploads and assigns
  again on production. `routes` rows stay (nothing is deleted).
- After the KMZ work: a Segments list (search, "No line only" filter, Lines and Other counts, last KMZ, Edit opening
  Edit segment > Map elements). Then the next feature: add and edit sites and segments in the web instead of
  Excel, and export to Excel.
