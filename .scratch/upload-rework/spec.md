# Upload rework: Segments as master list, Sites, KMZ routes, Reservations

Status: prototype agreed 26 Nov 2026, open questions below. Nothing implemented.

Prototype: branch `pictures`, `mockups/upload-rework/index.html` (commit 26084c9, pushed) and its `shots/`.
Variants A/B/C for reference in `mockups/upload-rework-{a,b,c}/` (A was chosen). KMZ import box:
`mockups/kmz-import-v3/` (02295a4).

## Problem

The Upload tab is a set of cards, one per file type. Each one is a separate flow. The owner wants one place to look
at and change sites, segments and their KMZ routes, and the same flow for admins, planners and vendors.

## Decisions (owner, 26 Nov 2026)

- One rule for everyone: the template is the file the dashboard exports. Download the current data, edit it, upload
  it back. No separate naming checklist.
- Segments are the master list. Sites are a filter, not a parent: a segment has two sites, so a tree would show
  every segment twice. Production will have more than 100 segments, so the list is paged (50 per page) with filters.
- Each segment row expands to a "KMZ routes" card (full table width): Folder, Name, km, File, Uploaded, Export,
  Remove, and "Upload KMZ route" for that segment only. Remove hides the route (history kept); nothing is deleted.
- Bulk paths stay: "Import KMZ" (the v3 import box) for many routes; Download / Upload of segments.xlsx and
  sites.xlsx with a preview of new / changed / same / needs review.
- Reservations stay as a third sub-tab, lower priority (temporary until the import is closed).
- Wording: KMZ drawn lines are "KMZ routes" ("Upload KMZ route", "no route"). The drawn line's title column is
  "Name" because "Route" is already the route label (R1). Section shows as "Cluster" (see open question 2).
  Verified cores shows as "Registered cores" (see open question 1). Sites column "Kind" is "Type".
- Empty values show "-".
- All values centred under their column titles. Names in tables at normal weight. Table body text 14px.
- Layout (variant A): sub-tabs Segments | Sites | Reservations with that tab's actions on the right (one dark
  primary button); filters, table and pager in one bordered block.
- Colours, font, buttons, tables and tabs use only the tokens and classes in `web/src/index.css`.
- UI subagents run on Sonnet (owner, 26 Nov 2026).

## Answers (owner, 26 Nov 2026)

1. Yes: "Registered cores" replaces "Verified cores" / "Core verification" everywhere (app, docs, CLAUDE.md). The
   DB column `segments.survey_cores` and API field names stay.
2. Section is an area like a campus: show it as "Cluster". The DB column `segments.section` stays. Check real
   Excel Section values once they are seen; if they turn out to be cable stretches, revisit the label.
3. "-" everywhere for no registered count, Inventory too (status is never colour alone; "-" is the symbol).
4. All four extras go in: Download KMZ (all or filtered), "same" in KMZ uploads, map in "Upload KMZ route",
   History in Edit segment and Edit site.
5. Sites get bulk Download and Upload too.
6. Vendor scope varies, often bulk: Download KMZ offers all segments or the current filtered list.
7. KMZ folder names are free: no fixed list. A folder may be named after a site pair; when a line has no pair
   title, its folder name may be used as a suggestion (marked suggested, never applied without a tick).
8. Lines are usually drawn one per segment.
9. KMZ import v3 box approved.
10. "Type" on both tabs: yes.
11. Close reservation import confirm is a box like every other confirm (owner left it to Claude): one-time switch,
    optional Remarks, "Close import".
12. Tab name stays "Upload" (owner: fine).
13. Edit segment has no Remarks field, and History has no Remarks column (Date, Field, From, To, By). "km" shows
    as "Distance" (values "12.4 km"; form label "Distance (km)"). Sites columns sit to the left.
    CLAUDE.md says Remarks are optional everywhere: update that line when this is built.

Shareable prototype (private link, owner shares it): https://claude.ai/artifact/4AusAtYgKvGnoaXoYoxtRg

## Existing pieces to reuse

- `api/app/ingest/export_xlsx.py` and `export_router.py` (work in progress, uncommitted): Sites and Segments
  workbook with locked keys that the upload reads back.
- Segment list upload, site master upload, reservation upload, KMZ import box (ticket 09 first version) and the
  KMZ route storage from `.scratch/kmz-elements/` (tickets 08, 09).
- Edit segment and Edit site boxes, protected fields (`data_edits` with no `upload_id`).

## Out of scope

Cores, ports and reservation actions. Clusters screen (removed 24 Nov).

## Owner decisions 27 Nov 2026 (after ticket 04)

- Import KMZ box was too wordy. Rework as actions, not evidence: groups To check / Ready / Skipped, one status word
  per line, one button when needed. Prototype: `pictures` `mockups/kmz-import-v4/`.
- No distance information from the KMZ anywhere (no line km, no end distances, no "km differs"): owner says it
  does not work. Ticket 04's ends / km vs Excel come out when v4 is built.
- Status for a line that replaces the stored route shows as "Route Replaced" (API value stays "replaces route").
