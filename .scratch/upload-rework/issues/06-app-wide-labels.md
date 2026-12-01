# 06 App-wide labels: Registered cores, Cluster, Distance, "-" for empty

Type: task
Status: open
Blocked by: none

Owner answers 26 Nov 2026 (spec.md answers 1, 2, 3, 13). The new Upload screens already use these labels; the rest
of the app does not yet.
- "Verified cores" / "Core verification" / "not verified" become "Registered cores" / "not registered" in every
  screen, message and doc, including CLAUDE.md. DB column `segments.survey_cores` and API field names stay.
- Section shows as "Cluster" everywhere (Inventory panels, uploads, templates' visible headers stay readable by
  the parser: keep "Section" accepted as an upload header).
- "km" labels become "Distance" ("12.4 km" values).
- A segment with no registered count shows "-" in tables, Inventory included.
- CLAUDE.md: Remarks line updated for Edit segment (no Remarks field).
Done when: grep finds no visible "Verified cores", "not verified" or "Section" label in web/src; e2e updated.
