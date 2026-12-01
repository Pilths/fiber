# 01 Schema and KMZ parser for all elements

Type: task
Status: resolved
Blocked by: none

Migration 0009: `clusters`, `cluster_sites`, `kmz_groups`, `kmz_elements` as in spec.md "Model". Add 'kmz_group' and
'cluster' as data_edits entities if entity is constrained.

Parser (`api/app/ingest/kmz.py`): read every Placemark in a folder with its geometry (Point, LineString, Polygon with
holes, MultiGeometry) and resolved style (Style, styleUrl, StyleMap normal; KML colours are aabbggrr). Folder tree
counts lines, areas and points. Today's route-line path keeps working; its tests stay green.

Done when: pytest green, new tests for polygon + MultiGeometry + styleUrl parsing, folder counts.
