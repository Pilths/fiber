# Fiber Dashboard PRD

Last verified: 2026-11-27, checked against branch dev commit 97a437d (new Upload text checked; older KMZ text not re-checked)

## 1. Executive Summary

The MVP gives planners one web dashboard to find free cores, reserve them, and check loss per core. The original target was 31 October 2026. As of 26 November 2026 it is not live: `main` holds the code that will go live and is still in development.

**Problem Statement:** Cable management, core reservations and dB loss are tracked from Excel exports of the source system. Planners cannot quickly see which cores are free, which reservations have gone stale, or where measured loss differs from calculated loss.

**Proposed Solution:** A web dashboard for up to 50 concurrent users. The main areas are fiber health (cores and ports, reservations, loss per core) and route planning, where a planner finds a route and sends a Reserve cores request that an admin approves. The Inventory page is the home (map, segment list, segment diagram and Cores table), and reserving opens as a box over it (see `docs/DESIGN.md`). Data is loaded from Excel files by an admin (the Reservation workbook and the site master workbook, uploaded separately); real KMZ import is later.

**Success Criteria** (agreed targets):

| Measure | Target | How measured |
| --- | --- | --- |
| Find and reserve free cores | A planner submits a reservation request in 2 minutes or less | Timed test with 3 planners on mock data, then real data |
| No forgotten reservations | 100% of reservations older than 3 months appear in the Action needed list (tagged Stale) and trigger a daily reminder until kept or released | Automated test plus a count of stale items older than 4 months, target 0 |
| Measured loss coverage | At least 80% of segments have a measured reading | Share of segments with at least one measurement, available from the API only (no screen yet) |
| Reservations in one place | 100% of new reservations created in the dashboard after go-live. | Count of reservations recorded outside the dashboard, target 0 |

## 2. User Experience & Functionality

The MVP serves two personas through eight user stories; login and roles stays in the MVP, because approval, release and attribution need it.

**Design decisions**

The layout, page structure, patterns and style tokens live in `docs/DESIGN.md`. It wins over this PRD for layout and UI. Fixed constraints that stay:

- Desktop only (office computers). Minimum width 1200px; checked at 1280, 1440 and 1920. No mobile or tablet layouts.
- WCAG 2.1 AA.
- Status and warning levels are never shown by colour alone.
- Light theme only (dark theme is Later / parked).
- Text at least 11px; text contrast at least 4.5:1; non-text contrast at least 3:1.
- The selection is written to the URL hash (`#segment=AABB-BBCC`, `#route=AABB-DDEE`).
- Everything works without the map: search and lists reach every segment and route.
- UI and design work is done by Opus or Fable subagents (see `CLAUDE.md`).

**Terms**

- **Site:** the general term for any place a segment ends: a site, a building in it or the equipment in that building, such as a data center or TOC. Every site has latitude and longitude in the Excel. One site is one place with one name of any length (free text, trimmed) that has no "-" inside, because "-" separates the two names in a segment link. A data center (DC) is a site of kind 'data_center', set by the site master Type column (blank or Trunk = site, DC = data_center, TOC = toc).
- **Nodes:** an Excel column name only, used by the parser. It is not a domain or database term, because it means different things to different people. Its value is a site pair `LRD-LRD` and becomes a segment.
- **Segment:** a connection between two sites (site A and site B). The app gives every segment its own ID. A segment carries many cores.
- **Route:** a named group of segments end to end, with sites in between; each KMZ line shows one route. A route is a label for display and the line on the map. Routing runs over segments, not routes. Several routes may share the same two end sites.
- **Core:** one fibre core in a segment's cable, connecting a port at site A to a port at site B. The app keeps no circuit ID (owner decision, 11 Nov 2026: no data source).

Confirmed by the data owner (21 October 2026): two sites have at most one segment; one segment carries many cores.

To confirm against the mock files arriving 22 October 2026: KMZ lines are named `<site A> - <site B>`, but several routes can share the same two end sites, so a KMZ name may match more than one route. Such lines go to the validation report.

**User Personas**

- **Planner:** finds free cores, requests reservations for customers, plans routes, and reviews stale reservations.
- **Admin:** one of several admins in a tightly monitored enterprise; approves, rejects and releases reservations, uploads and updates Excel data (KMZ lines too), and manages access. Roles beyond planner and admin: TBD.

**User Stories and Acceptance Criteria**

1. As a planner, I want to search by customer, core or segment and see its cores, so that I find free cores without opening Excel.
   - Global search matches customer, segment and core.
   - Segments are labelled by their two sites and show their free cores and status mix; planners can filter by region and route type.
   - Each core's status is visible at a glance, and status is never shown by colour alone (for example hatched for Reserved, outlined for Available).
   - Only verified cores are shown. A cable is usually 144 cores, but the data knows only the cores found at core verification (Excel "Core Secured", stored as `segments.survey_cores`). A segment gets one core row per verified core, numbered 1 to the verified core count. Cores with known port ranges show their port labels; the others have blank ports until known. The total cores of the cable (`segments.cable_size`, default 144, admin-editable) is info only, shown as "Total cores", and never shown as core rows.
   - A segment with no verified core count is "not verified" and cannot be booked until an admin enters a count (a segment edit, kept as history). When the admin raises the count, more cores appear; nothing is rebuilt.
   - The Cores table shows one row per core, grouped by status (Requested, Reserved, In service, Unassigned, Available) with counts in the group headings and no filter chips. A count-only reservation shows as an "Unassigned" row. Columns: Cores, Customer, Planner, SRF, Planned, Days held, Ports. Loss is in the core details. See `docs/DESIGN.md` section 3.
   - The "Free" figure (in the Free chip and the segment list) is Available cores minus the remaining unassigned cores of active reservations on that segment.
2. As a planner, I want to request cores for a customer with a planned date, so that capacity is held once an admin approves it.
   - Reserving starts from "Reserve on this route" after a Site A to B search (a one-segment reservation is a route between that segment's two sites). The reserve box opens: the planner selects each segment in the box and ticks its Available cores (core, ports at both ends, Calculated loss, Measured loss), "Cores needed per segment" sets N, and "Reserve N cores" is enabled when every segment has N ticked. The planner then fills Customer, SRF ID and Opportunity ID (all three required) and Planned date (optional). Closing the box with cores ticked asks to discard. After submit, a closable "Request #N sent" box shows and the new Requested row is highlighted in the Cores table. Submitting it sends a request; nothing is reserved until an admin approves.
   - The customer is required. It is picked from a customer table; the Reserve form warns and blocks submission without a customer. Adding a new customer warns about similar existing names, and the admin sees a new-customer flag on the request.
   - Each reservation records the customer, planner, planned date, request date, and the admin who approved or rejected it.
   - Reservations are append-only: no editing in place. A change, approval or release is a new record, and earlier records stay as history.
   - On a segment, only Available cores can be ticked; in use and reserved cores are not in the list.
   - On a route, the planner enters the cores needed per segment, the reservation takes that many on every segment, and the planner ticks the cores of each segment (the server no longer picks the first free cores; 3 Nov 2026). Changing the cores per segment (a per-segment override) is Later / parked. If any segment has fewer free cores than needed (or is not verified), the option is flagged without a sentence: its lowest-free pill turns red with a warning symbol, it sorts last, and Reserve on the route stays disabled.
   - Nobody, planner or admin, can book more cores on a segment than its Free figure; the API answers 409.
   - A count-only reservation holds a number of cores on a segment without naming them (`unassigned_cores = N`). It comes from the Excel import (a core count and no Core assignment). It marks no cell, but it lowers Free. An admin later assigns specific cores with the `assign` action (admin only), which adds cores and holds and saves an 'assigned' event. The remaining unassigned count is `unassigned_cores` minus the cores added by 'assigned' events, derived because reservations are insert-only. Assign only adds cores to an unassigned count, so cores are still never corrected or swapped. Releasing a count-only reservation releases its remaining unassigned count with it.
   - A new request holds its cores as Requested until an admin approves or rejects it; approval reserves them and rejection frees them.
   - Admins are notified of each new request in the app only (the amber waiting count on the Approvals tab). Email is not built; it waits for SMTP access.
   - Only an admin can approve, reject or release a reservation.
   - A pending request with mistakes is rejected by the admin, with optional Remarks the planner can see, and the planner creates a new one.
   - An approved reservation can be corrected by an admin, only for customer and planned date. Remarks are optional. The correction is saved as a new 'corrected' event; it replaces what is shown, while the old values stay in history. API only, no screen yet.
   - Cores are never corrected or swapped. Wrong cores mean release and a new request.
   - A route reservation is one request across all its segments, approved or rejected as a whole; a rejection can carry optional Remarks the planner can see.
   - If two planners select the same core, the first request submitted wins; the second planner sees which cores are taken and picks again.
   - An admin can submit a request too. A different admin approves it when more than one admin exists; with a single admin, that admin approves it. The history shows the approving admin's name in both cases. Not enforced yet: the code lets any admin approve or reject their own request even when other admins exist.
   - Planners track their own requests in the My reservations list (its own tab), with chips All, Action needed, Pending and Stale, the age in days, and an Action needed count badge. A core's detail shows its reservation history, with Keep and Release (the reservation history endpoint, TASK-077, is built).
   - Pending requests never expire; admins see them oldest first with their age, and the Approvals tab shows how many are waiting.
   - A planner can withdraw their own pending request; the withdrawal is saved as a new record and the held cores are freed at once.
3. As a planner, I want stale reservations flagged and reminded, so that none is forgotten.
   - A reservation is stale 3 months after it was approved. An imported reservation with no reserved date starts at its import date, and the upload preview warns the admin. Keeping it restarts the 3-month clock, and each keep is saved as a new history record.
   - Stale reservations appear in the Stale chip and the Action needed count badge on My reservations; so do reservations hit by an upload conflict or a fiber cut on the segment.
   - The 3-month rule and "today" in the daily digest use the Asia/Kuala_Lumpur time zone.
   - The planner keeps a stale reservation or sends a release request; only an admin releases it. A release request appears in Approvals and its waiting count, the cores stay Reserved until an admin releases them, and a declined release can carry optional Remarks the planner can see.
   - A release request chooses which segments (cores) of a route reservation to free; the rest stays reserved. Releasing all its cores ends the reservation.
   - Release is not deletion. It adds a 'released' event; the reservation, its cores and all events stay forever, and only the core's lock is freed. The event history is the log.
   - A daily email digest per planner repeats until each is kept or released. The digest is not built; the in-app list and count badges are the only reminder for now.
   - The Cores table tags reservations past the stale rule above as "Stale".
4. As a planner, I want to compare calculated and measured loss per core, so that I can find high-loss cores.
   - Loss is per core. Each core has a Calculated loss, from this formula: Calculated loss (dB) = distance_km x 0.25 + 0.1 x splices + 0.5 x connectors, with splices = distance_km / 4 (exact) and connectors = 2 per segment, rounded to 2 decimals (32.5 km = 9.94 dB); a route sums its segments' values; it is the same for every core on a segment, and a Measured loss, from a physical field test with test type, date and field team. The formula lives in one backend function, so it can change later. Distance comes from the Excel, per segment; a route's distance is the sum of its segments. A segment with no distance has no Calculated loss and shows no distance, never 0 dB.
   - Every measurement is kept as history; the latest is shown. Measurements are stored per core. A route shows how many of its segments are measured (x of y); how it summarises its segments' levels is left to design.
   - For each measured core, planners see Calculated loss, Measured loss and the deviation in percent of measured from calculated, with a warning level: green 0 to 3%, amber 3 to 7%, red 7 to 10%, and anything above 10% red and marked off-scale. The form is open: a chart, a list of cores sorted with the highest warning first, or both. The user must be able to see every core in the list, none hidden or cut off.
   - Per-core loss shows in the core details and in the reserve box list. It is never labelled just "Loss". A fuller loss view may come later.
   - Each warning level has a label or shape, so colour is never the only signal. Thresholds are fixed for now; editable thresholds: TBD.
   - Deviation = (measured - calculated) / calculated; a measured value below calculated counts as green.
   - The difference in dB and percent, last test date, and measured or calculated-only status are available per core. The source data has test method and field team, which the backend cleans; both are stored and shown with the measurement.
5. As a planner, I want to pick two buildings and see route options, so that I can choose a route with enough free cores.
   - Routing runs over segments: each segment joins two sites, weighted by km. Routes stay as labels for display and as the KMZ line on the map.
   - The route planner ("Site A to B") takes From, To, Optimise for (Shortest distance or Most free cores; no "lowest loss" until loss data exists) and Cores needed per segment.
   - Up to 5 route options are shown, each with its segments in order as building A to building B, with each segment's km and free cores, grouped under their route label where there is one. Each option shows total km, Calculated loss, and the fewest free cores on any segment of the path (the bottleneck, shown).
   - Options are ranked by the Optimise for choice: shortest km, or most free cores (the fewest free cores on any segment of the path, higher is better). Options without enough cores come last, and the best option carries a "Best match" tag.
   - The user must be able to see every option returned (as many as the network gives, up to 5), none hidden or cut off. A selected route shows as the 2D route ribbon (see Design decisions).
   - From and To list all sites, so any site can route to any site, including starting or ending a route inside a route.
   - A route option's Calculated loss is the sum of its segments' Calculated loss (each segment counts its own 2 connectors).
   - Each option shows loss confidence, as measured segments out of segments on the path.
   - An option with too few free cores (or a segment not verified) is flagged without a sentence: its lowest-free pill turns red with a warning symbol, it sorts last, and Reserve on the route stays disabled.
   - Invalid input clears the results and shows an inline error on the field.
6. As a planner, I want to see real routes on a map, so that I understand where segments run.
   - MapLibre GL JS draws each segment as a straight line between its two sites over the self-hosted basemap, with the drawing rules in Design decisions (data center square, other site diamond, line weight by route type, free-cores chip). Clicking a segment selects it and fills the segment diagram and the Cores table on the Inventory page. KMZ shapes are not in the MVP map: segments are straight lines. One mock route with a drawn shape (two segments between three sites, stored as a route line) is drawn in place of its straight lines to prove the line-shape path works end to end. Real KMZ import is Later / parked; routes stay labels.
   - Basemap colours come from the UI colour palette (light theme); the UI is built first and the map follows.
   - By default the map shows only sites that have segments, plus segment lines. The other sites (about 36,000 from the Site Location sheet) are an optional clustered layer. No tile or response caching in the MVP; performance is tested after the MVP and cached only if slow.
   - Site coordinates come from the Excel where available. For real KMZ import (Later), each KMZ line is matched to a route by the site A and site B in its name (`<site A> - <site B>`); the exact format is confirmed against the mock files. Because several routes can share the same two end sites, a name may match more than one route. Routes that cannot be matched, or match more than one route, are listed in the validation report. A site without valid coordinates takes its position from the end of a KMZ line that touches it; with neither, it is listed but not drawn on the map. Segments and routing still work for it.
7. As an admin, I want users to sign in with roles, so that reservations and uploads are attributable.
   - Roles: planner and admin. Sign-in starts with local accounts; enterprise SSO is a later option. Admins create accounts and reset passwords; there is no self-signup, and a password change is forced at first login. Accounts are deactivated, never deleted: history keeps the user's name, their pending requests stay in the admin queue, and their stale digests go to all admins.
   - Stays in the MVP, because admin-only approval and release need sign-in, and it is built right after the approval flow so it is never the story left for last.
   - Admins get admin functions (Approvals and Upload as top tabs, Users) that planners never see, and can use every planner function too. Users is reached from an admin-only item in the account menu (top right), which opens the users screen.
8. As an admin, I want to upload Excel files, so that data updates without a developer. (KMZ upload and a segment list upload (Link, Distance) are built.)
   - The Upload screen has the tabs Segments, Sites and Reservations. Segments and Sites list every segment and site (Add, Edit; Segments filters by search, site and route, "No route only" and "Not registered only"), and Download writes the live Sites and Segments as one Excel workbook that the upload reads back. Each segment has a KMZ routes card: its stored route lines (Remove with Undo for 5 seconds; history kept) and an upload of a KMZ for that segment only, where each line shows as new, same or replaces route. The Import KMZ box imports route lines only: each line shows its end distances from the segment's sites and its km against the Excel distance ("km differs" over 10 %), duplicate (repeated in the file) or same (already stored; never stored twice), and an untitled line gets a closest-segment suggestion that applies only when accepted.
   - A separate admin area, outside the planner functions (the Upload tab).
   - Python validates and cleans each file and reports rejected rows. Excel stays manually updated after go-live, so uploads repeat: a re-upload updates existing records and adds new ones without duplicates; segments are matched by their two sites, in either order (two sites have at most one segment), routes by their two end sites, and never import ports from Excel (every reservation row is a count-only reservation).
   - New measurements are appended to history, never overwritten. Reservations are imported from Excel only until the import is closed. The admin upload area has an optional one-time switch, "Close reservation import". Until it is closed, every upload imports its approved reservation rows whose cores are free; a row whose core is already held is skipped, so re-uploads never duplicate or change a reservation. Reservation rows appear as their own group in the preview, so the admin sees exactly which reservations will be imported before confirming. Closing takes optional Remarks, is saved as a history record and cannot be reopened in the MVP. After it is closed, reservation rows in an uploaded Excel are ignored and listed as a warning in the preview, and new reservations are made only in the dashboard.
   - Every upload shows a validation report first; nothing is saved until the admin confirms.
   - **Site master upload (replace-file model).** The site master is its own workbook, separate from the Reservation workbook, and is uploaded on its own. (A one-time load with dashboard editing afterwards is proposed and parked, not decided: see Later / parked item 12.) It has one Sites sheet (site_name, latitude_in_decimal, longitude_in_decimal, region, optional Type (blank or Trunk = site, DC = data_center, TOC = toc), other columns). The DC list sheet was removed on 16 Nov 2026.
     - The sheet is found by its headers, not its name: it is the one with site_name, latitude_in_decimal and longitude_in_decimal. Header matching ignores case and spacing. If no sheet matches, the upload is blocked with a clear message naming the expected headers.
     - The admin uploads the new file. It goes to staging (nothing is written yet) and is compared with the database: Added (insert), Changed (update, kept as data edit history with the upload as the reason), Missing from the file (marked inactive, never deleted; if a segment or reservation uses it, it stays active and shows a warning) and Problem (Needs review). Sites key on site_name.
     - The preview shows summary counts first, then filters Added, Changed, Missing and Problem (about 36,000 site rows). The admin applies it. The applied file becomes the "current file", shown with name, upload date, uploader and row counts. Previous uploads are kept for comparison.
     - Whole-file checks block that sheet: empty, required headers missing, duplicate keys, or the new sheet has 10% or more fewer rows than the database (the admin can override with a confirmation).
     - The DC List sheet, the LRD link and "possible rename" were removed on 16 Nov 2026; a DC List sheet in the workbook is ignored.
     - The values empty, "TBA", "N/A", "NA", "-" and "TBC" count as blank, not as invalid text.
     - A site with invalid coordinates is Needs review and not drawn on the map, but segments and routing still work for it.
     - The per-row checks above still apply (coordinate box, region spelling map, unknown region is Needs review). A parser failure never blocks the import and nothing is guessed. A field edited in the dashboard is protected from uploads; the preview shows "edited in dashboard, file differs".
     - Undo of a site master upload is not in the MVP. Previous uploads are kept for comparison; the undo or rollback button is Later / parked.
     - The Reservation workbook (Reservation sheet) and the site master workbook (Sites sheet) are two separate uploads. The sample file holds all four sheets together for convenience only. Each upload is recognised by its sheets' headers, not by file or sheet name.
   - The customer is required in the Excel too. A reservation row without a customer is Rejected in the preview and not imported; the admin fixes the Excel and uploads again, and the fixed row imports then.
   - A reservation row without a reserved date still imports, with the import date as the start of its stale clock and a warning in the preview.
   - Every upload row is kept raw in staging with its sheet name and row number, and gets a status: Ready, Needs review or Rejected, with a reason shown in the preview. Needs review means a row the admin must look at before it can import; Rejected means it cannot import until the Excel is fixed. The admin fixes a row in the dashboard with optional Remarks (kept as history and protected from later uploads), or cleans the Excel and uploads again.
   - Parsing is layered: the raw text is always kept and parsed fields are added on top. A parser failure never blocks the import; the row goes to Needs review.
   - A region spelling variant (for example "Nothern") is mapped to North, Central, South or East Coast. A region value that cannot be mapped goes to Needs review with a reason, never a silent guess.
   - A site or DC with latitude and longitude outside a Southeast Asia box (roughly latitude -11 to 21, longitude 92 to 141; Malaysia is latitude 0.8 to 7.4, longitude 99.6 to 119.3) goes to Needs review, because swapped values, 0,0 and typos would plot in the wrong place and break distances.
   - The standalone checker `excel_check` and the old sample-workbook seed were removed on 16 Nov 2026; data loads via `python -m app.load_data`. The upload preview uses the shared check functions.
   - Segments are grouped into routes as the Excel states; where it does not, by chaining site pairs from the route's site A to its site B, and any chain with more than one possible path is flagged in the report.
   - Many rows with the same two sites are normal, because one cable has many cores. The validation report warns when the same Port ID appears twice or when a cable looks listed twice between the same two sites, and the admin decides what to keep before anything is saved.
   - After the first import, the dashboard database is the source of truth and the Excel is a feed. A field edited in the dashboard is protected: a later upload that differs shows as a conflict in the preview and keeps the dashboard value unless the admin ticks the Excel value.
   - The Admin area runs an upload in three steps: Upload, Preview and Confirm. The preview groups rows as New, Changed, Conflicts, Not in this file, Needs review and Rejected, each with its warnings and row status. Rows missing from a file are left untouched and listed as Not in this file. The site master upload below is the exception: it uses the replace-file model.
   - An upload never changes a reservation. If an uploaded row conflicts with a Requested or Reserved core, for example the segment is marked cut or the core no longer exists, the preview flags it and the reservation goes to the Action needed list.
   - Admins can edit data in the app, because the Excel is a feed and not the source of truth. The MVP covers fiber cut on a segment (cut or restore; In use comes from the Excel and Reserved from the reservation flow), segment details (distance, region, sites A and B, verified core count, total cores) and site details (name, coordinates). Everything else is v1.1. Each edit is saved as a new history record (reason optional, owner decision 5 Nov 2026); a changed distance recalculates loss, and marking a segment cut sends the reservations on it to Needs review.
   - Paste ports (Edit segment): the admin pastes the port column from the build sheet for the site A end and/or the site B end, one label per cell (a cell may span several lines, as Excel pastes it); the first label is the core at "Start at core" (default 1). A blank line skips that core. A preview lists each core with old and new ports and a check: New, Replaces, Unchanged, Problem (duplicate label in the paste, label already on another core at that site, core above the verified core count, text that is not a port label). Apply saves all non-problem rows at once; each change is kept as history like the single-core ports edit. Port labels have two shapes only (owner decision, 12 Nov 2026): FDF1-MOD2-T3-P5 (frame, module, tray, port) and ODF1-P5 (wall ODF, port). Typing or pasting is read leniently (`fdf 1 / mod 2 / t3 / p5`, `M2` for `MOD2`, a cell with the parts on separate lines) and saved in the one canonical form; anything else is refused (422) in the single-core edit and shown as Problem in Paste ports. Each part is a number or letters (1 to 4 characters of A-Z and 0-9; `FDFA-MODB-TC-P12` is valid). In the single-core edit the admin picks FDF or ODF and fills one short box per part (FDF ID, Mod, Tray, Port, or ODF ID, Port), so nothing is typed freely. Labels are unique per site. Older labels in other shapes are kept as they are until edited.
   - Use total cores: a button beside the verified core count in Edit segment that copies Total cores into it, for a newly built cable that needs no verification.
   - Admins can add a Measured loss test by hand from core details ("Add test": dB, test date, test type, field team). It is appended to the history and attributed to the admin. Allowed on segments without a verified core count too.
   - Each upload is logged with who, when and what changed.

**Non-Goals**

- Joint closures on the map.
- Real-time data; the source is exported files (updated manually by admins, also after go-live), some will be added manually to database.
- Editing reservations in place: overwriting a saved reservation's customer, date or cores. Changes are added as new records, so history stays complete.
- A loss budget.
- Free-text customer entry without the similar-name warning.

## 3. AI System Requirements

Not applicable: the MVP has no AI features. Route options come from graph search on the segment network (NetworkX), so there are no AI tool requirements or output-quality evaluations.

## 4. Technical Specifications

The stack is one choice per layer, packaged with Docker Compose, with a Python API between the files and the database.

**Architecture Overview**

```text
 1. Files            Excel and KMZ files
                     (segments, cores, measurements, routes)
                            |
                            | upload
                            v
 2. Admin page       upload, validation report, admin confirms before saving
                            |
                            v
 3. FastAPI backend  validate and clean | KMZ conversion (one KMZ line per route)
    (Python)         routing (NetworkX) | reservation rules (3-month stale
                     check, daily reminder job: planned, not built)
                            |
              +-------------+--------------+
              | read and write             | daily digest (planned)
              v                            v
 4. PostgreSQL + PostGIS       5. SMTP relay (planned, not built)
    reservations, customers,      company-domain sender, access TBD
    measurements as history

 6. React app        planner and admin screens, MapLibre map (self-hosted
                     tiles); reads and writes through the FastAPI backend
```

How to read it:

1. An admin uploads Excel and KMZ files on the Admin page.
2. The FastAPI backend validates and cleans them, shows a report, and saves only after the admin confirms.
3. Routing, reservation rules run in the same backend (the daily reminder job is planned, not built).
4. Data is stored in PostgreSQL with PostGIS, and measurements are kept as history.
5. The React app (planner and admin screens, and the map) reads and writes only through the backend.
6. The reminder job would send the stale-reservation digest through the SMTP relay (planned, not built).

Files enter through the Admin page, the Python API validates and stores them, and the app reads and writes everything through the same API.

**Stack**

| Layer | Choice |
| --- | --- |
| Frontend | React + TypeScript (Vite), Tailwind CSS; Geist and Geist Mono fonts, self-hosted |
| Map | MapLibre GL JS with OpenStreetMap data, PMTiles extract capped at zoom 14, self-hosted glyphs, sprites and a light basemap, no external map API |
| Backend | Python + FastAPI; also handles Excel and KMZ conversion and cleaning, routing with NetworkX, reservation rules (the daily reminder job is planned, not built) |
| Database | PostgreSQL with PostGIS |
| Deployment | Docker Compose on a company-managed server; the exact host is confirmed with IT before go-live |

**Integration Points**

| Integration | Purpose | Status |
| --- | --- | --- |
| Excel exports from the source system | Sites (all with latitude and longitude), segments, routes, cores, ports, measurements; schema built from the column headers; after the first import a feed, not the source of truth | Sample workbook received 22 October 2026 (see Sample Excel workbook below); real data not yet available |
| KMZ files | Route coordinates, one KMZ line per route, matched to Excel; join key TBD | Built: KMZ upload and `app.load_kmz` draw road-shaped lines, matched to segments by the title `AAAA-BBBB` |
| SMTP relay | Daily stale-reservation email digest; email to admins on each new reservation request | Sender address must be registered under the company domain; access and registration TBD, and they decide whether email ships in the MVP |
| Daily scheduler | Digest and stale checks | Planned, not built: a cron entry or a small looping service (APScheduler is not installed); it records its last run, so a restart never sends the digest twice |
| Authentication | Sign-in and roles | Local accounts first; enterprise SSO later |

**Data Model Foundation**

The planning side comes first: reservations, customers and planners as separate tables, with reservations as insert-only rows. Around it: sites (data centers and TOCs), segments with a route type derived from the kinds of their two end sites (Trunk, Metro, DC-DC, DC-TOC; never uploaded or edited) and region (North, Central, South, East Coast), routes (several segments end to end), cores, ports, and measurements kept as history. Site names are unique across all regions, and many sites can share a region. A site has an active flag: a site missing from a site master upload is marked inactive, never deleted. The four regions stay as they are; new values come by migration when real data shows them. Measurements also store test method and field team. Ports connect through cores to another site. The app assigns its own internal ID to every site, segment and route. Uploads match segments by the two sites, and ports by Port ID. Site is the general term for a site, a building or the equipment in it, and measurements are stored per core. The baseline migration `0001_baseline` holds `segments.cable_size` (default 144, info only), `reservations.unassigned_cores` (int, not null, default 0, set at insert) and the event type 'assigned'. After the first import the dashboard database is the source of truth and the Excel is a feed; fields edited in the dashboard are protected from later uploads, and every edit is kept as history with optional Remarks.

**Sample Excel workbook**

Walked through with the data owner on 22 to 24 October 2026 (`Sample/Sample Excel Structure.xlsx`, four sheets in one file for convenience; in real use the Reservation workbook and the site master workbook are separate files). Real data is uncleaned, so the rules below keep raw values and flag what they cannot read.

| Sheet | MVP | Rows |
| --- | --- | --- |
| Reservation | Imported (the only operational sheet) | About 102 |
| Monitoring | Not imported; the planner says the data is not accurate. v1.1 or later | |
| Site Location (sites sheet) | Imported as sites (site master upload) | About 36,000 |
| DC List (DC sheet) | Not imported (removed 16 Nov 2026; ignored if present) | About 100 |

Reservation sheet (header on row 1):

- **Region:** some blocks are merged cells, others repeat per row. Merged cells are filled forward. Spelling variants (for example "Nothern") map to North, Central, South or East Coast; an unknown value is Needs review with a reason.
- **Nodes:** `AABB-BBCC`, split on '-' and matched to a segment by the unordered site pair. The suffix "(additional core)" means another reservation on the same segment: it is stripped to match the segment, and the reservation gets an `additional` flag. An unknown site code is Needs review.
- **Distance(KM):** the segment's distance comes from this sheet.
- **Core Secured:** the number of cores found available at core verification. Stored on the segment as `survey_cores`. It sets how many core cells the segment shows.
- **Expected CV Ready:** the core verification date (an Excel serial date). Stored on the reservation as `cv_ready_date`.
- **Port Info:** physical labels from both sites, free text with checklists, quality comments, sometimes dB loss and distance. Stored raw only in the MVP. Parsing it is a nice-to-have for later.
- **Contractor, Remark:** free text, stored raw.
- **Fiber core monitoring:** one of two 3-letter codes the data owner cannot disclose. Stored as free text; the dashboard suggests values already in use. The codes are never hardcoded.
- **Fiber monitored Y/N/WIP:** stored as is (Y, N or WIP) and displayed only; its meaning is still vague.
- **Fiber core requestor:** a company name or "internal usage", free text, uncleaned, may contain comments. It becomes the reservation customer. The customer stays required, so a blank requestor is Rejected. The preview shows near-matches by trigram similarity so the admin can merge customers.
- **Fiber core request date:** the reservation date.
- **Aging(days):** ignored on import; computed live in Asia/Kuala_Lumpur from the reservation date.
- **No of core requested and Core assignment:** the real reservation. Core assignment holds port ranges per site, for example `AABB Tray 1 P1-P2` and `BBCC MOD B P23-24`. The two sites' ranges are paired in order (P1 with P23, P2 with P24). A length mismatch or a malformed range (for example `P23-282`) makes the row Needs review. Never guessed.
  - Core assignment blank and a count present: a count-only reservation. The row is Ready and imports as a reservation with `unassigned_cores = N` and no specific cores.
  - Core assignment blank and the count blank: Needs review.
  - Open question: whether real rows have blank or short Core assignment. To be checked by running `app.load_data` on the real file on the work laptop (`excel_check` was removed 16 Nov 2026). If every real row lists its cores, a blank Core assignment could become Needs review instead of a count-only reservation.
- **Core balance:** computed; ignored on import. It is Core Secured minus assigned, which matches the dashboard's Free logic.
- **Title rows** (for example "DWDM Trunk Route 1", "DWDM Route 2", "Company A project") are group labels. They apply to the rows below until the next title and are stored as `group_label` on each reservation.

Site Location sheet (the sites sheet; found by its headers, not its name or position): in the sample the header is on row 4 (rows 1 to 3 are a title and blank). Every row is a site. Columns: SITE_NAME, LATITUDE_IN_DECIMAL, LONGITUDE_IN_DECIMAL, then 2G, 3G, 4G, REMOTE VSAT, CPE, PDH Microwave, SITE_TYPE, STRUCTURE_TYPE, PMSHIP, SHARING_TYPE, STRUCTURE_HEIGHT, DESCRIPTION, CREATED_BY, CREATED_WHEN, MODIFIEDBY, MODIFIEDWHEN, STRUCTURE_OWNER. Name, kind, location and region are real columns on the site. Every other column goes into one `details` JSON field, shown in the site panel, so a new Excel column needs no schema change. All sites are expected to have latitude and longitude; the coordinate check above applies.

DC List sheet: no longer imported (removed 16 Nov 2026; the site master upload ignores it). Old description, kept for existing data: columns No, State, City, Cluster, DC NAME / LINK, LRD, E2E Status, Fiber Leg, lat, long. A DC is a site of kind 'data_center', linked to its LRD site row, not a separate place. A DC may have its own latitude and longitude, which can differ from its LRD site; when its own are blank or invalid it uses the linked site's, labelled "location from site <LRD>". E2E Status, Fiber Leg (the number of cables entering the DC), State, City and Cluster go in `details`.

**Non-Functional Requirements**

- Up to 50 concurrent users. About 36,000 sites, about 100 DCs, hundreds of sites with segments, and up to about 100,000 cores. This is small for PostgreSQL with indexes (pg_trgm GIN on site names, btree on `cores.segment_id`, GiST on site location).
- Time zone: all date logic (the 3-month stale rule, the daily digest's "today") and date display use Asia/Kuala_Lumpur. Timestamps are stored in UTC (timestamptz).
- Desktop only, minimum width 1200px, checked at 1280, 1440 and 1920. Light theme only. Text contrast of at least 4.5:1 and non-text contrast of at least 3:1 (WCAG 2.1 AA).
- Keyboard-operable navigation, controls and panels. Automated tests cover the reservation flow (request, approve, reject, release, correct), upload validation and the loss bands; the UI also gets a manual check at the four widths.

**Security & Privacy**

- A tightly monitored enterprise with several admins: every upload, reservation request, approval, release and data edit is attributable to a user and kept as history.
- Customer names are business data; no data leaves the network, since tiles, fonts and sprites are self-hosted.
- Secrets such as database and SMTP credentials live in environment variables, never in the repository.
- Nothing is deleted in the MVP; all history is kept. Compliance requirements and retention rules are checked with IT later.

## 5. Risks & Roadmap

All five MVP items are planned for 31 October 2026, about 11 days from this draft, so the cut order matters more than the dates.

**Phased Rollout**

1. **MVP, by 31 October 2026:** fiber health (cores and ports, reservations and loss per core) and route planning; the MapLibre map page (straight segment lines, plus one mock route with a drawn shape; real KMZ import is later); Reserve cores with admin approval; admin upload with a preview step, including the site master replace-file upload; admin editing of core status, segments and sites; email digest; login and roles. If time runs short, the email digest moves to v1.1 first; the next cut is the MapLibre basemap, with a plain SVG map of sites and straight segment lines as the fallback; after that, segment and site editing moves to v1.1 and core status editing stays. Gate to ship: tested on real exported data. Status 26 November 2026: built except the email digest; not live; gate to ship (real data upload) still open.
2. **v1.1:** email digest and admin request emails if cut or the SMTP relay is not ready (the in-app Action needed list ships first either way); a mini map in the upload step to compare a new KMZ route with existing routes (idea, to decide); verification of reservation data; import of the Monitoring sheet once the planner confirms the data is accurate; parsing of the Port Info text; editing of customers and other data in the app; PMTiles zoom detail review.
3. **v2.0:** joint closures on the map; scheduled imports; production shipping model.

**Later / parked** (decided or proposed on 26 October 2026; not MVP)

1. **Excel export of reservations** in the Reservation sheet layout: region blocks, title rows, LRD-LRD pairs with "(additional core)", core assignment, ports, contractor, remark, requestor and request date. It adds a Fiber ID column so re-uploads match exactly, and a header note "Generated from Fiber on <date>. Make changes in the dashboard."
2. **Idea:** the web app holds the reservation Excel and appends or modifies its rows when reservations are made in the dashboard, keeping both in sync.
3. **Reservation uploads while Excel and dashboard are both in use:** compare each row with the dashboard and label it New, Same, Differs, Clash or Missing. The dashboard is never overwritten automatically. Open question: how an upload may "modify" a reservation. Proposal: customer and date through a 'corrected' event chosen by the admin; core differences need release and a new reservation; missing rows only warn. The "Close reservation import" switch stays as an optional one-time admin action.
4. **Open question (count-only reservations):** whether real rows have blank or short core assignments (see the Sample Excel workbook section).
5. **A fuller loss view** (needs measurement data), and a "lowest loss" route option once loss data exists.
6. **Dark theme.**
7. **Per-segment core override** on route reservations (changing the cores per segment).
8. **Sites and data centres view**: a Sites switch in the segment list and a site detail view, plus map layers Services and Data centres (placeholders for DC internals and bandwidth); see `docs/DESIGN.md`, "Later".
9. **Undo of a site master upload** (rollback to a previous upload). The MVP keeps previous uploads for comparison only.
10. ~~Real KMZ import~~ Built: KMZ route shapes are on the map (title `AAAA-BBBB`).
11. **Optional Reservation workbook columns** Loss (dB) and Tested on (append a measurement). The parser reads them when present, but the real sheet has none; agree the names with the planners first.
12. **Proposed, parked (22 Nov 2026, not decided): one-time site master load.** The owner's team owns the site master, so after the first load the dashboard would be the master copy for sites and segments, and Excel would become a bulk tool instead of a repeating feed. Until the owner decides, story 8 stays as written (Excel stays manually updated, uploads repeat, replace-file model). If adopted, it needs:
    - Add site (LRD code, coordinates, region, kind) and Add segment (site A, site B, distance, verified cores, total cores, route, section) in the dashboard, with the same checks and history as the edits.
    - On each Upload tab, a Current data view beside the file preview, with Edit on each row and Download current data (Excel with the upload headers, so a bulk change starts from the dashboard's data).
    - In the preview, Edit on Changed rows and Add site on a row with an unknown site.
    - Verified cores and Total cores columns in the Segments upload (today only `app.load_data` reads them).
    - The site master replace-file model (Missing from the file marks a site inactive) changes to add-and-update only, so a partial file never deactivates sites added in the dashboard.

**Technical Risks**

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Data is uncleaned: free-text requestors, merged cells, region typos, malformed port ranges and bad coordinates in the sample workbook | Bad rows save silently, plot in the wrong place or create wrong reservations | Raw staging with a status per row (Ready, Needs review, Rejected), the same checks in the upload preview; nothing is guessed |
| Five features in about 11 days, built with AI assistance by one person | MVP slips | Fixed cut order, starting with the email digest; build the UI (inventory and reservations) first, then the map, admin upload and email |
| Login slips past the MVP | Reserved-by cannot be trusted; admin upload is open; admin-only approval and release cannot be enforced | Build minimal login right after the approval flow, with a dev-only header standing in for the user until then; if it still slips, protect the Admin page at network level and hold approvals until login lands |
| Real data not yet available; the schema comes from Excel headers and the port data in the mock is not real; Excel stays manually updated after go-live | Matching on site pairs and Port IDs, or loss calculations break on first or later uploads | Upload validation report; test with a real export as soon as one is available; an upload never overwrites reservations made in the dashboard |
| SMTP relay access unconfirmed; the sender address must be registered under the company domain | Email digest slips | In-app Action needed list, approval requests and bell count ship first |
| First use of PostGIS, MapLibre and PMTiles | Map work overruns | Time-box the map; fall back to a plain SVG map of sites and straight segment lines, without a basemap |
| Work laptop installs need an admin password; Docker Desktop is present but WSL has no Linux distro | Setup delays | Group installs into ticket bundles by source (npm, PyPI, Docker, system installers) and use the existing Docker engine |
| The map page now holds the whole segment and route workflow, and the map is time-boxed to one day | The main page slips or the map blocks the workflow | Search and lists reach every segment and route without the map; the SVG fallback keeps the page usable |
