# Database schema (as built)

Read from the live dev database `fiber` (PostgreSQL + PostGIS + pg_trgm) on 3 Dec 2026, cross-checked against `api/app/models.py` and the migrations. Updated 4 Dec 2026 for Alembic head `0001`, the single baseline, which now includes (`kind` renamed `type` on three tables, `verified_cores`, `tested_date`, `excel_cells`, `port_info_excel`; `users.display_name`, `measurements.field_team` and `sites.lrd_site_id` dropped; `sites.region` is a real column and `sites.details` is dropped; before that, a schema tidy dropped an unused table and columns, renamed one key and indexed every foreign key; later the same day the `building` site kind and the unused `events_v` view were removed and folded into it).

Facts that shape the ERD:

- 22 application tables (plus the system tables `alembic_version` and PostGIS `spatial_ref_sys`), 4 views, 1 trigger function. Every table has a primary key.
- There is **no** `racks`, `planners` or `roles` table. A planner is a `users` row with `role = 'planner'`; roles are a CHECK (`planner`, `admin`). Racks, frames and trays exist only as text inside `ports.port_id` (for example `FDF1-MOD2-T3-P5`).
- There are **no database enums**. Every controlled set is a CHECK constraint on a `text` column, or is derived in a view.
- All 43 foreign keys are `ON DELETE NO ACTION` and `ON UPDATE NO ACTION`. Nothing is deleted by design.
- Row counts in the dev database drift with the e2e and demo seeds, so they are not recorded here.
- All geometry is SRID 4326.
- **Reservation status and core status are derived in views, not stored.** There is no `status` column on `reservations` or `cores`. `reservation_state_v` computes `pending`, `approved`, `ended`, `rejected`, `withdrawn` from the last event and the hold rows; `core_status_v` computes `Available`, `Requested`, `Reserved`, `In use` from `core_holds`, the holder's last event and `cores.in_use`. Never write a status; add an event.
- `models.py` matches the database (`alembic check` reports no differences) since `KmzGroup` and `KmzElement` were added to it.
- `alembic check` compares tables, columns and indexes only. It does not compare views or triggers, so diff those with `pg_dump --schema-only` when you change one.
- Legend: **IMPORT-ONLY** = only the Excel reservation import fills it. **SEEDED/LEGACY** = value came from seed data or an old path, not from a recorded event.

## 1. ERD

Mermaid has no grouping, so each area is its own diagram. `PK`, `FK`, `UK` are as in the database. "Null" means the column allows NULL.

### 1.1 Network

```mermaid
erDiagram
    sites {
        bigint id PK
        text name UK "not null, no dash"
        text type "not null, CHECK site/data_center/toc"
        geometry_Point geom "null, 4326, GiST"
        text region "null"
        boolean active "not null, default true"
        text state "null"
        text city "null"
        timestamptz created_at "not null"
    }
    segments {
        bigint id PK
        bigint site_a_id FK "not null"
        bigint site_b_id FK "not null"
        text region "null, CHECK North/Central/South/East Coast"
        numeric distance_km "null, CHECK >= 0"
        int verified_cores "null = not verified"
        int cable_size "not null, default 144, CHECK > 0"
        text route "null, label such as R1"
        text section "null, free text"
        boolean fiber_cut "not null, default false"
        timestamptz created_at "not null"
    }
    ports {
        bigint id PK
        bigint site_id FK "not null"
        text port_id "not null, label, UK with site_id"
    }
    cores {
        bigint id PK
        bigint segment_id FK "not null"
        int number "not null, UK with segment_id"
        bigint port_a_id FK "null"
        bigint port_b_id FK "null"
        boolean in_use "not null, default false, SEEDED/LEGACY"
    }
    routes {
        bigint id PK
        bigint site_a_id FK "not null"
        bigint site_b_id FK "not null"
        geometry_LineString geom "null, 4326, no index"
        timestamptz created_at "not null"
    }
    route_segments {
        bigint route_id PK_FK
        bigint segment_id PK_FK
        int position "not null, UK with route_id"
    }
    measurements {
        bigint id PK
        bigint segment_id FK "not null"
        bigint core_id FK "null = core not recorded"
        numeric loss_db "not null"
        date tested_date "null"
        text test_method "null, free text"
        bigint upload_id FK "null"
        bigint created_by FK "null"
        timestamptz created_at "not null"
    }
    sites ||--o{ segments : "site_a_id"
    sites ||--o{ segments : "site_b_id"
    sites ||--o{ ports : "site_id"
    segments ||--o{ cores : "segment_id"
    ports ||--o{ cores : "port_a_id"
    ports ||--o{ cores : "port_b_id"
    sites ||--o{ routes : "site_a_id, site_b_id"
    routes ||--o{ route_segments : "route_id"
    segments ||--o{ route_segments : "segment_id"
    segments ||--o{ measurements : "segment_id"
    cores ||--o{ measurements : "core_id"
```

### 1.2 Planning (reservations)

```mermaid
erDiagram
    users {
        bigint id PK
        text username UK "not null"
        text role "not null, CHECK planner/admin"
        text password_hash "null"
        boolean must_change_password "not null, default true"
        boolean active "not null, default true"
        timestamptz created_at "not null"
    }
    sessions {
        text id PK "SHA-256 of cookie token"
        bigint user_id FK "not null"
        timestamptz created_at "not null"
        timestamptz expires_at "not null"
    }
    customers {
        bigint id PK
        text name "not null, UK on lower(name)"
        bigint created_by FK "null"
        timestamptz created_at "not null"
    }
    reservations {
        bigint id PK
        bigint customer_id FK "not null"
        bigint planner_id FK "not null, a users row"
        date planned_date "null"
        text srf_id "null in DB, API requires it, not unique"
        text opportunity_id "null in DB, API requires it"
        boolean is_new_customer "not null"
        boolean imported "not null"
        int unassigned_cores "not null, CHECK >= 0"
        bigint unassigned_segment_id FK "null, required when unassigned_cores > 0"
        text group_label "null, IMPORT-ONLY"
        boolean additional "null, IMPORT-ONLY"
        text remark "null, IMPORT-ONLY"
        text port_info_excel "null, IMPORT-ONLY"
        timestamptz created_at "not null"
    }
    reservation_events {
        bigint id PK
        bigint reservation_id FK "not null"
        text type "not null, CHECK 12 values"
        bigint user_id FK "not null"
        text remarks "null"
        bigint customer_id FK "null, only on corrected"
        date planned_date "null, only on corrected"
        timestamptz created_at "not null"
    }
    reservation_cores {
        bigint reservation_id PK_FK
        bigint core_id PK_FK
    }
    core_holds {
        bigint core_id PK_FK "one holder per core"
        bigint reservation_id FK "not null"
    }
    release_cores {
        bigint event_id PK_FK
        bigint core_id PK_FK
    }
    assign_cores {
        bigint event_id PK_FK
        bigint core_id PK_FK
    }
    service_cores {
        bigint event_id PK_FK
        bigint core_id PK_FK
    }
    users ||--o{ sessions : "user_id"
    users ||--o{ reservations : "planner_id"
    users ||--o{ reservation_events : "user_id"
    users ||--o{ customers : "created_by"
    customers ||--o{ reservations : "customer_id"
    customers ||--o{ reservation_events : "customer_id (corrected)"
    reservations ||--o{ reservation_events : "reservation_id"
    reservations ||--o{ reservation_cores : "reservation_id"
    reservations ||--o{ core_holds : "reservation_id"
    reservation_events ||--o{ release_cores : "event_id"
    reservation_events ||--o{ assign_cores : "event_id"
    reservation_events ||--o{ service_cores : "event_id"
```

Links to the network area (drawn as a list to keep the diagram readable): `reservation_cores.core_id`, `core_holds.core_id`, `release_cores.core_id`, `assign_cores.core_id`, `service_cores.core_id` each reference `cores.id`; `reservations.unassigned_segment_id` references `segments.id`.

### 1.3 Geo (KMZ and PostGIS) and uploads

```mermaid
erDiagram
    uploads {
        bigint id PK
        bigint user_id FK "not null"
        text filename "not null"
        text type "not null, CHECK excel/kmz/site_master/segment_list/data_file"
        text status "not null, CHECK staged/confirmed/discarded"
        jsonb summary "null"
        timestamptz created_at "not null"
        timestamptz confirmed_at "null"
    }
    upload_rows {
        bigint id PK
        bigint upload_id FK "not null"
        text row_group "not null, CHECK 7 values"
        text entity "not null, free text"
        jsonb payload "not null"
        jsonb excel_cells "null"
        jsonb warnings "null"
        text sheet "null"
        int row_number "null"
        text status "null, CHECK ready/needs_review/rejected"
        text reason "null, why skipped"
    }
    kmz_groups {
        bigint id PK
        bigint upload_id FK "not null"
        text name "not null"
        text folder_path "not null"
        bigint segment_id FK "not null"
        timestamptz hidden_at "null"
        bigint hidden_by FK "null"
        bigint created_by FK "not null"
        timestamptz created_at "not null"
    }
    kmz_elements {
        bigint id PK
        bigint group_id FK "not null"
        text name "not null"
        geometry geom "not null, 4326, GiST"
    }
    users ||--o{ uploads : "user_id"
    uploads ||--o{ upload_rows : "upload_id"
    uploads ||--o{ kmz_groups : "upload_id"
    kmz_groups ||--o{ kmz_elements : "group_id"
    segments ||--o{ kmz_groups : "segment_id"
    users ||--o{ kmz_groups : "created_by, hidden_by"
```


### 1.4 History

```mermaid
erDiagram
    data_edits {
        bigint id PK
        text entity "not null, free text"
        bigint entity_id "not null, no FK (polymorphic)"
        text field "not null, free text"
        text old_value "null"
        text new_value "null"
        text remarks "null"
        bigint user_id FK "not null"
        bigint upload_id FK "null = dashboard edit"
        timestamptz created_at "not null"
    }
    users ||--o{ data_edits : "user_id"
    uploads ||--o{ data_edits : "upload_id"
```

Reservation history is `reservation_events` plus the three core-list tables in 1.2.

### 1.5 Views and trigger

| Name | Kind | What it gives |
|---|---|---|
| `core_status_v` | view | One status word per core: `Available`, `Requested`, `Reserved`, `In use`. Uses `cores.in_use` and the last event of the holding reservation. |
| `reservation_state_v` | view | Per reservation: `status` (`pending`, `approved`, `ended`, `rejected`, `withdrawn`), last event, `stale_since`, `is_stale` (3-month rule, Asia/Kuala_Lumpur). |
| `reservation_unassigned_v` | view | Remaining count-only cores per reservation and segment. |
| `forbid_change()` | trigger function | Raises `<table> is append-only`. Attached as `BEFORE UPDATE OR DELETE` on `reservations`, `reservation_events`, `reservation_cores`, `release_cores`, `assign_cores`, `service_cores`, `measurements` and `data_edits`. |

## 2. What each table is for

| Table | Area | Purpose |
|---|---|---|
| `sites` | network | A place (site, data center or TOC) with a unique name and a map point. |
| `segments` | network | One fiber link between two sites; the unit that is booked and routed. At most one per site pair. |
| `cores` | network | One verified core of a segment, with its two end ports and an in-service flag (`in_use`, **seeded/legacy**: see Known gaps). |
| `ports` | network | A labelled patch port at a site (`FDF1-MOD2-T3-P5` or `ODF1-P5`). Racks and trays live only in this label. |
| `routes` | network | A named end-to-end path between two sites, with an optional map line. |
| `route_segments` | network | The ordered segments that make up a route. |
| `measurements` | network | A field-test (measured) loss reading for a segment, optionally for one core. Append-only. |
| `users` | planning | Accounts. `role` is `planner` or `admin`. Accounts are deactivated, never deleted. |
| `sessions` | planning | Login sessions, keyed by a hash of the cookie token. |
| `customers` | planning | Customer names, unique ignoring case. |
| `reservations` | planning | The request itself: customer, planner, SRF, Opportunity, planned date, count-only quantity. Insert-only. `group_label`, `additional`, `port_info_excel`, `remark` are **import-only** (filled by the Excel path, null on dashboard rows). |
| `reservation_events` | planning | The life of a reservation: requested, approved, released, and so on. Insert-only. |
| `reservation_cores` | planning | The cores a reservation asked for. Insert-only. |
| `core_holds` | planning | The lock: one row per held core, naming the reservation that holds it. The only mutable planning table (a release removes the row). |
| `release_cores` | planning | Which cores a `released` event freed. |
| `assign_cores` | planning | Which cores an `assigned` event added to a count-only reservation. |
| `service_cores` | planning | Which cores an `in_service` / `service_undone` event covered. |
| `uploads` | uploads | One uploaded file with kind, state and summary. |
| `upload_rows` | uploads | Every row of an upload, raw, with status and reason (the staging layer). |
| `kmz_groups` | geo | One KMZ route line drawn on a segment; an earlier line is hidden when a new one replaces it. |
| `kmz_elements` | geo | The line of a KMZ route line, as PostGIS geometry. |
| `data_edits` | history | Field-level change log for sites, segments, cores, users and KMZ groups. Append-only. |
| `alembic_version` | system | Alembic head. |
| `spatial_ref_sys` | system | PostGIS reference table. |

## 3. Status values and where they are stored

| Concept | Values | Stored as | Free text? |
|---|---|---|---|
| Reservation event type | `requested`, `approved`, `rejected`, `withdrawn`, `kept`, `release_requested`, `released`, `release_declined`, `corrected`, `assigned`, `in_service`, `service_undone` | `reservation_events.type`, CHECK `reservation_events_type_ck` | No |
| Reservation status | `pending`, `approved`, `ended`, `rejected`, `withdrawn` | Derived in `reservation_state_v`; not a column. API type `Status` in `reservations/schemas.py` | No |
| Reservation display status (UI words) | Requested, Reserved, In service, Stale, Release requested, Released, Rejected, Withdrawn | Derived in the web app (`reservation.ts`) | No |
| Core status | `Available`, `Requested`, `Reserved`, `In use` (UI: Free, Requested, Reserved, In service) | Derived in `core_status_v`; `cores.in_use` boolean is the only stored part | No |
| User role | `planner`, `admin` | `users.role`, CHECK `users_role_ck` | No |
| Site kind | `site`, `data_center`, `toc` (`building` removed 4 Dec 2026, folded into the baseline) | `sites.type`, CHECK `sites_type_ck` | No |
| Segment region | `North`, `Central`, `South`, `East Coast` | `segments.region`, CHECK `segments_region_ck` (NULL allowed) | No |
| Route type | Trunk, Metro, DC-DC, DC-TOC | Derived from end-site kinds on every read; no column | No |
| Fiber cut | true / false | `segments.fiber_cut` boolean | No |
| Segment section | North to North, North to Central, Central to Central, Central to South, South to South (UI dropdown) | `segments.section`, plain text, **no CHECK** | **Yes** |
| Segment route label | R1 and so on | `segments.route`, plain text | **Yes** (by design) |
| Upload kind | `excel`, `kmz`, `site_master`, `segment_list`, `data_file` | `uploads.type`, CHECK | No |
| Upload state | `staged`, `confirmed`, `discarded` | `uploads.status`, CHECK | No |
| Upload row group | `new`, `changed`, `conflict`, `missing`, `rejected`, `needs_review`, `unchanged` | `upload_rows.row_group`, CHECK | No |
| Upload row status | `ready`, `needs_review`, `rejected` | `upload_rows.status`, CHECK; NULL on `missing` rows (a database row absent from the file, so there is no file row to judge) | No |
| Measurement test type | `OTDR` in data | `measurements.test_method`, plain text | **Yes** |
| Data-edit entity / field | `site`, `segment`, `core`, `user`, `kmz_group`, `cluster` (old) and field names | `data_edits.entity`, `data_edits.field`, plain text | **Yes** |
| Upload row entity | parser entity name | `upload_rows.entity`, plain text | **Yes** |
| Import switch | `closed` | `data_edits` row: entity `system`, entity_id 0, field `reservation_import`, new_value `closed` | Yes (a convention, not a column) |

## 4. Relationships

All foreign keys are `NO ACTION` on delete and update. "1:N" means one parent, many children.

| Parent | Child | Cardinality | FK column | On delete |
|---|---|---|---|---|
| `sites` | `segments` | 1:N (two FKs) | `site_a_id`, `site_b_id` | NO ACTION |
| `sites` | `ports` | 1:N | `ports.site_id` | NO ACTION |
| `sites` | `routes` | 1:N (two FKs) | `site_a_id`, `site_b_id` | NO ACTION |
| `segments` | `cores` | 1:N | `cores.segment_id` | NO ACTION |
| `segments` | `route_segments` | 1:N | `segment_id` | NO ACTION |
| `segments` | `measurements` | 1:N | `segment_id` | NO ACTION |
| `segments` | `reservations` | 1:N, optional | `unassigned_segment_id` | NO ACTION |
| `segments` | `kmz_groups` | 1:N | `segment_id` | NO ACTION |
| `routes` | `route_segments` | 1:N | `route_id` | NO ACTION |
| `ports` | `cores` | 1:N (two FKs, optional) | `port_a_id`, `port_b_id` | NO ACTION |
| `cores` | `measurements` | 1:N, optional | `core_id` | NO ACTION |
| `cores` | `core_holds` | 1:0..1 (PK is `core_id`) | `core_id` | NO ACTION |
| `cores` | `reservation_cores`, `release_cores`, `assign_cores`, `service_cores` | 1:N each | `core_id` | NO ACTION |
| `customers` | `reservations` | 1:N | `customer_id` | NO ACTION |
| `customers` | `reservation_events` | 1:N, optional (corrected only) | `customer_id` | NO ACTION |
| `users` | `reservations` | 1:N | `planner_id` | NO ACTION |
| `users` | `reservation_events`, `data_edits`, `uploads`, `sessions` | 1:N each | `user_id` | NO ACTION |
| `users` | `customers`, `measurements` | 1:N, optional | `created_by` | NO ACTION |
| `users` | `kmz_groups` | 1:N (two FKs) | `created_by`, `hidden_by` | NO ACTION |
| `reservations` | `reservation_events` | 1:N | `reservation_id` | NO ACTION |
| `reservations` | `reservation_cores` | 1:N | `reservation_id` | NO ACTION |
| `reservations` | `core_holds` | 1:N | `reservation_id` | NO ACTION |
| `reservation_events` | `release_cores`, `assign_cores`, `service_cores` | 1:N each | `event_id` | NO ACTION |
| `uploads` | `upload_rows` | 1:N | `upload_id` | NO ACTION |
| `uploads` | `kmz_groups` | 1:N | `upload_id` | NO ACTION |
| `uploads` | `data_edits`, `measurements` | 1:N, optional | `upload_id` | NO ACTION |
| `kmz_groups` | `kmz_elements` | 1:N | `group_id` | NO ACTION |

Not a foreign key: `data_edits.entity_id` points at a row of whichever table `entity` names. `segments.route` (text label) is unrelated to the `routes` table.

## 5. Where rules live

| Rule | Enforced by | File |
|---|---|---|
| Requested cores not above free cores | **Application code.** Segment rows are locked `FOR UPDATE` (ordered by id), then free cores are counted and a 409 is returned if short. No DB constraint, so a direct SQL insert can overbook. | `api/app/reservations/service.py` (`LOCK_SEGMENTS_SQL`, line 120; used at line 300); free count from `api/app/inventory/capacity.py` and `reservation_unassigned_v` |
| SRF ID and Opportunity ID required | **Application code** (API schema, `RequiredText`, dashboard reservations only). Columns are nullable in the DB because Excel imports may leave them blank. Not unique by design. | `api/app/reservations/schemas.py` lines 19-20; columns in `api/app/models.py` (`Reservation`) |
| A core is in at most one active reservation | **DB constraint.** `core_holds` primary key is `core_id`; a second insert fails and the API turns it into 409 naming the cores. | `api/app/models.py` (`CoreHold`), `api/alembic/versions/0001_baseline.py`; 409 handling in `api/app/reservations/service.py` (`except IntegrityError`, ~line 323) |
| A reservation's cores must belong to a bookable segment (verified count set) | **Application code** and `core_status_v`. | `api/app/reservations/service.py`, `api/app/inventory/capacity.py` |
| Port belongs to an end site of the core's segment | **Application code.** No FK or CHECK ties `cores.port_a_id` / `port_b_id` to `segments.site_a_id` / `site_b_id`. Message: "Port X is not at A or B". | `api/app/admin_edits/ports.py` (`_refuse_port_outside_segment`) |
| Port label shape and one label per site | Shape: **application code**. Uniqueness: **DB constraint** `ports_site_port_key`. | `api/app/port_label.py`; `api/alembic/versions/0001_baseline.py` |
| Append-only tables | **DB trigger** `*_append_only` calling `forbid_change()` (`BEFORE UPDATE OR DELETE`, per row) on `reservations`, `reservation_events`, `reservation_cores`, `release_cores`, `assign_cores`, `service_cores`, `measurements`, `data_edits`. **`TRUNCATE` is not blocked** (the triggers are row-level), and a superuser can disable the triggers; the dev demo reset does this on purpose. `core_holds` is deliberately not append-only (a release deletes the row). | `api/alembic/versions/0001_baseline.py`; dev reset in `api/app/seed_dev_demo.py` |
| One segment per site pair, two different sites | **DB constraint**: unique index on `LEAST/GREATEST(site_a_id, site_b_id)`, CHECK `segments_sites_differ_ck`. | `api/app/models.py` (`Segment`) |
| Registered cores not above Total cores | **Application code** (422). | `api/app/admin_edits/segments.py` line 231; `api/app/ingest/segment_list.py` |
| No dash in a site name | **Application code** (uploads and dashboard edits). | `api/app/ingest/checks.py` (`check_site_name`), `api/app/admin_edits/sites.py` |
| Customer name unique, ignoring case | **DB constraint** (unique index on `lower(name)`). | `api/app/models.py` (`Customer`) |
| Allowed actions per user (Keep, Release, Approve) | **Application code**, decided once. | `api/app/reservations/actions.py` (`allowed_actions`) |
| Stale reservation (over 3 months, Keep restarts the clock) | **View** `reservation_state_v` (time zone Asia/Kuala_Lumpur). | `api/alembic/versions/0001_baseline.py` |
| Reservation and core status | **Views**, not columns (see section 1 facts). | `api/alembic/versions/0001_baseline.py` |
| Corrections change only customer and planned date | **DB CHECK** on `reservation_events` (`corrected` needs customer or date; other types must have both NULL). | `reservation_events_corrected_ck`, `reservation_events_correction_ck` |
| Allowed event types, roles, site kinds, regions, upload kinds | **DB CHECK constraints** (no enums). | `api/app/models.py` (`_in(...)` calls) |
| Segment Section is one of four values | **Application/UI only.** No CHECK. | `web` Edit segment dropdown |
| Every write is attributable | `user_id NOT NULL` on `reservation_events`, `data_edits`, `uploads`, `reservations.planner_id`. Nullable on `customers.created_by` and `measurements.created_by` (old rows). | `api/app/models.py` |

## 6. Names across the layers

One concept, the name it has in each layer. Use the UI name in any document for users and the DB name in any document for developers.

| Concept | DB name | Model name (`models.py`) | UI name | API name |
|---|---|---|---|---|
| A fiber link between two sites | table `segments` | `Segment` | Segment (the Site A to B panel) | `segment`, `segment_id` |
| Cores that can be booked | column `segments.verified_cores` | `Segment.verified_cores` | Verified cores (core verification) | `verified_cores`, `not_surveyed` |
| Cores in the cable | column `segments.cable_size` | `Segment.cable_size` | Total cores | `cable_size` |
| A named end-to-end path | table `routes`, `route_segments` | `Route`, `RouteSegment` | Route (search and "Reserve on this route") | `route` |
| Route label such as R1 | column `segments.route` (text, not the `routes` table) | `Segment.route` | Route | `route` |
| Kind of route | none (derived from end-site kinds) | none | Trunk, Metro, DC-DC, DC-TOC | `route_type` |
| A site, building or equipment place | table `sites` | `Site` | Site | `site`, `site_id` |
| Site type | column `sites.type` | `Site.type` | Type | `kind` |
| Patch port label | column `ports.port_id` (a label, not an id) | `Port.port_id` | Port | `port_id` (label) |
| One core of a segment | table `cores` | `Core` | Core | `core`, `core_id` |
| Core status | view `core_status_v`: `Available`, `In use` | none | Free, In service (Requested, Reserved unchanged) | `status` (`CoreStatus`) |
| Reservation status | view `reservation_state_v`: `pending`, `ended` | none | Requested, Released (plus Reserved, In service, Stale, and others) | `status` (`Status`) |
| Free-text note on an edit or event | `remarks` on `reservation_events`, `data_edits` | `remarks` | Remarks | `remarks` |
| Free-text note on a reservation | `reservations.remark` (singular, import-only) | `Reservation.remark` | not shown | not exposed |
| Why an upload row was skipped | `upload_rows.reason` | `UploadRow.reason` | Reason | `reason` |
| Remarks of a rejection in the state view | view column `last_remarks` (internally `last_reason`) | none | Remarks | `last_remarks` |
| Who made a reservation | `reservations.planner_id` (a `users.id`) | `Reservation.planner_id` | Planner | `planner` |
| Measured loss reading | table `measurements`, column `loss_db` | `Measurement` | Measured loss | `measurements`, `loss_db` |
| Calculated loss | none (computed from distance) | none | Calculated loss | `calculated_loss_db` |
| Count-only booking | `reservations.unassigned_cores`, `unassigned_segment_id` | same | cores requested (no ports) | `unassigned_cores` |
| Hidden or deactivated item | `active`, `hidden_at` columns | same | Inactive, Hidden | `active` |

Words that are not used any more: "link" and "span" for a segment (the model `RouteSpan` became `RouteSegment` and the key `route_routes_pkey` became `route_segments_pkey` in the schema tidy before the baseline), "circuit ID" (dropped, migration 0004), "paste ports" (removed from Edit segment on 3 Dec 2026 and its API on 4 Dec 2026), "cluster" (removed, migration 0016; 42 old `data_edits` rows with entity `cluster` remain as history), "faulty" core (a fiber cut is a state of the segment).

## 7. Known gaps (recommendations for the receiving team)

Evidence is from the dev database on 3 Dec 2026; counts will differ in production. Fixed by the schema tidy before the baseline (4 Dec 2026) and removed from this list: unused `job_runs` (F4), unused reservation columns `contractor`, `monitoring_code`, `fiber_monitored` (F5, first half), the seven unindexed foreign keys (F10), the old key name `route_routes_pkey`.

| Ref | Gap | Evidence | Recommendation |
|---|---|---|---|
| F7 | Upload staging grows without limit, and the history keeps rows of removed features. | `upload_rows` holds thousands of `missing` rows. In the dev database on 4 Dec 2026, 298 of 450 staged uploads were more than 7 days old and none was discarded. `upload_rows.row_group` values `changed` and `conflict` are written by the segment list and reservation uploads, so they stay. `data_edits` has 42 rows with entity `cluster`. | Add a scheduled purge (or a "discard stale staged uploads" action) for staged uploads older than a set age; this needs a rule for the append-only `data_edits` link (`data_edits.upload_id`) so only unreferenced uploads are purged. Keep the `cluster` rows as history and say so in the handover. |
| F8 | `upload_rows.status` disagrees with `row_group` on some rows. | 98 rows have `row_group = rejected` and `status = ready`. NULL is meant on `missing` rows (no file row), so the column stays nullable. | Find the writer that sets `ready` on rejected rows, fix it and backfill. |
| F9 | Some controlled-looking fields are plain text. | `segments.section` has no CHECK although the UI offers four values (24 of 24 segments in dev have it NULL, so a CHECK is safe today). `measurements.test_method` (value `OTDR`), `data_edits.entity`, `data_edits.field` and `upload_rows.entity` are also free text. | A CHECK on `segments.section` would make segment list uploads with other text fail at apply: the upload accepts any text (`segments.section` is plain text by design). Add one only together with an upload check that marks other values Needs review. Leave the other four as labels and list their allowed values in the developer guide. |
| F18 | Expired sessions are never purged. | 174 of 193 `sessions` rows in dev were expired on 4 Dec 2026. | Delete expired rows at login or in a daily job (a daily job needs its own run record; `job_runs` was dropped unused before the baseline). |
| F19 | `routes.geom` has no spatial index; `kmz_elements.geom` is generic. | GiST exists on `sites.geom` and `kmz_elements.geom` only. `kmz_elements.geom` holds Point, LineString, Polygon and MultiPolygon (type `geometry(Geometry, 4326)`). All SRIDs are 4326. | Add a GiST index on `routes.geom` if routes grow past a few hundred rows. No change needed for `kmz_elements`. |
| F20 | Nullable columns that are really required. | `segments.region` allows NULL, and the segment list upload and Edit segment insert segments without it; only the Excel reservation import and the DEV seeds set it. `segments.distance_km` has 1 NULL row. `segments.verified_cores` NULL is meant (not verified). | Keep `region` nullable unless the segment list upload and Edit segment get a Region field. Decide whether a segment without a distance is allowed and say so in the guide. |
| F22 | One unique key still has its old name. | `route_segments` unique key `route_routes_route_id_position_key` (migration history renamed only the primary key). `routes` and `route_segments` hold no rows in dev. | Rename it in the next migration, or leave it. No code uses the name. |

### 7.1 Open questions answered (5 Dec 2026)

Evidence is read-only: queries on the dev database `fiber` (Alembic `0001`) and code references on `dev` at `d8719dd`. Counts only, no row values. Q3, Q4, Q6 and Q8 replace the earlier F3 (`cores.in_use`), F5 (import-only columns) and F21 (port-to-segment match).

Severity: **deployment** = could affect a deployment; **code only** = a rule enforced in code only; **cosmetic** = no effect on behaviour.

| Ref | Question | Finding and evidence | Severity | Suggestion |
|---|---|---|---|---|
| Q1 | Migration history | Squashed twice on 4 Dec 2026: `2cc4e23` folded 0001-0017 into a `pg_dump` baseline (revision `0017`, to hand the dev team one clean schema), `68082cc` renumbered it `0001` and removed the `alembic/env.py` bridge from 0016, `9f570ac` folded 0002-0003 in. Then `53e6287` and `537147f` (same day, 23:10 and 23:19; on `main` as `909b695`) edited `0001_baseline.py` in place (column renames, `sites.region`, KMZ group columns). `alembic upgrade head` on a database stamped with a removed revision fails with `Can't locate revision identified by '0017'` (checked offline with `alembic upgrade 0017:head --sql`); on a database stamped `0001` before 23:10 it reports nothing to do and leaves the old schema. | deployment | Back up, then rebuild (new volume, `alembic upgrade head`, reload data). Only `alembic stamp --purge 0001` a database whose `pg_dump --schema-only` matches a fresh build. Never edit `0001` again: new changes go in `0002`. |
| Q2 | `segments.verified_cores` vs core rows | 0 of 24 segments differ (rows with `number <= verified_cores` counted against the value). Value writers: `api/app/admin_edits/segments.py` (`_set_verified_cores`), `api/app/ingest/segment_list.py` (apply, ~line 400 and 410), `api/app/ingest/reservation_upload.py` (~line 636), DEV seeds. Core row writer: `add_cores` in `api/app/ingest/reservation_import.py`, called by all three after each write (plus DEV seeds). Lowering keeps rows above the count on purpose; 8 queries filter `c.number <= verified_cores`. No DB trigger or constraint keeps them in step. | code only | Keep `add_cores` as the one writer; add a test that every `verified_cores` writer calls it, or a deferred CHECK trigger if direct SQL edits are expected. |
| Q3 | Regions | 24 of 24 segments differ from both end sites, because `sites.region` is NULL on all 17 sites (`segments.region` is set on all 24). `sites.region` is written only by Edit site (`_edit_region` in `api/app/admin_edits/sites.py`) and read only by that dialog (`SITE_SQL`, `web/src/lib/useAdminEdit.ts`) and the map site features (`api/app/map/service.py` `SITE_SQL`, unused in `web/src/lib/mapLayers.ts`). The site master upload ignores a `region` column (`api/app/ingest/export_xlsx.py`). `sites.state`/`city`: written by the site master upload (`api/app/ingest/site_master/apply.py`), Edit site (`_edit_text`) and DEV seeds; read by the Sites list (`SITE_LIST_SQL`, `web/src/components/SitesTab.tsx`), Edit site and the Download workbook (`export_xlsx.py`). | cosmetic | Decide one meaning: drop `sites.region` and the Region field of Edit site, or fill it and say it never feeds `segments.region`. |
| Q4 | `cores.in_use` | Writer: `_set_service` in `api/app/reservations/service.py` (`SET_IN_USE_SQL`, In service and undo), DEV seeds. Readers: `_refuse_in_service` (`IN_SERVICE_SQL`), the holder query (line 53), `core_status_v` (first branch: `in_use` gives `In use` before any hold check) and `reservation_state_v` (`is_stale`). Of 24 `in_use` cores, 4 have a `service_cores` row with an `in_service` event (all 4 held); 20 have neither (seeded by `api/app/seed_dev.py`). The import path (`reservation_import.py`, `reservation_upload.py`) never sets it. | deployment | A seeded `in_use` core shows In service with no reservation and cannot be booked or released. Check production for `in_use` cores without `service_cores` before handover; clear them or record their history. |
| Q5 | Map route line | Both. `map_segments` (`api/app/map/service.py`) draws the `kmz_elements` line of a non-hidden `kmz_groups` row first and falls back to `routes.geom` (`ROUTE_SQL`); `segment_kml` uses `ROUTE_ONE_SQL`. The KMZ upload writes both (`save_shape_logged` and `kmz_route_lines.save_route_lines` in `api/app/ingest/kmz.py`); `app.load_kmz` writes only `routes.geom`; `app.seed_dev_network` writes `routes.geom`. Dev: 1 of 24 segments drawn from `kmz_elements`, 18 from `routes.geom` only. | cosmetic | Pick one store. `kmz_elements` keeps the drawn pieces; then make `load_kmz` write it and stop writing `routes.geom`. |
| Q6 | Import-only columns | `group_label`, `additional`, `port_info_excel`, `remark`: written only by `api/app/ingest/reservation_import.py` (INSERT, line 82) from `api/app/ingest/excel.py` (lines 211-218; `group_label` is always NULL and `additional` always false there). Read only by `api/app/ingest/reservation_upload.py` (duplicate match on `group_label`, `additional`, lines 87-88). Not in any API schema or the UI (0 hits in `web/src`). Dev: 0 of 39 reservations (7 imported) have a value in any of the four. | cosmetic | Drop all four in a `0002` migration once the reservation import is closed; drop `group_label`/`additional` from the duplicate match first. |
| Q7 | Old rows | `upload_rows.status` NULL: 4,882 rows (all `row_group = missing`), uploads from 16 Nov to 4 Dec 2026; set: 870 rows, same span. `measurements.created_by` NULL: 84 rows, 16 Nov to 4 Dec 2026; set: 50 rows, 16 Nov to 4 Dec 2026. The empty ones are not older: NULL status is by design on `missing` rows, and NULL `created_by` is still being written (latest 4 Dec, after the newest set row) by `api/app/ingest/reservation_upload.py` (line 110, sets `upload_id`, so the uploader is known through `uploads.user_id`) and the DEV seeds `seed_dev_loss.py`, `seed_dev_demo.py`, `seed_dev_dashboard.py`. Only `api/app/admin_edits/measurements.py` sets it. | code only | Pass the uploading admin as `created_by` in `reservation_upload.py` (and the seeds), backfill from `uploads.user_id`, then make the column NOT NULL. |
| Q8 | Rules in code only | Requested cores not above free cores: `_check_book` and `_check_segment` in `api/app/reservations/service.py` (after `lock_segments`), `check_booking` and `check_count_only_holds_fit` in `api/app/inventory/capacity.py`; the reservation upload locks through `lock_segments` (`reservation_upload.py` line 678). End ports at the segment's sites: `_refuse_port_outside_segment` in `api/app/admin_edits/ports.py`. SRF and Opportunity ID required: `ReservationCreate` (`RequiredText`) in `api/app/reservations/schemas.py`. Dev: 7 of 7 imported reservations have no SRF ID (and no Opportunity ID); 1 non-imported reservation lacks one or both (made by a seed or before the rule of 30 Nov 2026; the API refuses it now). | code only | Keep the code checks. For SRF, a CHECK `imported OR (srf_id IS NOT NULL AND opportunity_id IS NOT NULL)` would fit today only after the 1 non-imported row is fixed. |
| Q9 | Port label formats | 1,156 labels in 3 shapes: four parts letters+number (625, the FDF shape), two parts letters+number (530, the ODF shape), and one four-part label whose first two parts are letters only (1). All 1,156 already equal their canonical form under `normalize_port_label`. Code splits labels: `api/app/port_label.py` (`normalize_port_label`, `_read_parts`) and `web/src/lib/portLabel.ts` (`parsePortLabel`, used by the ports picker). | cosmetic | None needed; keep `port_label.py` as the one writer and the browser twin in step. |
