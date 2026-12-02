# User Change Request: Fiber Dashboard Handover

Status: Draft

## 1. Introduction

The Fiber Dashboard is a web application for managing dark fiber. It tracks core and port inventory, manages core reservations through an approval workflow, and plans routes between sites on a map.

The build is a prototype. This UCR describes what exists today to support its handover to the receiving team.

## 2. Background

Dark fiber data is spread across many sources, and there is no central place where planners can track fiber cores. Reservations are kept in an Excel file that everyone can view but only one person can edit, so every reservation depends on that person. KMZ route files are not held in one place either, so planners rely on others to obtain them.

The application is intended to:

- Give planners a centralized tool to view inventory, reserve cores and plan routes.
- Shorten the time planners need to find and reserve free cores.
- Make sure no reservation is forgotten, with each one kept or released after 3 months.
- Replace the Excel file as the place where reservations are recorded.

## 3. Scope

### 3.1 In Scope

- **Map:** route search between two sites, segment diagram, KMZ download, core reservation.
- **Dashboard:** totals and utilization by region and route type, customer hotspots and segment ranking.
- **Reservations:** request, approval and the full reservation life cycle.
- **Administration:** sites, segments, reservation upload, KMZ import and user management.

### 3.2 Out of Scope

- WDM.
- Costing.
- Circuit ID.
- Email notification of stale reservations. An in-app indicator is provided instead.
- Production details, hosting, infrastructure and test detail.

### 3.3 Assumptions

- Excel upload is used for bulk loading data into the database. After loading, data is edited in the application.
- After the first import, reservations are held only in the application.

## 4. Solution Overview

The application serves planners and administrators. Administrators load data from Excel and KMZ files. Planners and administrators then work from one view of the network.

The application has four areas: Map, Dashboard, Reservations and Administration. Each core has one status: Available, Requested, Reserved or In service. Change history is recorded inside each feature, and there is no separate history page.

*[Architecture diagram: to be added by the author.]*

## 5. Functional Requirements

### 5.1 Roles

- **Planner:** views inventory and routes, searches, requests a reservation, withdraws their own pending request, keeps their own stale reservation, and requests release of their own reservation.
- **Administrator:** everything a planner can do, plus approvals, releases, corrections, administration and user management.

### 5.2 Search (every page)

- A search bar at the top of every page finds a segment, site or customer.

### 5.3 Map

- A planner searches for Site A and Site B, and the application lists the routes between them.
- The planner selects a route, and the map shows it. Filters tied to the map legend control what is displayed.
- A selected route shows a 2D segment diagram. Each segment lists its cores by status.
- A core's detail shows its status, ports, customer, reservation and history.
- Every core is verified with a loss test before it is entered into the system. Its measured loss is recorded against the core and compared with the calculated loss. Each measurement is kept as history.
- A planner downloads the KMZ of the selected route to view it **as built** in Google Maps. The file lists the segments in the route.
- A planner reserves cores through the Reserve button by entering the request details and choosing core numbers.

### 5.4 Dashboard

- Shows total, available, requested, reserved and In service cores, and average loss per km.
- Shows utilization by region, filtered by route type.
- Shows customer hotspots. Selecting a customer filters the segment ranking.
- Ranks segments by availability.

### 5.5 Reservations (tabs: My reservations, Approvals)

- A planner requests cores for a customer with a planned date. The cores are held immediately as Requested.
- The customer is chosen from a list. Adding a new customer warns of similar existing names.
- An administrator approves a request, making the cores Reserved, or rejects it, freeing them.
- A planner withdraws their own request while it is pending.
- A planner or administrator keeps a stale reservation. A planner requests release, and an administrator releases or declines. Only an administrator can release.
- An administrator corrects the customer or planned date of an approved reservation. The original remains in history.
- An administrator assigns cores to an imported reservation that only has a core count.
- An administrator marks Reserved cores as In service, and can reverse it. A core In service can be released.
- Each reservation has a history of who acted, when, and any remark.
- A badge shows administrators the requests waiting for approval. A needs-review list shows stale reservations.

### 5.6 Administration (administrator only)

- **Sites:** edit site details, view the segments linked to a site, and upload sites from Excel.
- **Segments:** edit segment details, including total cores and registered cores, and upload segments from Excel. A button at the top right imports KMZ in bulk. A KMZ file holds a folder of labelled routes, which the application matches to segments.
- **Reservations:** upload reservations from Excel. The first import is marked approved.
- Excel uploads are for bulk loading. Edits to sites, segments and reservations are made in the application.
- Every upload is staged for review before it is applied. Rows that cannot be read are flagged and skipped.
- Edits to sites, segments and cores are recorded in a change history shown with the record.
- **Users:** create users, reset passwords, and deactivate or reactivate users. A new or reset account must change its password at first login.

## 6. Business Rules

- A reservation becomes stale when it has been approved for 3 months without being kept. Keeping it restarts the 3 months. A reservation whose cores are all In service is never stale.
- Requested cores are held from the moment of the request until an administrator approves or rejects it.
- Only an administrator approves, rejects or releases. A planner can request release.
- Reservation records are never overwritten. A correction adds a new record, and the original stays in history.
- Calculated loss is worked out per segment from its distance, with allowances for splices and connectors [rate to be confirmed]. Measured loss comes from the verification loss test of each core. The deviation is (measured - calculated) / calculated. Up to 3% is green, up to 7% amber and up to 10% red, with anything above 10% shown as off-scale. A measurement at or below the calculated value counts as green.
- The first reservation import is marked approved.

## 7. Known Gaps

- The build is a prototype and is not the full version.
- Some data is incomplete. KMZ files and site data have not been fully collected, so some segments have no route line or KMZ download.
- One reservation tracker template is supported. The second tracker is incomplete.
- An administrator can approve their own request.
- Sign-in uses local accounts with hashed passwords. Enterprise sign-in is not included.
