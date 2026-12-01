# 06 Map elements in Edit segment and site, Clusters screen

Type: task
Status: resolved
Blocked by: 03, 04

Edit segment and site edit box: "Map elements" list with Hide/Show, colour mode, move, "Add from KMZ" (upload flow
with target fixed). Clusters screen: cluster tree with sites, add/remove site, rename, hide areas.

## Answer

Done 24 Nov 2026, dev 9b77984 (plus fix ebb2b93: the ticket 03 write routes never committed), synced to main
f2dd037, both pushed. Map elements in both edit boxes (Hide/Show, colour mode, Move to segment/site/cluster, Add
from KMZ with fixed target, no route lines in that mode). Clusters tab in Upload: rename, add/remove site, hide
areas. e2e web/e2e/kmz-edit.spec.ts. Limits: no remarks on these instant actions; Move lists only sites with a map
point; each e2e run leaves one hidden folder and one cluster in DEV.
