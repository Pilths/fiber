# Reservation upload: structure as built

Diagnosis only, from the code at commit `ed66088` plus the uncommitted working tree. "not found" = the code does not show it.

## 1. Path end to end

| Step | Where |
|---|---|
| Blank template | `python -m app.load_data --reservation-template data/reservations.xlsx` (`api/app/load_data.py` `RESERVATIONS`). No download button in the UI (`Upload.tsx` `Actions` returns null on the Reservations tab). No sample file committed (`api/data/` holds only `fiber-data.xlsx`, git-ignored) |
| Frontend | Admin Upload tab "Reservations": `web/src/components/ReservationUpload.tsx`, hook `web/src/lib/useReservationUpload.ts` |
| API | `api/app/ingest/reservation_upload_router.py` (admin only, prefix `/api/admin`) |
| Parser | `api/app/ingest/excel.py` `parse_reservation_workbook` + `api/app/ingest/checks.py` |
| Staging | `api/app/ingest/reservation_upload.py` `stage` -> tables `uploads` (kind `excel`) and `upload_rows` |
| Approval | none separate: admin presses Confirm (`reservation_upload.confirm`) |
| Final insert | `api/app/ingest/reservation_import.py` `place_reservation` |
| CLI twin | `app.load_data ADMIN file.xlsx` runs the same parse, stage, confirm |

Endpoints: `POST /uploads` (stage), `GET /uploads/{id}` (summary), `GET /uploads/{id}/rows?group=` (paged), `POST /uploads/{id}/confirm`, `GET /reservation-import`, `POST /reservation-import/close`. File must end `.xlsx`, max 20 MB (`upload_file.py`).

## 2. Expected Excel layout

- Sheet: one named `Reservation` (case/space-insensitive), else the first sheet that has a `Nodes` header. Other sheets are left out and listed in an `ignored_sheet` warning. None found = 422 "no Reservation sheet found, and no sheet has a Nodes column".
- Header row: the first row, top to bottom, with a cell equal to `Nodes`. Rows above it are dropped. If none, row 1 is used.
- Header match: whitespace collapsed, case-folded, zero-width chars removed. Merged cells are filled from their top-left cell. Unknown columns are kept in raw only.
- Blank rows are skipped. A row with exactly one filled text cell and no Nodes is a group label for the rows below it (`group_label`).

| # | Header (template) | Required | Example | Notes |
|---|---|---|---|---|
| 1 | `Region` | no | `Central` | Template and parser. Blank is fine |
| 2 | `Nodes` | **yes** | `AABB-BBCC` or `AABB-BBCC (additional core)` | Anchor header |
| 3 | `No of core requested` | **yes** | `2` | Whole number 1 or more |
| 4 | `Fiber core requestor` | **yes** | `Acme` | Blank = Rejected |
| 5 | `Fiber core request date` | no | `2025-10-10` | Excel date or `yyyy-mm-dd` |
| 6 | `Expected CV Ready` | no | `2025-12-01` | Same |
| 7 | `Contractor` | no | `Vendor` | |
| 8 | `Remark` | no | `note` | |
| 9 | `SRF` | no | `SRF-123` | Parser accepts `SRF`, `SRF ID`, `SRF No`, `SRF Number`, `SRF Ref` |
| 10 | `Port Info` | no | `raw text` | Kept raw only |
| 11 | `Fiber monitored Y/N/WIP` | no | `Y` | Parser also accepts the misspelling `montiored` |

Columns the parser reads that the template does **not** have: `Distance(KM)`, `Core Secured`, `Fiber core monitoring`, `Opportunity ID` (also `Opportunity`, `Opportunity No`, `Opp ID`), `Loss (dB)`, `Tested on`. Columns in the test workbook that are never parsed: `Aging(days)`, `Core assignment`, `Core balnce`, `Core status`.

## 3. Column to field to database

| Excel header | Parsed field | Written to |
|---|---|---|
| Region | `region` | `segments.region` (only when the segment is new or changed) |
| Nodes | `site_a`, `site_b`, `additional` | segment matched by site pair; `reservations.additional` |
| (label row above) | `group_label` | `reservations.group_label` |
| No of core requested | `unassigned_cores` | `reservations.unassigned_cores`; `reservations.unassigned_segment_id` = the segment |
| Fiber core requestor | `customer` | `customers.name` (match `lower(name)`, else insert); `reservations.customer_id` |
| Fiber core request date | `planned_date` | `reservations.planned_date` |
| Expected CV Ready | `cv_ready_date` | `reservations.cv_ready_date` |
| Contractor | `contractor` | `reservations.contractor` |
| Remark | `remark` | `reservations.remark` |
| SRF (and variants) | `srf_id` | `reservations.srf_id` |
| Opportunity ID (and variants) | `opportunity_id` | `reservations.opportunity_id` |
| Port Info | `port_info_raw` | `reservations.port_info_raw` (text only, no `ports` rows) |
| Fiber core monitoring | `monitoring_code` | `reservations.monitoring_code` |
| Fiber monitored Y/N/WIP | `fiber_monitored` | `reservations.fiber_monitored` (upper-cased; DB check Y, N, WIP) |
| Distance(KM) | `distance_km` | `segments.distance_km` (new or changed segment) |
| Core Secured | `survey_cores` (`int()` of the float) | `segments.survey_cores` plus `cores` rows 1..N |
| Loss (dB), Tested on | `loss_db`, `tested_on` | `measurements` (segment, loss_db, tested_on, upload_id). No core, test type or team |
| every cell | `raw` | `upload_rows.raw` (keyed by header text) |

Fixed on insert: `reservations.imported = true`, `planner_id` = uploading admin, events `requested` and `approved` both by that admin. Nothing is written to `ports`, `core_holds`, `reservation_cores` or `cores.port_*`.

## 4. Parsing rules

| Topic | What the code does |
|---|---|
| Core details free text (sites, core numbers, ports, customer, circuit ID) | **Not found.** No parser splits free text. `Core assignment` is never read (raw only). `Port Info` goes whole to `port_info_raw`. Customer comes only from `Fiber core requestor`. No circuit ID anywhere |
| Nodes | `checks.split_nodes`: remove `(additional core)` (case-insensitive), split on `-`, need exactly 2 non-empty, different parts. Otherwise reason "Nodes is not in the form AABB-BBCC". Site names are exact-match against `sites.name` at evaluate time, not at parse |
| Count | One column only. Each row becomes a count-only reservation |
| Remark column | Goes to `reservations.remark` as typed. Nothing else is merged into it |
| Region | `checks.REGIONS` map (North, Central, South, East Coast and typos). Unknown text = Needs review. Blank = fine |
| Dates | datetime, Excel serial or ISO text. Other text = Needs review "cannot read ..." |
| Numbers | `_float` on distance, Core Secured, Loss. Bad text = Needs review |
| Parser crash on a row | Row becomes Needs review "could not parse row: ..." with `parsed = {}`; import continues |

### What sets a status at parse

| Status | Triggers |
|---|---|
| Rejected | blank `Fiber core requestor` |
| Needs review | Nodes malformed; count blank / below 1 / not whole; unknown region; unreadable date or number; fiber monitored not Y, N or WIP; parser exception |
| Ready | none of the above |

Reasons from several checks join with "; ". Row status is never guessed to pass.

## 5. Staging flow

`stage` runs `evaluate` against the live database, writes one `uploads` row (`kind=excel`, `status=staged`, summary JSON with counts and warnings) and `upload_rows` of three entities: `reservation`/`row` (one per sheet row, with `raw`), `segment` (one per site pair in the file) and `segment` "missing" (database segments not in the file).

| Evaluate group | Meaning | Imported on confirm |
|---|---|---|
| `reservations` | passes all checks | yes |
| `already_imported` | same segment, count, customer, date, label, additional as an existing reservation | no |
| `ignored` | reservation import switch is closed | no |
| `needs_review` | parse problem, no verified core count on the segment, identical row earlier in the file, or more cores asked than free | no |
| `rejected` | blank customer, or a site name not in `sites` ("unknown site X") | no |
| `conflicts` | declared, never assigned (dead code) | no |
| `new` / `changed` / `unchanged` / `missing` | segment items, not rows | segments `new` and `changed` are written |

- Who approves: the admin who presses **Confirm import** (router has `require_admin`; planners get 403). No second approver. Imported reservations get `requested` and `approved` events at once, same user.
- Approve (confirm): lock the upload (`status` must be `staged`, else 409), re-evaluate twice against current data (second time after `lock_segments`), then in one savepoint: create new segments and cores, apply changed fields, insert measurements, insert reservations (each in its own nested savepoint; `Skip` or `IntegrityError` lands in `skipped`), mark upload `confirmed`. Any other error rolls everything back.
- Reject: **not found.** No reject endpoint. "Discard preview" in the UI only clears browser state (`useReservationUpload.discard`); the `uploads` row stays `staged`. `discarded` exists in the DB check but nothing sets it for this kind.
- Protected fields: a `region`, `distance_km` or `survey_cores` edited in the dashboard is kept unless the admin ticks "Use Excel value" (`excel_wins`). `survey_cores` cannot drop below existing core rows (blocked).
- Switch: `Close reservation import` writes a `data_edits` row (entity `system`, field `reservation_import`, new value `closed`). Re-checked at confirm.

## 6. Row matches an existing reservation

| Case | Code behavior |
|---|---|
| Existing segment, and a reservation with `unassigned_cores` = row count, same `unassigned_segment_id`, same customer (case-insensitive), `planned_date`, `group_label`, `additional` | `already_imported`, skipped, `matched_reservation_id` kept |
| Same but any one of those differs (other count, date, customer) | Treated as a new reservation, subject to the free-core check. **No "changed" or "clash" label and no update path** (code comment: not built) |
| Same file, same identity twice | second row Needs review "identical to row N in this file" |
| Same file, same segment, two rows without `(additional core)` | warning `duplicate_cable`, rows still import |
| Match ignores | `SRF`, `Opportunity ID`, contractor, remark, status of the reservation (released ones count too) |
| Dashboard-made reservations | never match: they have `unassigned_cores = 0` |
| After an admin assigns cores | The `unassigned_cores` column is not changed (remaining is derived from events), so the match still works |

Reservations are never updated or deleted by an upload.

## 7. First tracker vs second tracker

**Not found.** No file, test, doc or code path uses "tracker", versions the layout or switches on template. One parser handles one layout. Evidence of header drift it tolerates: `montiored`/`monitored`, `SRF` variants, `Distance(KM)` with or without spaces, `Loss (dB)` with or without a space. A second layout would only work if its headers match these names.

## 8. Gaps and mismatches

| # | Finding | Evidence |
|---|---|---|
| 1 | UI preview "Ports" column always shows "—": frontend type has `ports`, backend payload never sends it | `ReservationUpload.tsx` `Shown.ports`; `reservation_upload.py` `_row_payload` |
| 2 | Result note says "N ports added"; count is always 0 | `ResultNote`; `COUNT_KEYS` `ports`, nothing increments it on this path |
| 3 | `conflicts` group, chip, skip logic and `core_held` warning can never fire | `_set(...,"conflicts")` has no caller |
| 4 | Template has 11 columns; parser also takes Distance, Core Secured, Opportunity ID, Core monitoring, Loss, Tested on. A user using the template cannot give a new segment its verified cores, so the row goes Needs review ("no verified core count") | `RESERVATIONS` vs `_reservation` |
| 5 | Template and `load_data` docstring say "load sites and segments first", but a row on an unknown site pair still creates a new segment (group `new`, `ensure_segment`) | `_segment_items`, `confirm` |
| 6 | When the switch is closed, reservation rows are "ignored" but their segment values (region, distance, Core Secured), new segments and Loss rows still apply | `evaluate` builds segment items before `_reservation_row` sets `ignored`; `test_switch_closed` asserts segments are created |
| 7 | A segment change from a row that later becomes `already_imported`, `ignored` or Needs review (no room) is still applied | same reason as 6 |
| 8 | Opportunity ID is optional in the file though required for dashboard reservations (matches CLAUDE.md "may leave them blank"); not in template | `_reservation`, CLAUDE.md |
| 9 | "Discard preview" leaves a `staged` upload row in the database | `useReservationUpload.discard`, no API call |
| 10 | `Core Secured` 1.5 becomes 1 silently (`int()` on float) | `excel.py` line after `_read_columns` |
| 11 | CLAUDE.md says Excel region is optional; unknown text blocks the row, blank passes | `map_region` |
| 12 | Customer name is a free match on `lower(name)`; a typo makes a new customer (`counts.customers`) with no review step | `place_reservation` |
| 13 | `Loss (dB)` rows create a segment-level `measurements` row with no test type or team, while CLAUDE.md says loss belongs to a core | `INSERT_MEASUREMENT` |
| 14 | `_reservation_row` takes `sites` and `claims` arguments it never uses | `reservation_upload.py` |
| 15 | Router `rows` endpoint filters on `payload->>'group'`, not on the `row_group` column (which holds a coarser value, e.g. `new` for reservations) | `reservation_upload_router.rows` |
