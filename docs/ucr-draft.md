# User Change Request: Fiber Dashboard

| | |
| --- | --- |
| Document | User Change Request: Fiber Dashboard |
| Version | 0.1 |
| Prepared by | [name] |
| Sponsor | [name] |
| Date | [date] |

**Change Record**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | [date] | [name] | First draft |
| [version] | [date] | [name] | [change] |

**Approved By**

| Name | Role | Signature | Date |
| --- | --- | --- | --- |
| [name] | Project Sponsor | [signature] | [date] |
| [name] | Business Owner | [signature] | [date] |
| [name] | IT | [signature] | [date] |

## 1. Objective

This document defines the business and functional requirements for
the Fiber Dashboard, a web application that becomes the master record
for fibre cores and reservations, with Excel and KMZ files kept as data
feeds. It sets the baseline for go-live and handover, covering:

- Visibility of sites, segments, cores and free capacity on a map with
  route lines, with search by customer, segment or core
- Route planning between two sites, with route options
- Core reservation requests with admin approval, release, stale
  reservation follow-up and an admin Action needed view, all with full
  history
- Calculated loss and Measured loss per core, with warning levels
- Admin data editing with edit history, Excel and KMZ uploads, and KMZ
  download of a segment
- Sign-in, user roles and account management

## 2. Introduction

This requirement is raised by [requesting team] to replace the manual
Excel process used to track fibre cores and reservations.

Fibre records, core reservations and loss readings are currently kept
in Excel workbooks that are updated by hand and passed around as files.
Planners cannot quickly see which cores are free, reservations stay
held long after they are needed, and there is no approval step or
record of who made a change. Loss readings are also not compared
against the expected value, so problem links are hard to spot.

The Fiber Dashboard is proposed as a single web application to manage
this in one place. Planners search for free cores between two sites and
send a reservation request, which an admin approves or rejects.
Reservations older than three months are flagged for the planner to
keep or release, and every action is recorded with who did it and
when. Admins load the existing Excel data through an upload screen,
after which the dashboard becomes the master record.

Project Sponsor: [name, title]

## 3. Overview

### 3.1 Background

- Currently, reservations are kept in a Reservation workbook, one row per reservation, with region, site
  pair, distance, cores secured, requestor, request date, core assignment and remarks.
- Currently, the list of sites (about 36,000, with coordinates and region) is kept in a separate site
  master workbook owned by another team.
- Currently, route drawings are kept in separate KMZ files opened in Google Earth, apart from the
  inventory.
- At present, the workbooks are updated by hand and passed around as files.
- At present, free cores are worked out by hand from cores secured minus cores assigned.
- At present, there is no reminder for reservations that are held but no longer needed.
- At present, loss readings are not compared with the expected value for each core.
- At present, the source data has free-text requestors, merged cells, region typos, malformed port
  ranges and bad coordinates.
- [Examples of where the current process has failed: lost reservations, double booking, time spent.]

### 3.2 Stakeholders

| Role | Responsibility |
| --- | --- |
| Project Sponsor | Owns the request and approves scope and go-live. [name] |
| Business Owner | Decides the open questions and accepts the delivery. [name] |
| Planner | Finds free cores, plans routes, requests reservations for customers, keeps or asks to release old reservations, withdraws own pending requests. |
| Admin | Everything a planner does, plus: approves and rejects requests, releases reservations, decides release requests, assigns cores to count-only reservations, edits segments, sites and ports, adds Measured loss tests, uploads Excel and KMZ files, manages map elements, manages user accounts. |
| Field team | Carries out physical loss tests. An admin enters the results as Measured loss. No account of its own. |
| Site master owner team | Owns the site master workbook that the admin uploads. |
| Data owner | Confirms data rules, for example that two sites have at most one segment. |
| IT Security | Confirms sign-in and account rules for go-live. |

### 3.3 Assumptions

- Users work on desktop computers inside the company network. No mobile or tablet use.
- Up to 50 people use the dashboard at the same time.
- Planner and admin are the only roles, and there is more than one admin.
- Excel files keep their current column headers.
- KMZ line titles name the two sites of a segment, for example "SITE A-SITE B".
- After the first import, the dashboard is the master record. Excel and KMZ uploads are data feeds.
- Dates and the 3-month stale rule use Malaysia time (Asia/Kuala_Lumpur).
- The map does not depend on any outside map service.
- Real data has not yet been loaded. [Confirm the real Reservation workbook and KMZ files load cleanly.]

## 4. Project Details

**Objective:**

- A planner finds free cores and submits a reservation request in 2
  minutes or less
- Every reservation held over 3 months is flagged until it is kept or
  released
- Every new reservation after go-live is made in the dashboard, not in
  Excel
- Every reservation, core and data change is traceable to a person and
  time

**Drivers:**

- Free cores are not visible without opening and working through Excel
- Cores stay reserved after they are no longer needed
- No approval step or audit trail for reservations and data changes
- Risk of double booking the same cores
- Route information sits in separate KMZ files, apart from the inventory

**Current Issues / Limitations:**

- Excel workbooks updated by hand and passed around as files
- Free cores worked out by hand from cores secured minus cores assigned
- No reminder for old reservations
- No comparison of Measured loss against Calculated loss per core
- Source data has typos, merged cells and bad coordinates

**Desired State / Ambition:**

- One dashboard as the master record, with Excel and KMZ as data feeds
- Route lines and segments shown together on one map
- Reservations approved by an admin before cores are held
- Stale reservations flagged automatically
- Calculated loss and Measured loss shown side by side for each core
- Full history kept, nothing deleted

## 5. Scope

| In Scope | Out of Scope |
| --- | --- |
| Sign-in, forced and voluntary password change, sign-out | Enterprise single sign-on |
| User accounts (admin): create, reset password, deactivate, activate | Email to admins on new requests |
| Inventory page: map, map filters, Site A to B route planner, segment diagram, Cores table, core details | Daily email digest of stale reservations |
| Header search by customer, segment or core; customer view on the map | Correction of customer or planned date on an approved reservation |
| Reserve box: request cores along a route | Changing the number of cores per segment within one route reservation |
| Approvals (admin): approve, reject, release, decline release requests | Measured loss coverage figure |
| Withdraw, Keep, release request, Release | Fuller loss view and a "lowest loss" route option |
| Assign cores to count-only reservations (admin) | Excel export of reservations |
| My reservations with chips; admin Action needed view for all planners | Sites and data centres view (site detail, racks) |
| Admin editing of segments and sites, including Region, fiber cut and restore | Undo of a site master upload |
| Ports for one core and Paste ports for a segment end | One-time site master load with dashboard editing afterwards |
| Calculated loss and Measured loss per core, with warning levels; add a Measured loss test | Import of the Monitoring sheet |
| Excel uploads: Sites, Segments, Reservations; Close reservation import | Reading the free-text Port Info column |
| KMZ import: route lines assigned to segments and drawn on the map | Joint closures on the map |
| Map elements from KMZ attached to a segment or site: show, hide, recolour, move, Add from KMZ | Dark theme |
| Download KMZ of the selected segment | Mobile and tablet use |
| Visible history: reservation history, core history, edit history, Measured loss tests | |

## 6. Requirements

### 6.1 General requirements

**Priority definitions**

| Priority | Meaning |
| --- | --- |
| MUST | Required for go-live. The delivery is not accepted without it. |
| GOOD | Expected soon after go-live. Go-live can proceed without it. |
| NICE | Useful later. Delivered only if time allows. |

All functional requirements in section 6.2 are MUST.

**General rules**

- GR-01 Every change is recorded with the user who made it and the time.
- GR-02 Nothing is deleted. Reservations, their events, measurements and data edits are kept as
  history. Accounts are deactivated, never deleted.
- GR-03 A reservation is never edited in place. Every change to it is a new event.
- GR-04 After the first import, the dashboard is the master record. Excel and KMZ files are data feeds.
- GR-05 A field edited in the dashboard is protected: later uploads do not overwrite it.
- GR-06 The user's free-text note on an edit or event is called Remarks. Remarks are optional everywhere.
- GR-07 Status is never shown by colour alone. A symbol, pattern or word is always present.
- GR-08 Only an admin can approve, reject or release a reservation.
- GR-09 Nobody, planner or admin, can book more cores on a segment than its Free figure (Free to reserve).

### 6.2 Functional requirements

#### 6.2.1 Sign-in and accounts

- FR-001 MUST: A user signs in with a username and password. There is no self sign-up.
- FR-002 MUST: A new account or a reset password must be changed at the next sign-in. Any user can also
  change their own password from the account menu.
- FR-003 MUST: An admin creates accounts with the role planner or admin. The temporary password is
  shown once.
- FR-004 MUST: An admin resets passwords, and deactivates and activates accounts. A deactivated user
  cannot sign in, and their name stays in history.
- FR-005 MUST: Repeated failed sign-ins for one username are slowed down.
- FR-006 MUST: Planners never see admin screens (Approvals, Upload, Users).

#### 6.2.2 Inventory, map and search

- FR-007 MUST: A segment joins two sites. Two sites have at most one segment.
- FR-008 MUST: A segment shows one core per verified core. A segment with no verified core count shows
  "Not verified" and cannot be booked.
- FR-009 MUST: Core statuses are Available, Requested, Reserved and In service.
- FR-010 MUST: The map shows each segment as a line with its Free number. A segment with a
  route line is drawn along it; otherwise as a straight line between its sites.
- FR-011 MUST: Header search finds customers, segments (typed as "A-B" in either order) and cores.
  Picking a customer highlights all its segments on the map.
- FR-012 MUST: The selected segment or route is kept in the page link, so it can be shared.

#### 6.2.3 Route planning

- FR-013 MUST: The planner enters Site A, Site B and cores needed per segment, and chooses Shortest
  distance or Most free cores.
- FR-014 MUST: Up to 5 route options are shown, each with its segments, total km, Calculated loss and
  the lowest Free on its path. The best option is tagged "Best match".
- FR-015 MUST: An option with too few free cores, or with a segment not verified, is marked, sorts last
  and cannot be reserved.
- FR-016 MUST: Cut segments are not used for routes.

#### 6.2.4 Reservation requests

- FR-017 MUST: Reserving starts from "Reserve on this route". The planner sets cores needed per segment
  and ticks exactly that many Available cores on every segment of the route.
- FR-018 MUST: Customer is required. Planned date and SRF ID are optional. Adding a new customer warns
  about similar existing names.
- FR-019 MUST: A submitted request holds its cores as Requested. Nothing is reserved until an admin
  approves.
- FR-020 MUST: If two planners pick the same core, the first request wins. The second is told which
  cores are taken.
- FR-021 MUST: A route reservation is one request across all its segments.

#### 6.2.5 Approval, rejection and withdrawal

- FR-022 MUST: The Approvals tab lists pending requests and release requests, oldest first, with a
  waiting count on the tab.
- FR-023 MUST: An admin approves or rejects a pending request as a whole. Approved cores become
  Reserved; rejected cores become Available.
- FR-024 MUST: A planner withdraws their own pending request. Its cores become Available at once.
- FR-025 MUST: Pending requests never expire.

#### 6.2.6 Stale reservations and Keep

- FR-026 MUST: An approved reservation is Stale when it has had no approval or keep for over 3 months
  and no release is waiting.
- FR-027 MUST: Stale reservations show in the Stale chip, the Action needed list, a count badge on the
  My reservations tab, and the Cores table.
- FR-028 MUST: Keep is offered only on a stale reservation, to its planner or an admin. Keep restarts
  the 3-month clock.

#### 6.2.7 Release

- FR-029 MUST: A planner requests release of chosen cores of their own approved reservation. The cores
  stay Reserved until an admin decides. Only one release request can wait at a time.
- FR-030 MUST: An admin releases chosen cores of any approved reservation directly, or declines a
  release request.
- FR-031 MUST: Release frees only the chosen cores. The reservation and its history stay. Releasing all
  cores ends the reservation.

#### 6.2.8 Count-only reservations and core assignment

- FR-032 MUST: A reservation row from Excel imports as a count-only reservation: a number of cores held
  on a segment, with no specific cores named.
- FR-033 MUST: Count-only reservations show as an "Unassigned" group in the Cores table and lower Free.
- FR-034 MUST: An admin assigns specific Available cores to an approved count-only reservation, up to
  the number still unassigned. Cores are never swapped: wrong cores mean release and a new request.
- Note: a count-only imported reservation cannot be marked In service until its cores are assigned, and it stays
  eligible to go Stale until then.

#### 6.2.9 My reservations and Action needed

- FR-035 MUST: A planner sees only their own reservations, with chips All, Action needed, Pending and
  Stale.
- FR-036 MUST: Action needed lists stale reservations, release requests waiting, and reservations on a
  cut segment.
- FR-037 MUST: An admin also sees an Action needed view covering every planner's reservations.
- FR-038 MUST: Each reservation shows its age in days and only the actions the viewer may take.

#### 6.2.10 Admin data editing

- FR-039 MUST: An admin edits a segment: sites, distance, Region, verified core count and Total cores.
- FR-040 MUST: An admin edits a site: name, Region and coordinates. A site name cannot contain "-".
- FR-041 MUST: Raising the verified core count adds cores. Lowering it is refused if it leaves too few
  Available cores for count-only reservations.
- FR-042 MUST: An admin marks a segment cut and restores it. Reservations on a cut segment go to Action
  needed.
- FR-043 MUST: An admin sets the ports of one core, or pastes a port column for a segment end with a
  preview first. Port labels have two shapes only (FDF1-MOD2-T3-P5 or ODF1-P5) and are unique per site.

#### 6.2.11 Visible history

- FR-044 MUST: Each reservation shows its history: who did what and when, with Remarks.
- FR-045 MUST: Core details show the core's history and all its Measured loss tests, newest first.
- FR-046 MUST: Edit segment and Edit site show the latest edits to that record: field, old and new
  value, who and when.

#### 6.2.12 Loss

- FR-047 MUST: Each core shows Calculated loss and, when tested, Measured loss with its warning level.
- FR-048 MUST: An admin adds a Measured loss test to a core: dB, test date, test type and field team.
  Tests are added, never overwritten.
- FR-049 MUST: Loss shows in core details and in the Reserve box, never on the map or the segment
  diagram.

#### 6.2.13 Excel uploads

- FR-050 MUST: Every upload shows a preview first. Nothing is saved until the admin confirms.
- FR-051 MUST: Every row gets a status of Ready, Needs review or Rejected, with a reason. No value is
  guessed to make a row pass.
- FR-052 MUST: Sites upload marks a missing site inactive, never deleted. It is blocked when the sheet
  has 10% or more fewer rows than the dashboard, unless the admin confirms.
- FR-053 MUST: Segments upload creates and updates segments between known sites. A row with an unknown
  site is Needs review. A blank cell never clears a value.
- FR-054 MUST: Reservations upload imports each row as a count-only reservation and never changes an
  existing reservation.
- FR-055 MUST: An admin can close the reservation import once. After that, new reservations are made
  only in the dashboard.

#### 6.2.14 KMZ import and route lines

- FR-056 MUST: An admin uploads a KMZ file and picks which of its folders to read. Nothing is saved
  until the admin applies.
- FR-057 MUST: Each line is listed with a suggested segment, from its title (two site names, either
  order) or from where its two ends lie. The admin confirms, changes or leaves out each line.
- FR-058 MUST: An applied line is stored as drawn on the chosen segment. A segment may have several
  route lines.
- FR-059 MUST: A KMZ upload never creates or deletes a segment, and never changes its distance, cores or
  route type.

#### 6.2.15 Map elements and Download KMZ

- FR-060 MUST: Other KMZ folders become map elements (points, lines and areas) attached to a segment or
  a site. A folder that matches neither is Needs review and is skipped unless the admin picks a target.
- FR-061 MUST: Edit segment and Edit site list their map elements. The admin can show or hide a folder,
  switch its colours, move it to another segment or site, and add folders with Add from KMZ.
- FR-062 MUST: Map elements are never deleted, only hidden. Every change is kept as history.
- FR-063 MUST: Any user can download the selected segment as a KMZ file for Google Earth: its line as
  drawn and its two sites.

### 6.3 UI / UX requirements

- Desktop only, minimum width 1200 pixels. Light theme only.
- Accessibility to WCAG 2.1 AA: readable text size and contrast, full keyboard use.
- Top tabs: Inventory and My reservations for everyone; Approvals (with waiting count) and Upload for
  admins. Users and Change password sit in the account menu.
- Inventory page: map on the left (two thirds of the width), Site A to B panel beside it with the map
  filters at its foot (Region, route types, trunk routes, site kinds), the segment diagram below, a row
  with "Reserve on this route" and "Edit segment", then the Cores table.
- Map: line pattern shows route type; site shapes show kind; crowded sites merge into a count badge.
- Reserving opens as a box over the Inventory page.
- Visible status text is short words, never sentences. No helper text under titles or controls.

### 6.4 Domain-specific requirements

**Calculated loss and Measured loss**

- Loss belongs to a core, not to the whole cable.
- Calculated loss comes from the segment's distance with a fixed formula agreed with the owner
  (distance, a splice every 4 km, 2 connectors per segment). Example: 32.5 km gives 9.94 dB. A route
  adds up its segments.
- A segment with no distance shows no Calculated loss, never 0 dB.
- Measured loss comes from a physical field test, kept with its test type, date and field team.
- Values are always labelled "Calculated loss" or "Measured loss", never just "Loss".

**Warning bands** (how far Measured loss is above Calculated loss)

| Deviation | Level | Shown as |
| --- | --- | --- |
| 0 to 3%, or below Calculated loss | Normal | circle, green |
| 3 to 7% | Warning | triangle, amber |
| 7 to 10% | High | diamond, red |
| Above 10% | Off-scale | cross, red |

**Route type** is never entered or uploaded. It comes from the kinds of the two end sites: both data
centres = DC-DC; data centre and TOC = DC-TOC; data centre and any other = Metro; otherwise Trunk.

**Core verification** sets how many cores a segment shows (Verified cores). Total cores is information
only.

**Fiber cut** is a state of the whole segment, not of a core. A cut segment has 0 Free and is
not used for routes.

### 6.5 Timeline

| Milestone | Date | Remark |
| --- | --- | --- |
| Requirement finalisation | [TBC] | Open questions in 6.6 answered and this document approved. |
| UAT | [TBC] | Real Excel and KMZ data loaded and checked by planners and admins. |
| Go-live | [TBC] | Reservation import closed after the first load; new reservations made only in the dashboard. |
| Handover | [TBC] | This document, the requirements and the decisions log passed to the receiving team. |

### 6.6 Open questions

| Question | Owner | Needed by |
| --- | --- | --- |
| Are local accounts acceptable for go-live, or is SSO required? | IT Security | [TBC] |
| Should an admin be blocked from approving their own request when other admins exist? | Business Owner | [TBC] |
| Is email (new request alerts, daily stale digest) required for go-live? | Business Owner, IT | [TBC] |
| Is a screen needed to correct the customer or planned date of an approved reservation? | Business Owner | [TBC] |
| Is a Measured loss coverage view needed? | Business Owner | [TBC] |
| Should the loss warning bands be editable? | Business Owner | [TBC] |
| Should the site master move to a one-time load with dashboard editing afterwards? | Site master owner team | [TBC] |
| Do real reservation rows have blank or short core assignments? | Data owner | [TBC] |
| What title format will the KMZ drawing team use for route lines? | Data owner | [TBC] |
| What data retention and compliance rules apply? | IT | [TBC] |

## 7. System Overview (High Level)

**Users.** Planners and admins, each signing in with their own account from an office desktop browser.

**Main functions.**

- Inventory and map: sites, segments, cores, ports, Free, route lines and map elements
- Route planning between two sites
- Reservations: request, approve, reject, withdraw, keep, release, assign cores
- Calculated loss and Measured loss per core
- Admin editing, Excel uploads and KMZ uploads
- User accounts

**What it connects to.**

- Excel files uploaded by an admin: Sites, Segments and Reservations.
- KMZ files uploaded by an admin, and KMZ files downloaded for Google Earth.
- No email and no outside map service in this release.

**Where data is kept.** One central database holds sites, segments, cores, ports, customers,
reservations and their full event history, loss measurements, route lines, map elements, data edit
history, uploaded rows and the upload log. Nothing is deleted.

## 8. Risks

Impact and Possibility are scored 1 (low) to 5 (high).

| Risk | Impact | Possibility | Response |
| --- | --- | --- | --- |
| Real data fails to load cleanly on the first real file. | 4 | 4 | Load the real Excel and KMZ files before go-live; resolve every Needs review row; nothing is guessed. |
| An admin approves their own request, weakening the approval check. | 3 | 3 | Decide the rule (6.6). Until then, review approvals in the history. |
| Reservations keep being made in Excel after go-live. | 4 | 3 | Close the reservation import after the first load; communicate the change. |
| No email, so new requests and stale reservations are missed. | 3 | 3 | Admins and planners check the dashboard daily; decide on email (6.6). |
| KMZ line titles do not match site names, so few lines get a suggested segment. | 2 | 4 | Use the location suggestion; agree a title format with the drawing team (6.6). |
| A wrong customer or date on an approved reservation cannot be corrected on screen. | 2 | 3 | Release and request again; decide on a correction screen (6.6). |
| One developer holds the system knowledge. | 4 | 3 | Hand over with this document, the requirements and the decisions log. |

## 9. Expectations and Conclusion

The Fiber Dashboard replaces the manual Excel process with one master record for fibre cores and
reservations, with route lines on the map, admin approval and full history. Go-live depends on loading
and checking the real Excel and KMZ data and on answering the open questions in section 6.6.

## Appendix A. Flowchart context

### A1. Reservation request through a route

- Actor: Planner.
- Steps:
  1. Planner enters Site A, Site B, cores needed per segment, and Shortest distance or Most free cores.
  2. System shows up to 5 route options.
  3. Decision: enough free cores on every segment, all verified?
     - No: option cannot be reserved. Planner picks another option or changes the input.
     - Yes: planner presses "Reserve on this route".
  4. Planner ticks the cores on each segment, picks a customer, and optionally a planned date and SRF ID.
  5. Decision: are all ticked cores still free?
     - No: request refused; planner sees the taken cores and picks again.
     - Yes: request saved; cores become Requested.
- End states: request pending; or no request.

### A2. Approval, rejection and withdrawal

- Actors: Admin, Planner.
- Steps:
  1. Admin opens Approvals (oldest first).
  2. Decision: approve or reject?
     - Approve: cores become Reserved; the 3-month clock starts.
     - Reject: cores become Available; the planner sees the Remarks.
  3. Before a decision, the planner may withdraw the request; cores become Available.
- End states: Approved; Rejected; Withdrawn.

### A3. Stale reservation and Keep

- Actors: Planner, Admin.
- Steps:
  1. An approved reservation with no approval or keep for over 3 months shows as Stale in Action needed.
  2. Decision: Keep, release request (planner) or Release (admin)?
     - Keep: the 3-month clock restarts.
     - Release request or Release: see A4.
- End states: approved and not stale; or release path.

### A4. Release

- Actors: Planner, Admin.
- Planner path: picks cores of their own reservation and sends a release request. Decision (admin):
  release or decline? Release frees the chosen cores; decline keeps them Reserved.
- Admin path: picks cores of any approved reservation and releases them directly.
- Decision: all cores released? Yes: the reservation ends. No: the rest stays Reserved.
- End states: partly released; fully released; release declined.

### A5. Core assignment for count-only reservations

- Actor: Admin.
- Steps:
  1. A count-only reservation shows in the Unassigned group of the Cores table.
  2. Admin picks Available cores, up to the number still unassigned.
- End states: partly assigned; fully assigned.

### A6. Excel uploads

- Actor: Admin.
- Steps:
  1. Admin picks Sites, Segments or Reservations and the Excel file.
  2. Decision: does the whole file pass its checks? No: blocked with a message.
  3. Preview shows each row as Ready, Needs review or Rejected.
  4. Decision: apply or discard? Apply saves Ready rows and keeps dashboard-edited fields; discard
     saves nothing.
  5. Reservations only: once the import is closed, reservation rows are ignored with a warning.
- End states: applied; discarded; blocked.

### A7. KMZ import

- Actor: Admin.
- Steps:
  1. Admin uploads a KMZ file and picks the folders to read.
  2. System lists each line with a suggested segment; admin may ask for suggestions by location.
  3. Admin confirms, changes or leaves out each line, and picks a segment or site for each other folder.
  4. Decision: apply or discard? Apply stores route lines and map elements; discard saves nothing.
- End states: route lines drawn on the map and map elements attached; or nothing saved.

### A8. Segment and site editing

- Actor: Admin.
- Steps:
  1. Admin opens Edit segment or Edit site and changes fields, with optional Remarks.
  2. Decision: does lowering the verified core count leave too few cores? Yes: refused.
  3. Decision: segment marked cut? Yes: Free becomes 0, it is left out of routes, and its
     reservations go to Action needed. Restore reverses it.
- End states: record updated, the change shown in its history and protected from uploads.

### A9. User accounts

- Actors: Admin, User.
- Steps:
  1. Admin creates an account; the temporary password is shown once.
  2. User signs in and must change the password.
  3. Admin can reset a password, deactivate or activate an account.
- End states: active user; deactivated user (cannot sign in, history kept).

## Appendix B. Glossary

| Term | Meaning |
| --- | --- |
| Site | Any place a segment ends: a site, a building or equipment in it. One name, with no "-". |
| Segment | A connection between two sites. Two sites have at most one segment. |
| Route | A label for a group of segments, for display. Routing runs over segments. |
| Core | One fibre in a segment's cable. |
| Core verification | The check that sets how many cores a segment shows. |
| Verified cores | The number of cores a segment shows, set by core verification. |
| Total cores | Cores in the cable. Information only. |
| Free | Free to reserve: the Available cores within the verified core count, minus the remaining unassigned cores of active count-only reservations. 0 when the segment is cut or not verified. |
| Health | The display state of Free: free, full, cut or not verified. |
| Count-only reservation | A reservation that holds a number of cores without naming them, imported from Excel. |
| Stale | An approved reservation with no approval or keep for over 3 months. |
| Action needed | The list of reservations that need a decision: stale, release waiting, or on a cut segment. |
| Calculated loss | The expected loss of a core, from its segment's distance. |
| Measured loss | The loss from a physical field test. |
| Fiber cut | A segment marked as cut. It has 0 Free and is not used for routes. |
| Remarks | The user's optional free-text note on an edit or event. |
| Needs review | An upload row the admin must look at before it can be saved. |
| KMZ | A Google Earth file of points, lines and areas. |
| Route line | A line from a KMZ file, stored as drawn on a segment and shown on the map. |
| Map element | A KMZ folder of points, lines and areas attached to a segment or site and shown on the map. |
