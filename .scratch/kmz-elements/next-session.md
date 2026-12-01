Continue the KMZ elements feature: build ticket 09 (the KMZ import box).

Read first: .scratch/kmz-elements/spec.md (section "Decisions (owner, 24 Nov 2026)"),
.scratch/kmz-elements/issues/08-route-lines-as-elements.md (its Answer) and
.scratch/kmz-elements/issues/09-assign-screen-and-segments-list.md (its "Decisions ... after the mock review").

State on 24 Nov 2026 (update): ticket 08 and a first version of the import box (route lines only) are
committed (dev 81860b5), pushed, and synced to main (b6f032a). Clusters tab removed (owner). The owner is testing
the box; next session starts from their feedback.

Earlier state:
- Ticket 08 (backend) is committed on dev as 7384fec, NOT pushed, NOT synced to main. It adds migration 0011
  (kmz_groups.route), `route_lines` in the upload preview (key, name, folder_path, suggested_segment_id,
  suggested_by), POST /api/admin/kmz/uploads/{id}/suggest-by-location, and `route_lines: [{key, segment_id}]` on
  apply. The map draws stored route lines (extra lines carry `extra_line: true`); otherwise the old routes.geom path.
- Draft mock (not yet approved): branch `pictures`, mockups/kmz-import/ (index.html and shots/select.png, add-from-file.png,
  confirm.png), commit ce2d1c1. Open it with `git -C ../fiber-pictures show ce2d1c1 --stat` or the worktree
  ../fiber-pictures.

FIRST: the owner says the mock still needs fixes. Ask what to change, update the mock on branch `pictures`
(mockups/kmz-import/, Opus subagent), push it, and get approval before building.

Open question for the owner before building points: the mock lets "Add from file" add points (PT 01, PT 02) to a
segment, but the owner also said "only route lines from a KMZ are shown on the map; site pins are never stored".
Ask: are points stored with the segment and drawn, or is the box route lines only? Build the route-line part first
either way.

Build (UI on an Opus subagent per CLAUDE.md, backend changes on Sonnet; review every diff):
1. Box over the Upload tab, opened by "Import KMZ" on the KMZ card: steps Upload, Select, Confirm; no Done step.
2. Select: segments in the file (tri-state ticks, lines with source word title / suggested / added, "N lines",
   "replaces line"), Not matched with reason and assign dropdown starting on "-", "Suggest by location", map preview
   (picked solid, suggested dashed, left out dotted, legend with words).
3. Add from file panel (search, chips All / Not matched / Points, folder tree, "moves from X"), per the mock.
4. Confirm: Segment / Lines / Points / Note table, "Apply N + M suggested"; sends route_lines to apply.
5. Map: no free-core chip on features with `extra_line: true`.
6. Then (ticket 08 Answer): stop reading routes.geom for the map and retire the title join, once the box works.
7. Segments list (rest of ticket 09) after the box.
Rules: CLAUDE.md UI rules (no eyebrow labels, no subtext, status never colour alone, short status words).

Run: docker compose exec -T api pytest -q ; docker compose exec -T api ruff check . ;
docker compose exec -T web npx tsc -b --noEmit ; docker compose exec -T web npm run lint ;
docker compose exec -T web npm run test:e2e
Commit on dev only (working tree holds other sessions' work: commit only your files). Do not push unless asked.
When the owner asks to push: push dev, then sync main from dev by copying runtime code only (see the latest
"main: sync runtime code from dev" commit in ../fiber-main for the method and last synced sha). Production then
needs ./scripts/backup-db.sh, docker compose up -d --build, alembic upgrade head.

Also open: ticket 07 (docs).
