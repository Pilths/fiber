# 04 Upload tab: folder tree and preview rows

Type: task
Status: resolved
Blocked by: 02

Folder tree with lines/areas/points counts, open/close, select all/none. Preview rows: target picker, colour mode,
swatch, status word, expand to elements; new cluster member ticks. Follow docs/DESIGN.md and CLAUDE.md UI rules.

## Answer

Prototype done 23 Nov 2026, not committed. Tab "KMZ", folder tree with counts, preview folder rows, GET
/api/admin/kmz/clusters, e2e kmz-elements.spec.ts. Rough: no colour swatch, sites without a map point cannot be
picked, long names cut in "Attach to", e2e adds one cluster per run to the DEV database.
