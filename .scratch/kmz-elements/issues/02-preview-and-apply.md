# 02 Preview and apply with folder targets

Type: task
Status: resolved
Blocked by: 01

Preview returns one row per selected folder with element counts, default target (spec.md "Upload flow"), status
Ready or Needs review, and for new clusters the sites inside the areas. Apply takes the admin's choices per row
(target, target id or new cluster name, colour mode, cluster members) and saves in one transaction. Route lines path
unchanged. Every write in data_edits with upload_id.

Done when: tests for each default, apply per target, new cluster with members, Skip rows not saved.

## Answer

Done 23 Nov 2026, not committed. Migration 0009, `api/app/ingest/kmz_groups.py`, preview `groups`, apply body
`KmzApplyIn`. Groups only when the upload uses `folder_ids`. Cluster names unique ignoring case (index on lower(name)).
`KmzFolder` does not expose `areas`/`points` yet: ticket 04 adds them. A replaced route line is logged in data_edits
(entity 'segment', field 'route_line'); a first line is not. 332 tests pass, ruff clean.
