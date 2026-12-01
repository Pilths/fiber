# Fiber Dashboard: User Change Request Brief

Prepared: 26 November 2026. Covers the production branch (`main`, commit b6f032a).
Status: not live yet. `main` holds the code that will go live and is still in development.
Source of truth: the code on `main`. Documents explain intent only where the code is silent.

## 1. Objective

This document defines the business and functional requirements for the Fiber Dashboard, a web
application that becomes the master record for fiber cores and reservations, with Excel and KMZ files
kept as data feeds. It sets the baseline for go-live and handover, covering:

- Visibility of sites, segments, cores and free capacity on a map with route lines, with search by
  customer, segment or core
- Route planning between two sites, with route options
- Core reservation requests with admin approval, release, stale reservation follow-up and an admin
  Action needed view, all with full history
- Calculated loss and Measured loss per core, with warning levels
- Admin data editing with edit history, Excel and KMZ uploads, and KMZ download of a segment
- Sign-in, user roles and account management

## 2. Introduction

**Problem.** The team currently tracks fiber cables, core reservations and loss readings in Excel
workbooks that are updated by hand and shared as files. There is no single, current view of which
cores are free. A reservation can stay on the books long after the customer needs it, and nobody is
reminded to review it. Changes are hard to trace back to the person who made them, and loss readings
are not checked against what each core should show.

**Proposed solution.** The Fiber Dashboard moves this work into one web application for planners and
admins. A planner looks up a route between two sites, sees how many cores are free along it, and
requests cores for a customer. An admin reviews each request before the cores are reserved.
Reservations that have gone three months without review are flagged, so the planner can keep or
release them.

Admins load the existing Excel data into the dashboard and keep it up to date from the same files, with
a preview before any change is saved. Once the first load is done, the dashboard becomes the reference
copy and Excel is used only to feed updates. Every request, approval and data change is recorded
against the user who made it, and no record is deleted.

The intended result is that a planner can find free cores and submit a request in about two minutes,
and that every new reservation after go-live is made in the dashboard.

## 3. Overview

### 3.1 Background

- Currently, reservations are kept in a Reservation workbook (one row per reservation, with region,
  site pair, distance, cores secured, requestor, request date, core assignment and remarks).
- Currently, the list of sites (about 36,000, with coordinates and region) is kept in a separate site
  master workbook owned by another team.
- At present, the workbooks are updated by hand and passed around as files.
- At present, free cores are worked out by hand from "cores secured" minus cores assigned.
- At present, there is no reminder for reservations that are held but no longer needed.
- At present, loss readings are not compared with an expected (calculated) value per core.
- The data is uncleaned: free-text requestors, merged cells, region typos, malformed port ranges and
  bad coordinates appear in the sample files.
- Where the process fails in day-to-day use (lost reservations, double booking, time spent): TBC: which
  incidents or measures does the business want to cite?

### 3.2 Stakeholders

| Role | What they do |
| --- | --- |
| Planner | Finds free cores, plans routes, requests reservations for customers, keeps or asks to release stale reservations, withdraws own pending requests. |
| Admin | Everything a planner does, plus: approves and rejects requests, releases reservations, decides release requests, assigns cores to count-only reservations, edits segments, sites and ports, adds Measured loss tests, uploads Excel files, closes the reservation import, manages user accounts. |
| Field team | Performs physical loss tests. Results are entered by an admin as Measured loss. No account of its own. |
| Site master owner team | Owns the site master workbook that the admin uploads. |
| Data owner | Confirms data rules (for example, two sites have at most one segment). |

### 3.3 Assumptions

- Users work on desktop computers inside the company network. No mobile or tablet use.
- Up to 50 people use the dashboard at the same time.
- Planner and admin are the only roles.
- Several admins exist.
- Excel files keep their current column headers.
- After the first import, the dashboard is the master record; Excel uploads are a feed.
- Dates and the 3-month stale rule use Malaysia time (Asia/Kuala_Lumpur).
- No data leaves the company network: the map and fonts are served by the dashboard itself.
- Real data has not yet been loaded. TBC: confirm the real Reservation workbook loads cleanly.

## 4. Project Details

**Objectives**

- A planner submits a reservation request in 2 minutes or less.
- Every reservation older than 3 months shows as Stale until it is kept or released.
- Every new reservation after go-live is made in the dashboard, not in Excel.
- Measured loss readings exist for at least 80% of segments (target set; no screen measures it yet).

**Drivers**

- Free cores must be visible without opening Excel.
- Reservations must be traceable to a person and never lost.
- Core capacity must not be double booked.

**Current issues and limitations**

- Manual Excel updates, no single master record.
- No approval step and no audit trail.
- No reminder for stale reservations.
- No per-core loss comparison.

**Desired state**

- One dashboard as the master record, with full history.
- Requests approved by an admin before cores are reserved.
- Stale reservations flagged in the dashboard.
- Calculated loss and Measured loss shown side by side for each core.

## 5. Scope of Delivery

**In scope** (usable on the production branch, screen exists):

- Sign-in, forced password change, sign-out
- Users screen (admin): create, reset password, deactivate and activate accounts
- Inventory page: map, map filters, Site A to B route planner, segment diagram, Cores table, core details
- Header search: customer, segment, core
- Customer view on the map
- Reserve box: request cores along a route
- My reservations: own requests, chips, Action needed list; admins also see an Action needed list for
  all planners
- Approvals (admin): approve, reject, release, decline release requests
- Withdraw, Keep, Release request, Release
- Assign cores to count-only reservations (admin)
- Admin edits: segment details, fiber cut and restore, site details, ports (single core and Paste ports),
  with the edit history shown in each edit box
- Add a Measured loss test (admin)
- Calculated loss and Measured loss per core with warning levels
- Upload tab (admin): Sites (Excel), Segments (Excel), KMZ, Reservations (Excel), Close reservation import
- KMZ route lines: the Import KMZ box assigns each line in a KMZ file to a segment, and the map draws it
- KMZ map elements: folders of points, lines and areas attached to a segment, site or cluster; shown,
  hidden, recoloured and moved from Edit segment and Edit site, with Add from KMZ
- Download KMZ of the selected segment

**Out of scope** (future work):

- Renaming a cluster and changing its member sites (exists behind the screens, no screen)
- Correction of customer or planned date on an approved reservation (exists behind the screens, no screen)
- Measured loss coverage figure (exists behind the screens, no screen)
- Email to admins on new requests
- Daily stale-reservation email digest and its scheduler
- Excel export of reservations
- Command-line data loaders (no screen)
- Changing the number of cores per segment within one route reservation
- Sites and data centres view (site detail, racks)
- Undo of a site master upload
- One-time site master load with dashboard editing afterwards (proposed, not decided)
- Import of the Monitoring sheet
- Reading the free-text Port Info column
- Fuller loss view and a "lowest loss" route option
- Dark theme
- Enterprise single sign-on
- Joint closures on the map

## 6. Requirements

### 6.1 General requirements

- GR-01 Every write is recorded with the user who made it and the time.
- GR-02 Nothing is deleted. Reservations, their events, measurements and data edits are kept as history.
  Accounts are deactivated, never deleted.
- GR-03 Reservations are never edited in place. Every change is a new event.
- GR-04 After the first import, the dashboard is the master record and Excel is a feed.
- GR-05 A field edited in the dashboard is protected: later uploads do not overwrite it.
- GR-06 The user's free-text note on an edit or event is called Remarks. Remarks are optional everywhere.
  A blank remark is stored as empty and shown as nothing.
- GR-07 Status is never shown by colour alone. A symbol, pattern or word is always present.
- GR-08 Dates and the stale rule use Asia/Kuala_Lumpur time.
- GR-09 Only an admin can approve, reject or release a reservation.
- GR-10 Nobody, planner or admin, can book more cores on a segment than its Free figure.

### 6.2 Functional requirements

#### 6.2.1 Sign-in and users

- FR-001 MUST: A user signs in with a username and password. There is no self sign-up.
- FR-002 MUST: A new account and a reset password force a password change at the next sign-in.
- FR-003 MUST: An admin creates accounts with the role planner or admin. The temporary password is shown once.
- FR-004 MUST: An admin resets a user's password.
- FR-005 MUST: An admin deactivates and activates accounts. A deactivated user cannot sign in; their
  name stays in history.
- FR-006 MUST: Repeated failed sign-ins for one username are slowed down.
- FR-007 MUST: Planners never see admin screens (Approvals, Upload, Users).

#### 6.2.2 Inventory and search

- FR-008 MUST: A segment joins two sites. Two sites have at most one segment.
- FR-009 MUST: A segment shows one core per verified core (Core verification count). Total cores is
  shown as information only.
- FR-010 MUST: A segment with no verified core count shows "Not verified" and cannot be booked.
- FR-011 MUST: Core statuses are Available, Requested, Reserved and In service.
- FR-012 MUST: Free = Available cores minus the remaining unassigned cores of active count-only
  reservations on the segment. A cut segment or a not verified segment has 0 free.
- FR-013 MUST: Header search finds customers, segments (typed as "A-B" in either order) and cores.
- FR-014 MUST: Picking a customer highlights all its segments on the map with the cores it uses, with
  an optional picker for one request.
- FR-015 MUST: Every segment and route can be reached through search and lists without the map.
- FR-016 MUST: The selected segment or route is kept in the page link, so it can be shared.

#### 6.2.3 Route planning

- FR-017 MUST: The planner enters Site A, Site B and cores needed per segment. Any site with
  segments can route to any other.
- FR-018 MUST: The planner chooses Shortest distance or Most free cores.
- FR-019 MUST: Up to 5 route options are shown, each with its segments, total km, Calculated loss and
  the lowest free count on its path.
- FR-020 MUST: An option with too few free cores, or with a segment not verified, is marked with a red
  pill and warning symbol, sorts last, and cannot be reserved.
- FR-021 MUST: The best option is tagged "Best match".
- FR-022 MUST: Cut segments are not used for routes.

#### 6.2.4 Reservation requests

- FR-023 MUST: Reserving starts from "Reserve on this route" after a route search. A one-segment
  reservation is a route between that segment's two sites.
- FR-024 MUST: In the Reserve box the planner sets cores needed per segment and ticks exactly that
  many Available cores on every segment of the route.
- FR-025 MUST: Customer is required. Planned date and SRF ID are optional.
- FR-026 MUST: The customer is picked from the customer list. Adding a new customer warns about
  similar existing names, and the admin sees a new-customer flag on the request.
- FR-027 MUST: Closing the box with cores ticked asks the planner to confirm discarding them.
- FR-028 MUST: A submitted request holds its cores as Requested. Nothing is reserved until an admin approves.
- FR-029 MUST: If two planners pick the same core, the first request wins. The second is told which
  cores are taken.
- FR-030 MUST: A route reservation is one request across all its segments.
- FR-031 MUST: After submit, a "Request #N sent" message shows and the new row is highlighted.

#### 6.2.5 Approval, rejection and withdrawal

- FR-032 MUST: The Approvals tab lists pending requests and release requests, oldest first, with a
  waiting count on the tab.
- FR-033 MUST: An admin approves a pending request as a whole. Its cores become Reserved.
- FR-034 MUST: An admin rejects a pending request as a whole, with optional Remarks the planner can
  see. Its cores become Available.
- FR-035 MUST: A planner withdraws their own pending request. Its cores become Available at once.
- FR-036 MUST: Pending requests never expire.

#### 6.2.6 Stale reservations and Keep

- FR-037 MUST: An approved reservation is Stale when it has had no approval or keep for over 3 months
  and no release is waiting. An imported reservation with no date counts from its import date.
- FR-038 MUST: Stale reservations show in the Stale chip, the Action needed list and a count badge on
  the My reservations tab, and as "Stale" in the Cores table.
- FR-039 MUST: Keep is offered only on a stale reservation. Keep restarts the 3-month clock and is
  saved as an event.
- FR-040 MUST: The planner who made it, or an admin, can keep a reservation.

#### 6.2.7 Release and release request

- FR-041 MUST: A planner requests release of chosen cores of their own approved reservation, with
  optional Remarks. The cores stay Reserved until an admin decides.
- FR-042 MUST: Only one release request can wait at a time on a reservation.
- FR-043 MUST: An admin releases chosen cores of any approved reservation directly. An admin never
  sends a release request.
- FR-044 MUST: An admin declines a release request with optional Remarks the planner can see.
- FR-045 MUST: Release frees only the chosen cores. The reservation, its cores and its history stay.
  Releasing all cores ends the reservation.
- FR-046 MUST: Releasing a count-only reservation also ends its remaining unassigned count.

#### 6.2.8 Count-only reservations and core assignment

- FR-047 MUST: A reservation row from Excel imports as a count-only reservation: a number of cores
  held on a segment, with no specific cores named.
- FR-048 MUST: Count-only reservations show as an "Unassigned" group in the Cores table and lower Free.
- FR-049 MUST: An admin assigns specific Available cores to an approved count-only reservation, up to
  the number still unassigned. Each assignment is saved as an event.
- FR-050 MUST: Cores are never corrected or swapped. Wrong cores mean release and a new request.

#### 6.2.9 My reservations

- FR-051 MUST: A planner sees only their own reservations, with chips All, Action needed, Pending and Stale.
- FR-052 MUST: The Action needed list shows stale reservations, release requests waiting, and
  reservations on a cut segment.
- FR-053 MUST: Each reservation shows its age in days and only the actions the viewer is allowed to take.
- FR-054 MUST: An admin also sees an Action needed list covering every planner's reservations, with the
  same actions.

#### 6.2.10 Admin data editing

- FR-055 MUST: An admin edits a segment: distance, sites, verified core count, Total cores, with
  optional Remarks. "Use total cores" copies Total cores into the verified count.
- FR-056 MUST: Raising the verified count adds cores. Lowering it is refused if it leaves too few
  Available cores for count-only reservations.
- FR-057 MUST: An admin marks a segment cut and restores it. Reservations on a cut segment go to the
  Action needed list.
- FR-058 MUST: An admin edits a site's name and coordinates. A site name cannot contain "-".
- FR-059 MUST: An admin sets the ports of one core with a picker. Labels have two shapes only,
  FDF1-MOD2-T3-P5 or ODF1-P5, and are unique per site.
- FR-060 MUST: An admin pastes a port column for the site A and/or site B end ("Paste ports"). A
  preview marks each core New, Replaces, Unchanged or Problem, and Apply saves all non-problem rows.
- FR-061 MUST: Every edit is kept as history and protects that field from later uploads.
- FR-062 MUST: Edit segment and Edit site show the latest edits to that record: field, old and new
  value, who and when.

#### 6.2.11 Loss

- FR-063 MUST: Each core shows Calculated loss and, when tested, Measured loss.
- FR-064 MUST: An admin adds a Measured loss test to a core: dB, test date, test type, field team.
  Tests are added to history, never overwritten. The latest is shown.
- FR-065 MUST: Loss shows in core details and in the Reserve box list, never on the map or the
  segment diagram.

#### 6.2.12 Data uploads

- FR-066 MUST: Every upload shows a preview first. Nothing is saved until the admin confirms.
- FR-067 MUST: Every row is kept as uploaded, with its sheet name and row number, and gets a status:
  Ready, Needs review or Rejected, with a reason.
- FR-068 MUST: No value is guessed to make a row pass. A row that cannot be read goes to Needs review.
- FR-069 MUST: Sites upload: one Sites sheet, found by its headers. The preview shows Added, Changed,
  Missing from the file and Problem. A missing site is marked inactive, never deleted; a site still
  in use stays active with a warning.
- FR-070 MUST: Sites upload is blocked when the sheet is empty, headers are missing, keys repeat, or it
  has 10% or more fewer rows than the dashboard (the admin can override with a confirmation).
- FR-071 MUST: Sites upload marks a region it cannot map, or coordinates outside the Southeast Asia
  area, as Needs review.
- FR-072 MUST: Segments upload: Link (two site names) and Distance, optional Site A, Route, Section,
  Verified cores and Total cores. It creates and updates segments between known sites and never deletes.
- FR-073 MUST: Segments upload marks a row with an unknown site, or with Verified cores above Total
  cores, as Needs review. A blank cell never clears a value.
- FR-074 MUST: Reservations upload imports each reservation row as a count-only reservation. A row
  with no customer is Rejected. A row with no date imports with a warning.
- FR-075 MUST: An upload never changes an existing reservation.
- FR-076 MUST: An admin can close the reservation import once, with optional Remarks. After that,
  reservation rows are ignored with a warning, and new reservations are made only in the dashboard.
  It cannot be reopened.
- FR-077 MUST: Each upload is logged with who, when and what changed.

#### 6.2.13 KMZ route lines and map elements

- FR-078 MUST: An admin uploads a KMZ file from the Upload tab and picks which of its folders to read. A
  file larger than 50 MB unpacked is refused. Nothing is saved until the admin applies.
- FR-079 MUST: In the Import KMZ box, each line in the chosen folders is listed with a suggested
  segment. The suggestion comes from the line's title (two site names, either order), or from where its
  two ends lie when the admin asks. The admin confirms, changes or leaves out each line.
- FR-080 MUST: An applied line is stored as drawn on the segment the admin chose. A segment may have
  several lines. The map draws a segment's KMZ line in place of the straight line between its sites.
- FR-081 MUST: A KMZ upload never creates or deletes a segment, and never changes its distance, cores or
  route type.
- FR-082 MUST: Other folders become map elements (points, lines and areas). Each folder is suggested a
  target from its name: a segment, a site or a cluster. A folder whose name matches none is Needs review
  and is skipped unless the admin picks a target.
- FR-083 MUST: Attaching a folder to a new cluster name creates the cluster. Its members are the active
  sites inside the folder's areas.
- FR-084 MUST: Edit segment and Edit site list the map elements attached to that record. The admin can
  show or hide a folder, switch its colours between the theme and the KMZ file's own, move it to another
  segment, site or cluster, and add folders from a KMZ file (Add from KMZ). Changes save at once.
- FR-085 MUST: Map elements are never deleted, only hidden. Every change is kept as history.
- FR-086 MUST: Any user can download the selected segment as a KMZ file for Google Earth: its line as
  drawn on the map and its two sites.

### 6.3 UI / UX requirements

- Desktop only, minimum width 1200 pixels.
- Light theme only.
- Accessibility level WCAG 2.1 AA: readable text size and contrast, keyboard use.
- Top tabs: Inventory and My reservations for everyone; Approvals (with waiting count) and Upload for
  admins. Users is in the account menu (top right), admin only.
- Inventory layout: map on the left (two thirds of the width), Site A to B panel beside it with the map
  filters at its foot (Region filter, route types, trunk routes, site kinds), the segment diagram
  below, a row with "Reserve on this route" and "Edit segment", then the Cores table.
- Map: each segment is a line with a chip showing its free-core number. Line pattern shows route type
  (Trunk, Metro, DC-DC, DC-TOC). Site shapes show kind (data centre, TOC, trunk site). Crowded sites
  merge into a count badge.
- Cores table: one row per core, grouped by status with counts in the group headings. Clicking a row
  opens core details.
- Header search with results grouped as Customers, Segments, Cores.
- Reserving opens as a box over the Inventory page.
- Visible status text is short words, never sentences.
- No helper text under titles or controls.

### 6.4 Domain-specific requirements

**Calculated loss vs Measured loss**

- Loss belongs to a core, not to the whole cable.
- Calculated loss comes from the segment's distance with a fixed formula agreed with the owner
  (distance, splices every 4 km, 2 connectors per segment). Example: 32.5 km gives 9.94 dB. A route
  adds up its segments.
- A segment with no distance has no Calculated loss and shows none, never 0 dB.
- Measured loss comes from a physical field test, kept with its test type, date and field team.
- Always label values "Calculated loss" or "Measured loss", never just "Loss".
- An older measurement with no core recorded shows as "core not recorded".

**Warning bands** (deviation of measured from calculated, in percent)

| Deviation | Level | Shown as |
| --- | --- | --- |
| 0 to 3%, or measured below calculated | Normal | circle, green |
| 3 to 7% | Warning | triangle, amber |
| 7 to 10% | High | diamond, red |
| Above 10% | Off-scale | cross, red |

Thresholds are fixed. TBC: should they be editable later?

**Route type** is never entered or uploaded. It comes from the kinds of the two end sites: both data
centres = DC-DC; data centre and TOC = DC-TOC; data centre and any other = Metro; otherwise Trunk.

**Core verification** sets how many cores a segment shows. Total cores is information only.

**Fiber cut** is a state of the whole segment, not of a core. A cut segment has 0 free and is not routed.

### 6.5 Project status

Ready to go live on the production branch (not live yet):

- All in-scope features in section 5.

Still open before go-live:

- Load and check the real Excel and KMZ data (the gate to go live).
- Timed planner test and a manual check at the supported screen widths.

Future work: everything under Out of scope in section 5.

### 6.6 Open questions

| Question | Suggested owner | TBC date |
| --- | --- | --- |
| Should an admin be blocked from approving their own request when other admins exist? | Business owner | TBC |
| Is email (new request alerts, daily stale digest) required for go-live? Is SMTP access available? | Business owner, IT | TBC |
| Is a screen needed to rename clusters and change their member sites? | Business owner | TBC |
| Is a correction screen (customer, planned date) needed? | Business owner | TBC |
| Is a Measured loss coverage screen needed to track the 80% target? | Business owner | TBC |
| Do real reservation rows have blank or short core assignments? | Data owner | TBC |
| Should the site master move to a one-time load with dashboard editing afterwards? | Site master owner team | TBC |
| Should loss warning thresholds be editable? | Business owner | TBC |
| The PRD says upload conflicts appear in Action needed; the code lists stale, release waiting and fiber cut only. Is this needed? | Business owner | TBC |
| Data retention and compliance rules | IT | TBC |
| Where the current Excel process fails in practice (for section 3.1) | Business owner | TBC |

## 7. System Overview (High Level)

**Users.** Planners and admins, signing in with their own accounts from office desktop browsers.

**Main functions.**

- Inventory and map: sites, segments, cores, ports, free cores
- Route planning between sites
- Reservations: request, approve, reject, withdraw, keep, release
- Loss per core
- Admin editing and Excel uploads
- User management

**What it connects to.**

- Excel files, uploaded by an admin through the Upload tab: Sites, Segments, Reservations.
- No email connection in this release.
- No connection to outside map or font services: the map is served by the dashboard itself.

**Where data is kept.** One central database holds sites, segments, cores, ports, customers,
reservations and their full event history, loss measurements, data edit history, uploaded rows and the
upload log. Nothing is deleted.

## 8. Risks and Issues

| Risk or issue | Suggested response |
| --- | --- |
| An admin can approve their own request, even when other admins exist. This weakens the four-eyes check. | Decide the rule (open question). If needed, block self-approval when another active admin exists. Until then, review approvals in the history. |
| Real data has not been loaded. Matching, counts and loss may fail on the first real file. | Load the real Excel before go-live; resolve Needs review rows; nothing is guessed. |
| No email. Admins and planners must open the dashboard to see new requests and stale reservations. | Communicate this at go-live. Decide on SMTP access (open question). |
| Excel stays in use alongside the dashboard; reservations may still be made in Excel. | Close the reservation import after the first load so new reservations go only through the dashboard. |
| Uncleaned source data (typos, merged cells, bad coordinates). | Upload preview with Needs review and Rejected rows; admin fixes in the dashboard or in Excel. |
| KMZ line and folder titles may not match the site names in the dashboard, so few lines get a suggested segment. | Use the location suggestion in the Import KMZ box; check the real KMZ files before go-live; agree a title format (two site names) with the team that draws them. |
| Clusters can be created from a KMZ upload but cannot be renamed or have their members changed on screen. | Decide if a screen is needed (open question). Until then, attach folders to the right cluster name at upload. |
| Correction has no screen. A wrong customer or date on an approved reservation cannot be fixed by users. | Decide if a screen is needed (open question). |
| Handover: one developer built the system. | Use this brief, the PRD, the design document and the decisions log in CLAUDE.md as the starting point. |

## 9. Expectations and Conclusion

The production branch delivers a working dashboard for core inventory, route planning, reservations
with approval, loss per core, admin editing, Excel uploads, and KMZ route lines and map elements.
Before go-live, the real Excel and KMZ data must be loaded and checked, and the owner should decide on
self-approval and email. The open questions in section 6.6 set the next changes.

## Appendix A. Flowchart context

### A1. Reservation request through a route

- Actors: Planner.
- Steps:
  1. Planner enters Site A, Site B, cores needed per segment, and Shortest distance or Most free cores.
  2. System shows up to 5 route options.
  3. Decision: does the chosen option have enough free cores on every segment, all verified?
     - No: option is marked and cannot be reserved. Planner picks another option or changes the input.
     - Yes: planner presses "Reserve on this route".
  4. Planner sets cores needed per segment and ticks that many Available cores on each segment.
  5. Planner picks a customer (or adds one; similar names are warned), and optionally a planned date and SRF ID.
  6. Decision: closing the box with cores ticked? Confirm discard: Discard ends here; Keep editing returns.
  7. Planner presses "Reserve N cores".
  8. Decision: are all ticked cores still free?
     - No: request refused; planner sees taken cores and picks again (back to step 4).
     - Yes: request saved, cores become Requested.
- End states: request Pending (cores Requested); or no request.

### A2. Approval and rejection

- Actors: Admin, Planner.
- Steps:
  1. Admin opens Approvals (pending list, oldest first).
  2. Decision: approve or reject?
     - Approve: all cores of the request become Reserved; reservation is Approved; 3-month clock starts.
     - Reject: optional Remarks; cores become Available; planner sees the rejection and Remarks.
- End states: Approved; or Rejected.

### A3. Withdraw

- Actors: Planner (own request only).
- Steps:
  1. Planner opens My reservations and picks a Pending request.
  2. Planner withdraws it.
- Decision: is it still Pending? Yes: withdrawn. No: refused.
- End states: Withdrawn, cores Available.

### A4. Stale reservation and Keep

- Actors: System, Planner, Admin.
- Steps:
  1. System marks an Approved reservation Stale when it has had no approval or keep for over 3 months
     and no release is waiting.
  2. Stale reservation shows in Action needed, the Stale chip and the tab badge.
  3. Decision: planner (or admin) chooses Keep or Release request (admin: Release).
     - Keep: event saved, 3-month clock restarts, Stale cleared.
     - Release request: see A5.
     - Release (admin): see A5.
- End states: Approved and not stale; or release path.

### A5. Release request and release

- Actors: Planner, Admin.
- Planner path:
  1. Planner picks cores of their own Approved reservation and sends a release request with optional Remarks.
  2. Decision: is another release request already waiting? Yes: refused. No: request waits in Approvals.
  3. Cores stay Reserved.
  4. Decision (admin): release or decline?
     - Release: chosen cores become Available.
     - Decline: optional Remarks shown to the planner; cores stay Reserved.
- Admin path:
  1. Admin picks cores of any Approved reservation and releases them directly.
- Decision: all cores released? Yes: reservation ends. No: rest stays Reserved.
- End states: partly released; fully released (ended); or release declined.

### A6. Admin core assignment for count-only reservations

- Actors: Admin.
- Steps:
  1. Count-only reservation shows as an Unassigned row in the Cores table.
  2. Admin opens it and picks Available cores.
  3. Decision: approved reservation, and number picked not above the remaining unassigned count?
     - No: refused.
     - Yes: cores become Reserved for it; remaining unassigned count drops.
- End states: partly assigned; fully assigned.

### A7. Closing the reservation import

- Actors: Admin.
- Steps:
  1. Admin opens Upload, Reservations (Excel), and closes the reservation import with optional Remarks.
  2. Decision: already closed? Yes: shows who closed it and when. No: closed now.
- End states: import closed for good. Later reservation rows in uploads are ignored with a warning.

### A8. Data uploads (Sites, Segments, Reservations)

- Actors: Admin.
- Steps:
  1. Admin picks the upload kind and the Excel file.
  2. System reads the file and keeps every row as uploaded.
  3. Decision: whole-file check passes (Sites: headers, duplicates, row-count drop)?
     - No: that upload is blocked with a message (row-count drop can be overridden).
     - Yes: preview shows each row as Ready, Needs review or Rejected, grouped by change.
  4. Decision: admin applies or discards.
     - Discard: nothing saved.
     - Apply: Ready rows are saved; dashboard-edited fields are kept; changes logged.
  5. Reservations only: decision: import closed? Yes: reservation rows ignored with a warning.
     No: each row becomes a count-only reservation, unless free cores are short or the customer is blank.
- End states: applied; discarded; blocked.

### A9. Admin segment edit and fiber cut

- Actors: Admin.
- Steps:
  1. Admin opens Edit segment and changes fields, with optional Remarks.
  2. Decision: lowering the verified count leaves too few cores for count-only reservations? Yes: refused.
  3. Decision: marked cut? Yes: segment Free becomes 0, it is left out of routes, its reservations go to
     Action needed. Restore reverses it.
- End states: segment updated, change kept as history and protected from uploads.

### A10. Ports and Measured loss

- Actors: Admin.
- Ports: admin sets one core's ports with the picker, or pastes a column with Paste ports. Decision per
  row: valid and unique label? Yes: saved. No: Problem, not saved.
- Measured loss: admin adds a test (dB, date, type, field team) on a core. Saved to history; latest shown
  with its warning level.

### A11. User accounts

- Actors: Admin, User.
- Steps:
  1. Admin creates an account (planner or admin). A temporary password is shown once.
  2. User signs in and must change the password.
  3. Admin can reset a password (forces a change again), deactivate or activate.
- End states: active user; deactivated user (cannot sign in, history kept).

## Appendix B. Glossary

| Term | Meaning |
| --- | --- |
| Site | Any place a segment ends: a site, a building, or equipment in it. One name, no "-". |
| Segment | A connection between two sites. Two sites have at most one segment. |
| Route | A label for a group of segments, for display. Routing runs over segments. |
| Core | One fibre in a segment's cable. |
| Core verification | The check that sets how many cores a segment shows (Verified cores). |
| Total cores | Cores in the cable. Information only. |
| Free | Cores that can be booked now: Available minus remaining unassigned holds. 0 when cut or not verified. |
| Health | Display state of Free: free, full, cut, not verified. |
| Count-only reservation | A reservation that holds a number of cores without naming them (from Excel). |
| Stale | An approved reservation with no approval or keep for over 3 months. |
| Calculated loss | Expected loss of a core from its segment's distance. |
| Measured loss | Loss from a physical field test. |
| Remarks | The user's optional free-text note on an edit or event. |
| Needs review | An upload row the admin must look at. |

## Appendix C. Decisions log

Dated owner decisions are listed in `CLAUDE.md` (Domain rules and UI rules) and in `docs/DESIGN.md`
section 5. Examples: Remarks optional everywhere (19 Nov 2026), port label shapes (12 Nov 2026), no
circuit ID on cores (11 Nov 2026).
