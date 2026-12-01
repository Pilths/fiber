# 03 Group edit API, clusters API, map GeoJSON

Type: task
Status: resolved
Blocked by: 01

- PATCH group: hidden, colour_mode, target (segment/site/cluster), name. Each change a data_edits row. Admin only.
- GET groups of a segment / site. Clusters: list as tree with sites, add/remove site, rename. Admin only for writes.
- Map: GeoJSON of visible elements with kind, group name, colour_mode and kmz_style, for every logged-in user.

Done when: tests for hide/show history, retarget, cluster members, map output excludes hidden.

## Answer

Done 24 Nov 2026, dev 27abc81, synced to main 3faec73, both pushed. Admin-only, all under /api/admin/kmz:
- PATCH /groups/{id}: name, hidden, colour_mode, target {kind, id}, remarks. One data_edits row per changed field
  (entity 'kmz_group', no upload_id). GET /groups?segment_id= | site_id= | cluster_id= (hidden included, flagged).
- GET /clusters now carries sites. POST /clusters/{id}/sites, DELETE /clusters/{id}/sites/{site_id} (204),
  PATCH /clusters/{id} (rename, 409 on case-insensitive duplicate). Entity 'cluster', fields site_added,
  site_removed, name.
- "Nothing is deleted": removal sets cluster_sites.removed_at/removed_by (migration 0010); re-adding, by hand or
  by upload, clears them. GET /history accepts kmz_group and cluster.
- Tests: api/tests/test_kmz_edit.py.
