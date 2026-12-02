# Fiber Dashboard: Architecture Diagram Spec

Purpose: a structured description of the system, written so a person or an AI tool can draw the architecture diagram for the UCR (section 4) from it. A ready-made Mermaid version is at the end.

Scope: production runtime only. Hosting and infrastructure detail are out of scope for the UCR.

## 1. Actors

| Actor | Role |
|---|---|
| Planner | Views inventory and routes, requests reservations |
| Administrator | Approves reservations, uploads data, manages users |

## 2. Components

| Component | Group | Technology | Responsibility |
|---|---|---|---|
| Web app | Browser | React, TypeScript (Vite), Tailwind CSS | All screens: Map, Dashboard, Reservations, Administration |
| Map | Browser (inside the web app) | MapLibre GL JS, PMTiles | Shows sites, KMZ routes and the basemap |
| API | Docker Compose, API container | Python, FastAPI | Business logic, authentication, file upload and download, serves the built web app and map tiles |
| Authentication | Inside the API | Local accounts, Argon2 password hashing, session cookie | Sign-in and the planner and administrator roles |
| Reservations | Inside the API | FastAPI module | Request, approval, release, In service, history |
| Inventory and Dashboard | Inside the API | FastAPI module | Cores, ports, utilization, loss, search |
| Route planning | Inside the API | NetworkX | Finds routes between two sites across segments |
| Data upload | Inside the API | openpyxl for Excel, KMZ parser | Staging, review and apply of Excel and KMZ files |
| Change history | Inside the API | FastAPI module | Records who changed what, shown with each record |
| Database | Docker Compose, database container | PostgreSQL 18 with PostGIS 3.6 | Stores cores, reservations, history, routes, uploads and users |
| Basemap tiles and fonts | Docker Compose, read-only volume | PMTiles, self-hosted fonts | Map background, mounted into the API container |

## 3. Groups (boundaries to draw)

1. **Browser**: contains the Web app and the Map.
2. **Docker Compose**: contains the API container, the Database and the Basemap volume.
3. **Source files** (outside both): Excel files (Sites, Segments, Reservations) and KMZ route files.

## 4. Connections

| From | To | Label | Notes |
|---|---|---|---|
| Planner | Web app | HTTP | Browser access |
| Administrator | Web app | HTTP | Browser access |
| Source files | Administrator | loaded by | Dashed line. The administrator uploads the files through the web app |
| Web app | API | REST /api | Two-way. Includes file uploads, and KMZ and Excel downloads |
| API | Database | SQL | All data reads and writes |
| API | Basemap volume | mounted read-only | Dashed line. The API serves the tiles to the map |
| API | Web app | serves built web app | Same link as REST /api. The API also hosts the static front end |

## 5. Main flows (for sequence or numbered arrows)

1. **Reservation:** Planner opens the web app, searches Site A and Site B, picks a route and cores, and submits. The API holds the cores in the database as Requested. An administrator approves or rejects in the web app, and the API updates the database and the history.
2. **Data upload:** Administrator selects an Excel or KMZ file in the web app. The API stages the rows, the administrator reviews them, then applies them to the database.
3. **Download:** Planner downloads the KMZ of a route. The API builds the file from the database and returns it through the web app.

## 6. Drawing notes

- Layout top to bottom: actors, browser, Docker Compose.
- Use one colour per group. Use cylinder for the Database and folder for the Basemap volume.
- Draw the API as one box listing its modules. Do not draw arrows between modules.
- Do not show hosting, networking or security infrastructure.

## 7. Mermaid version

```mermaid
flowchart TB
  planner(["Planner"])
  admin(["Administrator"])
  files[/"Excel and KMZ files<br/>Sites, Segments, Reservations, routes"/]

  subgraph browser["Browser"]
    web["Web app<br/>React, TypeScript (Vite), Tailwind CSS<br/>Map: MapLibre GL JS + PMTiles"]
  end

  subgraph compose["Docker Compose"]
    api["API container: Python, FastAPI<br/>Serves the built web app and map tiles<br/>Authentication: local accounts, Argon2, sessions<br/>Reservations: request, approval, release, In service<br/>Inventory and Dashboard: cores, ports, utilization, loss<br/>Route planning: NetworkX<br/>Data upload: staging, review, apply<br/>Change history, KMZ and Excel export"]
    db[("PostgreSQL 18 + PostGIS<br/>cores, reservations, history,<br/>routes, uploads, users")]
    tiles[/"Basemap tiles and fonts<br/>self-hosted, read-only volume"/]
  end

  planner -->|HTTP| web
  admin -->|HTTP| web
  files -.->|loaded by| admin
  web <-->|"REST /api, uploads, downloads"| api
  api -->|SQL| db
  api -.->|mounted read-only| tiles
```

## 8. Prompt to give an AI drawing tool

> Draw an architecture diagram from the spec in sections 1 to 6 of this file. Follow the groups, connections and drawing notes exactly. Do not add components that are not listed. Output a clean, top-to-bottom diagram suitable for a Word or PDF document.
