# Handover demo workflow

How the Fiber Dashboard is used from data load to release, and a demo script that runs on the DEV seed data.
Audience: solution architect, developers and planners of the receiving team.

## Before the demo

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python -m app.seed_dev
docker compose exec api python -m app.seed_dev_network
docker compose exec api python -m app.seed_dev_demo --reset
```

The first four lines are the one-time setup (see `README.md`); `seed_dev_demo --reset` can be run again before each demo.

`--reset` removes e2e test leftovers, renames old DEV customers to dummy company names and adds 10 fresh `DEMO-`
reservations. Accounts: `planner1` (planner) and `admin1` (admin), DEV password `dev-password-123`. Open
http://localhost:5173 in two browser windows, one per account. Desktop width (1440 px) works best.

## Lifecycle

```mermaid
flowchart TD
    A["Admin loads data<br/>Upload tab: Segments, Sites,<br/>Reservations, KMZ"] --> B["Planner finds free cores<br/>Inventory: Map, Dashboard,<br/>segment Cores table"]
    B --> C["Planner requests cores<br/>Reserve box: cores, customer,<br/>SRF ID, Opportunity ID"]
    C --> D{"Admin decides<br/>Reservations: Needs approval"}
    D -- Reject --> R["Rejected<br/>cores Free again"]
    D -- Approve --> E["Reserved"]
    E --> F["Admin marks In service"]
    E -- planner asks --> G["Release requested"]
    F -- planner asks --> G
    G --> H["Admin releases<br/>or declines"]
    E --> H
    F --> H
    H --> I["Released<br/>cores Free again"]
```

Status words and colours are the same on every page: green Free, blue Requested, amber Reserved, grey In service.

## Demo script

Run steps 1 to 3 as `admin1` or `planner1`, steps 4 and 5 as `planner1`, steps 6 to 8 as `admin1`.

| # | Page | What you click | What the audience sees | Underneath |
|---|------|----------------|------------------------|------------|
| 1 | Upload (admin) | Upload tab, then the Segments, Sites and Reservations tabs. Click Upload to show the file dialog, then Close. | The segment list: one row per site-to-site segment with Route, Distance, Verified cores and Total cores. One primary button: Upload. | Uploads stage every row raw in `upload_rows` with status Ready, Needs review or Rejected before anything applies (`/api/admin/segment-list`, `/api/admin/site-master`, `/api/admin/reservations`). KMZ lines go through `/api/admin/kmz`. |
| 2 | Inventory > Map | Inventory tab. Point at the numbers on the lines. | The network map. The number on each line is the free cores on that segment. The legend under Site A to B explains the line types. | `GET /api/segments` gives each segment's `free_to_reserve`. The map lines come from `/api/map/*`. |
| 3 | Inventory > Dashboard | Dashboard button above the map. | Total, Free, Requested and Reserved cores. One donut per region. The segment ranking shows the fullest segments. | `GET /api/capacity`: counts per status from `cores`, `core_holds` and `service_cores`. |
| 4 | Inventory > Map | Map button. Site A: `DEV Kuala Lumpur DC`, Site B: `DEV Cyberjaya DC`, Cores needed: `2`, Find route. Click the option "1 segment, 32.5 km". | The route options with distance, free cores and Calculated loss. The segment diagram and its Cores table, grouped Requested, Reserved, In service, Free. | `GET /api/routes/route` runs a shortest path over segments weighted by km. Calculated loss = km x 0.25 + 0.1 x splices + 0.5 x connectors. |
| 5 | Reserve box (planner) | Reserve on this route. Click the segment line in the box. Tick 2 cores. Customer: `Meranti Telecom Sdn Bhd`. SRF ID: `SRF-HANDOVER-1`. Opportunity ID: `OPP-HANDOVER-1`. Reserve 2 cores. | The box closes. "Request #N sent. Waiting for admin approval." The 2 cores show as Requested (blue) in the Cores table. | `POST /api/reservations` inserts one `reservations` row, a `requested` event in `reservation_events` and one `core_holds` lock row per core. Nobody else can book those cores now. |
| 6 | Reservations (admin) | Reservations tab. Needs approval chip. Click the `SRF-HANDOVER-1` row. Approve. | The drawer with SRF ID, customer, route, cores with ports and loss, and history. After Approve the status is Reserved (amber). | `POST /api/reservations/{id}/approve` adds an `approved` event. Reservations are insert-only: the status is derived from events. The header badge count drops by one. |
| 7 | Reservations (admin) | Open the same row again. Mark in service. | Status In service (grey). The cores show In service on the Inventory Cores table. | `POST /api/reservations/{id}/mark-in-service` adds an `in_service` event with its cores in `service_cores`. |
| 8 | Reservations (admin) | Close the drawer. Click the `DEMO-10410` row (Seroja Bank Berhad, Reserved). Release. Tick 1 core. Confirm release. | History gains a Released line. The released core is Free again in Inventory. The reservation and its other cores stay Reserved. Cores in service cannot be released: an admin clicks Set back to Reserved first. | `POST /api/reservations/{id}/release` adds a `released` event with its cores in `release_cores` and deletes only their `core_holds` rows. Nothing else is deleted. |

Optional: as `planner1`, open a Reserved reservation and click Request release to show the planner side of step 8.
The admin then sees it under Needs approval as Release requested.

## Roles

| Action | Planner | Admin |
|--------|:-------:|:-----:|
| See the map, Dashboard, segments, cores and every reservation | Yes | Yes |
| Request cores (Reserve box) | Yes | Yes |
| Withdraw own request while it waits | Own | Own |
| Approve or reject a request | No | Yes |
| Keep a stale reservation (no approval or keep for over 3 months) | Own | Yes |
| Request release of chosen cores | Own | No (releases directly) |
| Release cores, decline a release request | No | Yes |
| Mark In service, set back to Reserved | No | Yes |
| Correct customer or planned date | No | Yes |
| Assign cores to a count-only (imported) reservation | No | Yes |
| Upload Segments, Sites, Reservations and KMZ; edit segments, sites and ports | No | Yes |
| Manage user accounts | No | Yes |

The API decides the actions once (`api/app/reservations/actions.py`, `allowed_actions`). Buttons show only the
actions the API lists for the viewer.

## Known gaps

This is a prototype handed to a professional team. Known gaps:

- Plain HTTP only, no TLS proxy. Session cookies are not marked secure in production (`COOKIE_SECURE=0`).
- Login is a local username and password. No SSO, no password reset by email.
- No automatic database backup schedule. `scripts/backup-db.sh` must be put in cron by hand.
- Migrations do not run on API start. Run `alembic upgrade head` after every deploy.
- Excel import of reservations is count-only: ports and core assignment are added by hand afterwards.
- The map needs `web/public/map/malaysia.pmtiles` downloaded once per machine (`scripts/get-tiles.sh`). Without it
  the map falls back to a plain overlay.
- The e2e tests share the DEV database and leave rows behind. Run `seed_dev_demo --reset` before a demo.
- Desktop only, light theme only. No mobile layout.
- Some API error messages still say "Registered cores" where the screens say "Verified cores".
