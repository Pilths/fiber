# 05 Map layer for KMZ elements

Type: task
Status: resolved
Blocked by: 03

"KMZ elements" in Layers, on by default, under segment lines. Theme style from tokens per kind, KMZ style when the
group says so. Hover shows element and group name. Cluster name label on cluster areas.

## Answer

Done 23 Nov 2026, not committed. GET /api/map/kmz-elements, web/src/lib/kmzLayers.ts, "KMZ elements" tick in Layers. Not drawn on the fallback map; no separate Clusters toggle; cluster labels can hide under site labels.
