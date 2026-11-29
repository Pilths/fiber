# User Change Request: Fiber Dashboard

| Field | Value |
| --- | --- |
| Document | User Change Request: Fiber Dashboard |
| Version | 0.3 |
| Prepared by | [name] |
| Project Sponsor | [name] |
| Date | [date] |

**Change Record**

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | [date] | [name] | First draft |
| 0.2 | [date] | [name] | Aligned to the UCR template and revised for formal language |
| 0.3 | [date] | [name] | Updated KMZ requirements, added the Utilisation Dashboard, and formatted for Word |

**Approved By**

| Name | Role | Signature | Date |
| --- | --- | --- | --- |
| [name] | Project Sponsor | | |
| [name] | Business Owner | | |
| [name] | IT Security | | |

## 1. Objective

This document defines the business and functional requirements for the Fiber Dashboard, a web application intended to serve as the master record for fibre cores and reservations. It establishes the baseline for go-live and handover. The Fiber Dashboard aims to:

* Provide a single source of truth for fibre core inventory, routes and reservations, replacing fragmented Excel workbooks and KMZ files
* Give planners direct visibility of available cores, reducing the time taken to confirm availability and respond to customer requests
* Remove the dependency on a single person by enabling planners to request cores and admins to approve them through one controlled process
* Prevent double booking and recover unused capacity by ensuring that reservations are reviewed and released when no longer required
* Ensure accountability by making every reservation and data change traceable to a user and time
* Support network quality decisions by comparing Measured loss against Calculated loss for each core
* Support capacity planning by showing core utilisation across regions, route types and segments

## 2. Introduction

This requirement is raised by [requesting team] to replace the manual Excel-based process currently used to track fibre cores and reservations.

At present, fibre core information is fragmented across separate Excel workbooks and KMZ files. Core availability, route information and loss readings are not viewed together, and all reservations are consolidated and updated manually by a single person. This approach limits visibility of available cores, allows reservations to remain held after they are no longer required, and provides no audit trail of requests and changes. Consequently, customer requests may be delayed while core availability is being confirmed.

The Fiber Dashboard is proposed as a single planning tool that presents core availability, routes, loss and utilisation information in one place. Planners select two sites, review feasible routes with available cores, and submit a reservation request for admin approval. Reservations held for more than three months are flagged for review, and every action is recorded with the user and time. Existing Excel and KMZ data is loaded through upload screens, after which the dashboard becomes the master record.

Project Sponsor: [name, title]

## 3. Overview

### 3.1 Background

Fibre core tracking currently relies on:

* A Reservation workbook, containing one row per reservation (region, site pair, distance, cores secured, requestor, request date, core assignment and remarks)
* A site master workbook of approximately 36,000 sites, maintained by a separate team
* KMZ files of route drawings, which are viewed separately in Google Earth

At present:

* The workbooks are maintained manually by a single person. Other users have view access, but all reservations are processed through that person
* Available cores are calculated manually by subtracting assigned cores from cores secured
* No reminder exists for reservations that are no longer required
* Measured loss is not compared with the expected loss of each core
* Core utilisation across regions and routes cannot be seen without manual analysis
* The source data contains inconsistencies
* [Examples of process failures, such as lost reservations, double bookings or time spent]

### 3.2 Stakeholders

| Role | Responsibility |
| --- | --- |
| Project Sponsor | Owns the request and approves the scope and go-live |
| Business Owner | Resolves open questions and accepts the delivery |
| Planner | Identifies available cores, plans routes, submits reservation requests, retains or requests release of stale reservations, withdraws their own pending requests, and reviews utilisation |
| Admin | Performs all planner functions, and additionally approves requests, releases cores, assigns cores, edits data, records Measured loss tests, uploads Excel and KMZ files, manages route lines and map elements, and administers user accounts |
| Field team | Conducts physical loss tests. Results are recorded by an admin, and the team does not hold accounts |
| Site master owner team | Maintains the site master workbook that is uploaded by the admin |
| Data owner | Confirms data rules, for example that two sites are joined by no more than one segment |
| IT Security | Confirms sign-in and account requirements for go-live |

### 3.3 Assumptions

* Users access the dashboard from desktop computers within the company network
* The dashboard supports up to 50 concurrent users
* Planner and admin are the only user roles, and more than one admin exists
* The Excel files retain their current column headers
* KMZ line titles identify the two sites of a segment, for example "SITE A-SITE B"
* All dates and the three-month stale rule follow Malaysia time
* The map does not depend on any external map service
* Production data has not yet been loaded

## 4. Project Details

### 4.1 Objective

* Enable a planner to identify available cores and submit a request within two minutes
* Ensure every reservation held for more than three months is flagged until it is retained or released
* Ensure all new reservations after go-live are created in the dashboard
* Ensure every reservation, core and data change is traceable to a user and time

### 4.2 Drivers

* Planners cannot see which cores are available without requesting the information from the workbook owner
* Cores remaining reserved after they are no longer required
* Dependency on a single person for all reservations
* Absence of an audit trail
* Risk of double booking
* Route drawings held separately from the inventory
* No view of core utilisation to support capacity planning

### 4.3 Current Issues / Limitations

* Fragmented data: reservations, sites, routes and loss readings are held in separate Excel workbooks and KMZ files, with no single view
* Manual maintenance of workbooks by a single person who processes every reservation
* Manual calculation of available cores
* No reminder for aged reservations
* No comparison of loss per core
* Inconsistent source data

### 4.4 Desired State / Ambition

* A single dashboard serving as the master record, with Excel and KMZ as data sources
* Route lines and segments presented on one map
* Admin approval before cores are held
* Automatic flagging of stale reservations
* Calculated loss and Measured loss presented together for each core
* Utilisation by region, route type and segment visible at a glance
* Complete history with no deletion of records

## 5. Scope of Delivery

| In Scope | Out of Scope (not in this release; future phases) |
| --- | --- |
| Sign-in and sign-out | Enterprise single sign-on |
| User account management by admins: creation, password reset, deactivation and activation | Email alerts for new requests |
| Inventory: map, map filters, Site A to B route planner, segment diagram, Cores table and core details | Daily email digest of stale reservations |
| Header search by customer, segment or core, and customer view on the map | Correction of customer or planned date on an approved reservation |
| Reserve box for requesting cores along a route | Different core counts per segment within one route reservation |
| Approvals by admins: approval, rejection, release and declining of release requests | Measured loss coverage view |
| Withdrawal, retention (Keep), release request and release | Extended loss view and "lowest loss" route option |
| Core assignment for count-only reservations by admins | Excel export of reservations |
| My reservations and the admin Action needed view | Clusters |
| Admin editing of segments and sites, including Region, fiber cut and restoration | Sites and data centres view (site details and racks) |
| Port assignment for a single core and Paste ports for a segment end | Undo of a site master upload |
| Calculated loss and Measured loss per core with warning levels, and recording of Measured loss tests | One-time site master load |
| Excel uploads for Sites, Segments and Reservations, closure of the reservation import, and Excel download of Sites and Segments | Monitoring sheet import |
| KMZ import of route lines assigned to segments and displayed on the map | Interpretation of the free-text Port Info column |
| Segments list (admin) with KMZ routes per segment: upload, download and removal of route lines | Joint closures on the map |
| Map elements from KMZ: display, hiding, reassignment and addition from KMZ | Dark theme |
| KMZ download of a segment | Mobile and tablet use |
| Visible history of reservations, cores, edits and Measured loss tests | |
| Utilisation Dashboard (GOOD to have, planned for this release) | |

Items marked Out of Scope are not available to users in this release. Some have partial groundwork in the system but are not delivered until confirmed in a later phase.

## 6. Requirements

### 6.1 General Requirements

**Priority definitions**

| Priority | Meaning |
| --- | --- |
| MUST have | Launch blocker. The delivery is not accepted without it |
| GOOD to have | Target for launch. Go-live may proceed without it |
| NICE to have | Future release |

**General rules**

| ID | Requirement |
| --- | --- |
| GR-001 | The system MUST record every change with the user who made it and the time it was made. |
| GR-002 | The system MUST NOT delete any record. Reservations, events, measurements and edits MUST be retained as history, and accounts MUST be deactivated rather than deleted. |
| GR-003 | The system MUST NOT modify a reservation in place. Every change to a reservation MUST be recorded as a new event. |
| GR-004 | After the initial import, the dashboard MUST serve as the master record, with Excel and KMZ files acting as data sources. |
| GR-005 | The system MUST NOT allow later uploads to overwrite a field that has been edited in the dashboard. |
| GR-006 | Remarks MUST be optional for every edit and event. |
| GR-007 | The system MUST NOT indicate status by colour alone. A symbol, pattern or word MUST always accompany the colour. |
| GR-008 | The system MUST allow only admins to approve, reject or release a reservation. |
| GR-009 | The system MUST NOT allow any user to reserve more cores on a segment than its Free to reserve figure. |

### 6.2 Functional Requirements

#### 6.2.1 Sign-in and Accounts

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-001 | The system MUST require users to sign in with a username and password. Self-registration MUST NOT be available. | MUST |
| FR-002 | The system MUST allow admins to create planner and admin accounts. | MUST |
| FR-003 | The system MUST allow admins to reset passwords and to deactivate or activate accounts. A deactivated user MUST NOT be able to sign in, and their name MUST remain in the history. | MUST |
| FR-004 | The system MUST regulate repeated failed sign-in attempts for the same username. | MUST |
| FR-005 | The system MUST NOT display admin screens (Approvals, Upload and Users) to planners. | MUST |
| - | Enterprise single sign-on | NICE |

#### 6.2.2 Inventory, Map and Search

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-006 | Each segment MUST connect two sites, and any two sites MUST be connected by no more than one segment. | MUST |
| FR-007 | Each segment MUST display one core for each verified core. A segment without a verified core count MUST be shown as blank and MUST NOT be available for reservation. | MUST |
| FR-008 | Each core MUST hold one of the following statuses: Available, Requested, Reserved or In service. | MUST |
| FR-009 | The map MUST display each segment as a line labelled with the number of available cores that can be reserved. Where a route line exists, the segment MUST follow it; otherwise, a straight line between its sites MUST be shown. | MUST |
| FR-010 | The header search MUST return customers, segments (entered as "A-B" in either order) and cores. Selecting a customer MUST highlight that customer's segments on the map. | MUST |
| FR-011 | The selected segment or route MUST be retained in the page link so that it can be shared. | MUST |

#### 6.2.3 Route Planning

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-012 | The system MUST allow a planner to enter Site A, Site B and the number of cores required per segment, and to select either Shortest distance or Most free cores. | MUST |
| FR-013 | The system MUST present up to five route options, each showing its segments, total distance in km, Calculated loss and lowest Free to reserve figure. The most suitable option MUST be labelled "Best match". | MUST |
| FR-014 | An option with insufficient free cores or an unverified segment MUST be marked, placed last in the list and excluded from reservation. | MUST |
| FR-015 | Segments marked as cut MUST NOT be used in route options. | MUST |
| - | "Lowest loss" route option | NICE |

#### 6.2.4 Reservation Requests

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-016 | A reservation MUST begin from "Reserve on this route", where the planner selects exactly the required number of Available cores on every segment of the route. | MUST |
| FR-017 | A customer, SRF ID and Opportunity ID MUST be specified for each request, while the planned date MUST be optional. When a new customer is added, the system MUST warn of similar existing names. [Review: the current build has SRF ID as optional and no Opportunity ID field] | MUST |
| FR-018 | A submitted request MUST hold its cores as Requested. No core MUST be reserved until an admin approves the request. | MUST |
| FR-019 | Where two planners select the same core, the system MUST accept the first request and inform the second planner which cores are no longer available. | MUST |
| FR-020 | A route reservation MUST be recorded as a single request across all of its segments. | MUST |
| - | Different core counts per segment within one route reservation | NICE |

#### 6.2.5 Approval, Rejection and Withdrawal

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-021 | The Approvals tab MUST list pending requests and release requests in order of age, oldest first, with a waiting count shown on the tab. | MUST |
| FR-022 | The system MUST allow an admin to approve or reject a pending request as a whole. Approved cores MUST become Reserved, and rejected cores MUST become Available. | MUST |
| FR-023 | The system MUST allow a planner to withdraw their own pending request, after which its cores MUST immediately become Available. | MUST |
| FR-024 | Pending requests MUST NOT expire. | MUST |
| - | Email alerts to admins for new requests | NICE |

#### 6.2.6 Stale Reservations and Retention

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-025 | An approved reservation MUST be marked as Stale when three months have passed since its last approval or retention, unless a release request is pending. | MUST |
| FR-026 | Stale reservations MUST appear under the Stale filter, in the Action needed list, as a count badge on the My reservations tab, and in the Cores table. | MUST |
| FR-027 | The Keep action MUST be available only for stale reservations, to the requesting planner or an admin. Retaining a reservation MUST restart the three-month period. | MUST |
| - | Daily email digest of stale reservations for each planner | NICE |

#### 6.2.7 Release

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-028 | The system MUST allow a planner to request the release of selected cores from their own approved reservation. These cores MUST remain Reserved until an admin decides, and only one release request MUST be pending at any time. | MUST |
| FR-029 | The system MUST allow an admin to release selected cores from any approved reservation directly, or to decline a release request. | MUST |
| FR-030 | A release MUST free only the selected cores, while the reservation and its history MUST be retained. Releasing all cores MUST end the reservation. | MUST |
| - | Correction of the customer or planned date on an approved reservation | NICE |

#### 6.2.8 Count-only Reservations and Core Assignment

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-031 | Each reservation row imported from Excel MUST be recorded as a count-only reservation, which holds a number of cores on a segment without identifying specific cores. | MUST |
| FR-032 | Count-only reservations MUST appear as an "Unassigned" group in the Cores table and MUST reduce the Free to reserve figure. | MUST |
| FR-033 | The system MUST allow an admin to assign Available cores to an approved count-only reservation, up to the number that remains unassigned. Incorrectly assigned cores MUST be released and requested again. | MUST |

#### 6.2.9 My Reservations and Action Needed

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-034 | Planners MUST see only their own reservations, which can be filtered by All, Action needed, Pending and Stale. | MUST |
| FR-035 | The Action needed list MUST include stale reservations, pending release requests and reservations on cut segments. | MUST |
| FR-036 | Admins MUST additionally have an Action needed view covering the reservations of all planners. | MUST |
| FR-037 | Each reservation MUST display its age in days and only the actions permitted to the viewer. | MUST |
| - | Excel export of reservations | NICE |

#### 6.2.10 Admin Data Editing

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-038 | The system MUST allow an admin to edit a segment's sites, distance, Region, cores secured and Total cores. | MUST |
| FR-039 | The system MUST allow an admin to edit a site's name, Region and coordinates. Site names MUST NOT contain the character "-". | MUST |
| FR-040 | The system MUST refuse a reduction of the verified core count where it would leave too few Available cores for count-only reservations. | MUST |
| FR-041 | The system MUST allow an admin to mark a segment as cut and to restore it. A cut applies to the whole segment, which then has no cores available to reserve. Reservations on a cut segment MUST be added to the Action needed list. | MUST |
| FR-042 | The system MUST allow an admin to set the ports of a single core, or to paste a port column for a segment end with a preview beforehand. Port labels MUST follow the format FDF1-MOD2-T3-P5 or ODF1-P5 and MUST be unique within each site. | MUST |
| - | Sites and data centres view (site details and racks) | NICE |

#### 6.2.11 Visible History

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-043 | Each reservation MUST display its history, showing the action taken, the user, the time and any Remarks. | MUST |
| FR-044 | Core details MUST display the history of the core and all of its Measured loss tests, with the most recent first. | MUST |
| FR-045 | The Edit segment and Edit site screens MUST display recent edits, showing the field, the previous and new values, the user and the time. | MUST |

#### 6.2.12 Excel Uploads and Download

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-046 | Every upload MUST present a preview before any data is saved. No data MUST be saved until the admin confirms. | MUST |
| FR-047 | Every row MUST be assigned a status of Ready, Needs review or Rejected, together with a reason. The system MUST NOT infer missing values to allow a row to pass. | MUST |
| FR-048 | The Sites upload MUST mark a missing site as inactive rather than deleting it, and MUST block a file containing 10% or more fewer rows than the dashboard unless the admin confirms. | MUST |
| FR-049 | The Segments upload MUST create and update segments between known sites. A row referring to an unknown site MUST be marked Needs review, and a blank cell MUST NOT clear an existing value. | MUST |
| FR-050 | The Reservations upload MUST import each row as a count-only reservation and MUST NOT change an existing reservation. | MUST |
| FR-051 | The system MUST allow an admin to close the reservation import once. After closure, new reservations MUST be created only in the dashboard. [Review: check against the planned Excel export of reservations] | MUST |
| FR-052 | The system MUST allow an admin to download the current Sites and Segments as an Excel workbook, in the same format accepted by the upload. | MUST |
| - | Undo of a site master upload | NICE |
| - | Monitoring sheet import | NICE |
| - | Interpretation of the free-text Port Info column | NICE |

#### 6.2.13 KMZ Import, Route Lines and Map Elements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-053 | The system MUST allow an admin to upload a KMZ file and select the folders to be read. No data MUST be saved until the admin applies the import. | MUST |
| FR-054 | Each line MUST be listed as Ready, To check or Skipped, with a suggested [Review] segment derived automatically from its title, folder or the location of its end points. The admin MUST be able to confirm, change or exclude each line. | MUST |
| FR-055 | A line that would replace an existing route line on a segment MUST be flagged before the import is applied. | MUST |
| FR-056 | An applied line MUST be stored as drawn against the selected segment. A segment MAY hold more than one route line. | MUST |
| FR-057 | A KMZ upload MUST NOT create or delete a segment, nor change its distance, cores or route type. | MUST |
| FR-058 | Other KMZ folders MUST be stored as map elements attached to a segment or site. The admin MUST be able to show, hide, reassign or add them from the Edit segment and Edit site screens. | MUST |
| FR-059 | Route lines and map elements MUST NOT be deleted; they MAY only be hidden. Every change MUST be recorded in the history. | MUST |
| FR-060 | The system MUST provide admins with a Segments list that can be searched and filtered by site and route. Expanding a segment MUST give access to Edit segment and its KMZ routes. | MUST |
| FR-061 | The KMZ routes of a segment MUST list each route line with its folder, name, distance, source file and upload date. | MUST |
| FR-062 | The system MUST allow an admin to upload a KMZ route for a single segment, download a stored route line, and remove a route line with the option to undo. | MUST |
| FR-063 | The system MUST allow any user to download the selected segment as a KMZ file for use in Google Earth. | MUST |
| - | Clusters | NICE |

#### 6.2.14 Utilisation Dashboard

The Utilisation Dashboard is planned for this release and is not yet built. It is rated GOOD to have, so go-live may proceed without it.

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-064 | The Inventory page MUST offer two views: Map and Dashboard. | GOOD |
| FR-065 | The Dashboard MUST show a performance summary for each region, including core utilisation. | GOOD |
| FR-066 | The Dashboard MUST show utilisation by route type together with the most utilised segments, in a single card. | GOOD |
| FR-067 | The Dashboard MUST show customer hotspots: the customers holding the most cores and where those cores are. | GOOD |
| FR-068 | The Dashboard MUST show average loss per km as a network health indicator. | GOOD |
| FR-069 | The Dashboard MUST present plain utilisation figures for planners to interpret, rather than direct build recommendations or text summaries. Selecting an item MUST NOT open additional panels. | GOOD |

### 6.3 UI / UX Requirements

| Requirement | Priority |
| --- | --- |
| A desktop layout with a minimum width of 1200 pixels, using a light theme | MUST |
| Accessibility in line with WCAG 2.1 AA, including readable text, sufficient contrast and full keyboard operation | MUST |
| Top-level tabs: Inventory and My reservations for all users, and Approvals (with a waiting count) and Upload for admins. Users and Change password are located in the account menu | MUST |
| An Inventory page presenting the map with the Site A to B panel and map filters alongside it, the segment diagram below, and the Cores table thereafter | MUST |
| A map in which line patterns indicate route type, site shapes indicate site kind, and closely located sites are grouped into a count badge | MUST |
| Reservation performed in a box displayed over the Inventory page | MUST |
| Concise status labels, with no helper text beneath titles or controls | MUST |
| Dark theme | NICE |

### 6.4 Loss and Network Rules Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-070 | Loss MUST be recorded against a core rather than the whole cable, and MUST be labelled as either "Calculated loss" or "Measured loss". | MUST |
| FR-071 | Calculated loss MUST be derived from the segment distance using the agreed formula (one splice every 4 km and two connectors per segment). The loss of a route MUST be the sum of its segments. Where no distance is recorded, no Calculated loss MUST be shown, rather than 0 dB. | MUST |
| FR-072 | The system MUST allow an admin to record a Measured loss test for a core, comprising the value in dB, test date and test type. Tests MUST be added to the history and MUST NOT overwrite earlier results. | MUST |
| FR-073 | Loss MUST be displayed in core details and the Reserve box, and MUST NOT be displayed on the map or the segment diagram. | MUST |
| FR-074 | Each Measured loss MUST display a warning level according to its deviation above the Calculated loss, as set out in the warning band table below. | MUST |
| FR-075 | Route type MUST be derived from the two end sites and MUST NOT be entered manually: two data centres = DC-DC; a data centre and a TOC = DC-TOC; a data centre and any other site = Metro; all other cases = Trunk. | MUST |
| - | Measured loss coverage view | NICE |
| - | Extended loss view | NICE |

**Warning bands**

| Deviation | Level | Indicator |
| --- | --- | --- |
| 0 to 3%, or below Calculated loss | Normal | Green circle |
| 3 to 7% | Warning | Amber triangle |
| 7 to 10% | High | Red diamond |
| Above 10% | Off-scale | Red cross |

### 6.5 Timeline Requirements

| Phase | Expected Date | Impact / Remarks |
| --- | --- | --- |
| Requirement Finalisation | [TBC] | Requires all open questions to be resolved and this document to be approved |
| UAT | [TBC] | Production Excel and KMZ data to be loaded and verified by planners and admins |
| Go-Live | [TBC] | The reservation import is to be closed after the initial load |
| Utilisation Dashboard | [TBC] | GOOD to have; may follow go-live without blocking it |
| Handover | [TBC] | This document, the requirements and the decisions log are to be transferred to the receiving team |

### 6.6 Open Questions

| # | Question | Owner | Needed By |
| --- | --- | --- | --- |
| 1 | Are local accounts acceptable for go-live, or is single sign-on required? | IT Security | [TBC] |
| 2 | Should an admin be prevented from approving their own request when other admins are available? | Business Owner | [TBC] |
| 3 | Are email notifications (new request alerts and the stale digest) required for go-live? | Business Owner, IT | [TBC] |
| 4 | Is a correction screen required for the customer or planned date? | Business Owner | [TBC] |
| 5 | Is a Measured loss coverage view required? | Business Owner | [TBC] |
| 6 | Should the site master move to a one-time load? | Site master owner team | [TBC] |
| 7 | Do production reservation rows contain blank or incomplete core assignments? | Data owner | [TBC] |
| 8 | Which title format will the KMZ drawing team adopt for route lines? | Data owner | [TBC] |
| 9 | Which data retention and compliance rules apply? | IT | [TBC] |
| 10 | How is core utilisation to be calculated for the Utilisation Dashboard (for example, Reserved and In service cores as a share of verified cores)? | Business Owner | [TBC] |

## 7. System Architecture (High Level)

| Layer | Description |
| --- | --- |
| Users | Planners and admins, each with an individual account, accessing the dashboard from office desktop browsers |
| Application layer | The Fiber Dashboard web portal, covering inventory and map, route planning, reservations and approvals, loss, utilisation, admin editing, uploads and user accounts |
| Integrations | Excel uploads (Sites, Segments and Reservations) and download (Sites and Segments), KMZ uploads, and KMZ download for Google Earth. This release does not include email or any external map service |
| Data layer | A central database holding the full history of reservations, cores, edits, measurements, route lines, map elements and uploads. No records are deleted |

## 8. Risks and Issues

A score of 15 or above (Impact × Possibility) is considered high.

| Risk / Issue | Impact (1-5) | Possibility (1-5) | Response |
| --- | --- | --- | --- |
| Production data may not load cleanly | 4 | 4 | Load production Excel and KMZ data before go-live and resolve every row marked Needs review |
| Reservations may continue to be made in Excel after go-live | 4 | 3 | Close the reservation import after the initial load and communicate the change to users |
| System knowledge is held by a single developer | 4 | 3 | Hand over this document, the requirements and the decisions log |
| An admin may approve their own request | 3 | 3 | Confirm the rule (6.6, item 2) and review approvals in the history in the interim |
| Without email, new requests and stale reservations may be overlooked | 3 | 3 | Require users to review the dashboard daily and confirm the email requirement (6.6, item 3) |
| KMZ line titles may not match site names | 2 | 4 | Use automatic location-based suggestions and agree a title format (6.6, item 8) |
| An incorrect customer or date may be recorded on an approved reservation | 2 | 3 | Release and request the cores again, and confirm the need for a correction screen (6.6, item 4) |
| The Utilisation Dashboard may not be ready by go-live | 2 | 3 | Rated GOOD to have; go-live proceeds and the dashboard follows (6.5) |

## 9. Expectations and Conclusion

This document sets out the business requirements for the Fiber Dashboard. Upon approval, it will serve as the baseline for UAT, go-live and handover. Reviewers are requested to confirm their respective sections and to respond to the open questions by [date]. Any change after approval will be subject to the change control process.

## Appendix A. Flowchart Context

### A1. Reservation Request through a Route

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Planner | Enters Site A, Site B, the number of cores required per segment, and either Shortest distance or Most free cores |
| 2 | System | Presents up to five route options |
| 3 | System | Decision: does every segment have sufficient free cores and a verified core count? If not, the option is blocked and the planner selects another. If so, the planner selects "Reserve on this route" |
| 4 | Planner | Selects cores on each segment, and enters the customer, SRF ID, Opportunity ID and optional planned date |
| 5 | System | Decision: are all selected cores still available? If not, the request is refused and the planner selects again. If so, the cores become Requested |
| End | | Request pending; or no request created |

### A2. Approval, Rejection and Withdrawal

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Admin | Opens Approvals, ordered by age |
| 2 | Admin | Decision: approve or reject? On approval, the cores become Reserved and the three-month period begins. On rejection, the cores become Available and the planner can view the Remarks |
| 3 | Planner | Before a decision is made, may withdraw the request, after which the cores become Available |
| End | | Approved; Rejected; Withdrawn |

### A3. Stale Reservation and Retention

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | System | Marks an approved reservation without approval or retention for more than three months as Stale and adds it to Action needed |
| 2 | Planner or Admin | Decision: retain, request release (planner) or release (admin)? Retention restarts the three-month period. Release proceeds as in A4 |
| End | | Approved and no longer stale; or the release process |

### A4. Release

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1a | Planner | Selects cores from their own reservation and submits a release request |
| 1b | Admin | Decision: release or decline? Release frees the selected cores; declining keeps them Reserved |
| 2 | Admin | Alternatively, selects cores from any approved reservation and releases them directly |
| 3 | System | Decision: have all cores been released? If so, the reservation ends. If not, the remaining cores stay Reserved |
| End | | Partially released; fully released; declined |

### A5. Core Assignment for Count-only Reservations

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | System | Shows the count-only reservation in the Unassigned group of the Cores table |
| 2 | Admin | Selects Available cores, up to the number that remains unassigned |
| End | | Partially assigned; fully assigned |

### A6. Excel Uploads

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Admin | Selects Sites, Segments or Reservations and the relevant file |
| 2 | System | Decision: does the file pass its validation checks? If not, the upload is blocked with a message |
| 3 | System | Displays each row in the preview as Ready, Needs review or Rejected |
| 4 | Admin | Decision: apply or discard? Applying saves Ready rows and preserves dashboard edits; discarding saves nothing |
| 5 | System | For Reservations only: once the import is closed, reservation rows are ignored with a warning |
| End | | Applied; discarded; blocked |

### A7. KMZ Import

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Admin | Uploads a KMZ file and selects the folders to be read |
| 2 | System | Lists each line as Ready, To check or Skipped, with a segment suggested from its title, folder or end points, and flags any line that would replace an existing route |
| 3 | Admin | Confirms, changes or excludes each line, and selects a segment or site for each remaining folder |
| 4 | Admin | Decision: apply or discard? Applying stores the route lines and map elements; discarding saves nothing |
| End | | Route lines displayed on the map and map elements attached; or no data saved |

### A8. KMZ Routes of a Single Segment

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Admin | Opens the Segments list, searches or filters, and expands a segment |
| 2 | System | Lists the segment's route lines with folder, name, distance, file and upload date |
| 3 | Admin | Decision: upload, download or remove? Upload adds a route from a KMZ file for this segment; download saves a route as a KMZ file; remove hides the route, with the option to undo |
| End | | Route lines updated and recorded in the history |

### A9. Segment and Site Editing

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Admin | Opens Edit segment or Edit site and changes the relevant fields, with optional Remarks |
| 2 | System | Decision: would reducing the verified core count leave too few cores? If so, the change is refused |
| 3 | System | Decision: is the segment marked as cut? If so, it has no cores available to reserve, is excluded from routes, and its reservations are added to Action needed. Restoration reverses this |
| End | | Record updated, recorded in the history and protected from later uploads |

### A10. User Accounts

| Step | Actor | Action or Decision |
| --- | --- | --- |
| 1 | Admin | Creates an account |
| 2 | User | Signs in |
| 3 | Admin | May reset a password, or deactivate or activate an account |
| End | | Active user; deactivated user (unable to sign in, with history retained) |

## Appendix B. Glossary

| Term | Definition |
| --- | --- |
| Site | Any end point of a segment, such as a site, a building or equipment within it |
| Segment | A connection between two sites. Two sites are connected by no more than one segment |
| Route | A label for a group of segments. Routing is performed over segments |
| Core | A single fibre within the cable of a segment |
| Core verification | The check that determines how many cores a segment displays |
| Verified cores | The number of cores a segment displays, as determined by core verification |
| Total cores | The number of cores in the cable, recorded for information only |
| Free to reserve | Available verified cores less unassigned count-only holdings. This is zero when the segment is cut or not verified |
| Count-only reservation | A reservation holding a number of cores without identifying them, imported from Excel |
| Stale | An approved reservation without approval or retention for more than three months |
| Action needed | Reservations requiring a decision: stale, awaiting release, or on a cut segment |
| Calculated loss | The expected loss of a core, derived from the segment distance |
| Measured loss | The loss obtained from a physical field test |
| Fiber cut | A segment marked as cut, with no cores available to reserve and excluded from routes |
| Remarks | An optional free-text note recorded with an edit or event |
| Needs review | An upload row that requires admin review before it can be saved |
| Utilisation | The share of a segment's cores that are in use or held [definition to be confirmed, 6.6 item 10] |
| Customer hotspot | A customer holding a large number of cores, and the locations of those cores |
| SRF ID | [Definition required: service request reference] |
| Opportunity ID | [Definition required] |
| KMZ | A Google Earth file containing points, lines and areas |
| Route line | A KMZ line stored against a segment and displayed on the map |
| Map element | A KMZ folder attached to a segment or site and displayed on the map |
