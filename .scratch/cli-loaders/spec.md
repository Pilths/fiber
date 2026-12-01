# CLI loaders call the Upload pipeline (architecture candidate 3)

Status: done (committed 488ccae and earlier).

Origin: `/mattpocock-skills:improve-codebase-architecture` review, see `.scratch/upload-pipeline/architecture-review.html`.
Candidate 2 (upload pipeline) is done: dev 7b97b2a..abe5484, main d5b78d2. Candidate 4 (protected fields) was
mostly absorbed by it: protection is now `data_edits.upload_id IS NULL`.

## Already done by candidate 2

- `load_kmz.py` is a thin command over `api/app/ingest/kmz.py`; the KMZ router no longer imports CLI internals.
- `load_data` records one `uploads` row per run (kind `data_file`) and fills `upload_id` on its history rows.

## What is left (api/app/load_data.py)

`load` already stages and applies sites (site master), segments (segment list) and reservations with the Upload tab
code. Its own extra parts:

- `survey_counts`: reads the Segments sheet a second time for "Verified cores" (old header "Surveyed cores") and
  "Total cores", splits the Link itself (`partition("-")`, not `split_nodes`), and writes `survey_cores` /
  `cable_size` with its own UPDATE and its own protection rules (survey_cores only when empty; cable_size unless a
  dashboard edit exists). Not staged, no row statuses, does not use `write_segment_field`.
- `problems` / `reservation_problems`: own SQL to print problem rows; could read the pipeline's staged rows.
- `_cell` / `_count`: own cell helpers.

Key gap: Verified cores and Total cores can be loaded only from the command line. The web Segment list upload does not
read them.

## Decisions (grilled and confirmed by the owner, 23 Nov 2026)

1. The Segment list upload (web and CLI) reads `Verified cores` (old header `Surveyed cores` also accepted) and
   `Total cores`, matched through `hkey`. `Core secured` stays a Reservation-sheet header only. Delete
   `survey_counts`, `_cell`, `_count` and `SELECT_CABLE_SIZE_EDIT` from `load_data.py`. Add `cable_size` to
   `segment_fields.FIELD_TYPES`. A value that is not a whole number, or a Total cores of 0, makes the row Needs
   review; never guess.
2. Normal protection rule: an upload may change a value that no dashboard edit set; a dashboard-edited value is
   kept (counted as protected_kept), same as Distance/Route/Section today.
3. Setting or raising `survey_cores` runs `add_cores` in the same step, for new and existing segments.
4. Lowering `survey_cores` below the core rows that already exist blocks only that change, with the note
   "cannot lower below the N cores that already exist" (same as the Reservation upload). Other fields on the row
   still apply.
5. Verified cores above Total cores (file value, or the DB value when the file cell is blank) makes the row Needs
   review.
6. CLI: one reader prints problems from `upload_rows` (both status shapes: `status` and reservation `row_group`),
   plus blocked changes. Exit 1 when any row is Needs review or Rejected or any change is blocked; Ready rows still
   load.
7. Web preview (`SegmentListUpload.tsx`): `FIELD` labels `survey_cores: "Verified cores"`,
   `cable_size: "Total cores"` in the Changes list; two narrow number columns Verified cores and Total cores so a
   new row's counts show.
8. One test file: count set on a segment with none (and core rows added), dashboard edit kept, lowering blocked.
9. Docs: CLAUDE.md (`load_data` command line, "Segment list upload" domain rule) and `docs/architecture.md` (data
   flow, Last verified line). Skip `docs/LEARNING.md`.
10. Out of scope: legacy seed path (seed.py, excel_check, parse_workbook), KMZ, template writers.
