# Upload pipeline module (architecture candidate 2)

Status: done, committed 7b97b2a, 73c2122, abe5484.

Origin: `/mattpocock-skills:improve-codebase-architecture` session of 21-23 Nov 2026. Candidate 1 (Segment capacity)
is done in commit 7787c7c. The full report with all six candidates is `architecture-review.html` in this folder.
Candidates 3 (CLI loaders call the pipeline) and 4 (protected fields) may fold into this one.

## How to continue

Run the grilling loop (`mattpocock-skills:grilling`) starting with Round 1 below. Use plain language and concrete
examples; the owner asks "explain with example" when an answer is abstract. Do not implement until the owner confirms
shared understanding. Then follow CLAUDE.md delegation (Sonnet for backend code and tests), review diffs, commit only
when asked, on `dev`.

Owner context that matters here:
- The project will be handed over to another team. Prefer plain code and few concepts.
- Data is static: Excel feed plus manual admin edits, no real-time API. The admin wants little effort.
- Visible UI statuses are short words, never sentences.

Leave alone: uncommitted lint work from another session (CODING_STANDARDS.md, web/.oxlintrc.json and several web
files). Not part of this change.

## Facts found (api/app/ingest)

- `uploads.py` (66 lines): insert_upload, lock_staged_upload, finish_upload, require_upload, parse_or_422, ApplyError.
  Already shared.
- `segment_list.py` (379 lines): own `update_segment_field_sql` (casts distance_km to numeric), `_staged_row`, stage,
  load_staged, `_segment_id_order`, `_create_segment`, `_update_segment`. `apply_upload` does lock, load_staged,
  block_reason, evaluate, nested write loop, finish, commit, invalidate_routes. Counts: created, changed,
  protected_kept, skipped.
- `reservation_upload.py` (726 lines): own `update_segment_field_sql` (no cast), SEGMENT_FIELDS = region,
  distance_km, survey_cores; REMARKS = "reservation upload". Row, SegmentItem, Eval; evaluate(db, rows, wins);
  `_staged_row`, `_staged_segment`, `_staged_missing`; confirm; import_state; close_import.
- `site_master/` package: parse, evaluate (load_protected, is_protected, diff_fields), stage, apply (several sheets,
  override, add_only), model (UPLOAD_REMARKS = "site master upload").
- `kmz_router.py`: apply logic sits in the router; the `load_kmz` CLI imports router internals.
- Four routers each repeat upload, rows paging, apply and the ApplyError-to-HTTP mapping. Response models differ per
  kind; web types are generated from them (`npm run gen:api`).
- `tests/test_reservation_upload.py` imports `ru` internals once.

Lifecycle today (each kind repeats each step):

```
             parse  evaluate  stage rows    page rows  apply           finish
site master  own    own       own           own        own + override  shared
segment list own    own       own copy      own        own copy        shared
reservation  own    own       own copy      own        own copy + wins shared
kmz          own    -         summary only  -          in router       shared
```

## Risk found: protection decided by remarks text

`PROTECTED_SQL` (site_master/evaluate.py): an edit counts as "made by an upload" only when `data_edits.remarks` starts
with one of the caller's prefixes. `data_edits` has no source or upload_id column.

- An admin remark that starts with "segment list upload..." makes that dashboard edit lose protection.
- `load_data` writes remarks "data file load", in no list, so CLI-loaded values count as dashboard edits and lock
  those fields against uploads.
- Prefix lists disagree: segment_list passes ("segment list upload", "reservation upload"); reservation_upload passes
  only ("reservation upload"), so a distance set by a segment-list upload counts as protected there; site master
  passes ("site master upload",).

Example: segment-list upload sets AAAA-BBBB distance to 12.0. Later a reservation upload carries 12.4 for the same
segment. The reservation upload sees the 12.0 edit as a dashboard edit and keeps it, so 12.4 is never applied.

## Round 1 (not yet asked to the owner; ask as written)

Q1 How deep. A) shared Upload pipeline module for the steps that are truly the same: staged-rows store (insert raw
rows, count and page by group, load back) and the apply skeleton (lock, load staged, re-evaluate, write all or nothing,
finish, commit, refresh routes); each kind keeps its own parse, evaluate and row writes. B) full adapter interface with
about 8 hooks and one generic router (shallow, wide). C) only remove the copied helpers.
Recommend A.

Q2 Keep one router per kind, made thin (response shapes differ, web types generated); they call the shared module for
rows, apply and error mapping. Recommend yes.

Q3 One segment-field writer (value plus data_edits history, correct casts) for segment list and reservation upload,
replacing the two `update_segment_field_sql` copies. Recommend yes.

Q4 Migration 0008: nullable `data_edits.upload_id`. Uploads and load_data fill it; dashboard edits leave it empty.
Backfill old rows once from the remarks prefix. Remarks stay as they are. Recommend yes.

Q5 Only dashboard edits protect a field (CLAUDE.md: "a field edited in the dashboard is protected from uploads").
Behaviour change: a reservation upload may change a distance set by a segment-list upload; CLI-loaded values no longer
lock. Recommend yes.

Q6 Move KMZ apply out of the router into `ingest/kmz.py`; `load_kmz` imports from there. Recommend yes.

Q7 `load_data` rework (candidate 3) is its own later change. Memory: legacy seed path stays until production.
Recommend yes, later.

Q8 Existing HTTP upload tests stay unchanged and must pass; Q5's intended change gets new tests; one new test file
covers the protection rule directly. Recommend yes.

## Decisions (owner, 23 Nov 2026)

All recommendations accepted: Q1 A, Q2 to Q8 yes (Q7 later). Owner notes and later rounds:

- Q2: URLs stay as they are. No SSRF surface: uploads never fetch a URL.
- Q4: remarks stay optional; the admin never types one for an upload.
- Q9: keep the automatic upload note in history. History rows are written only when a value really changes; the
  shared segment-field writer (Q3) owns that compare (numeric: 12 equals 12.000).
- Q10: site names may be any length, no "-" inside; a segment stays SITE-SITE. Separate small change, after this one.
- Q11: KMZ unpacked size cap 50 MB, refused before staging.
- Q12: commit order 1) migration 0008 + protection rule + tests, 2) segment-field writer, 3) shared pipeline module
  and thin routers, 4) KMZ move and cap. Only commit 1 changes behaviour.
- Q13: `load_data` inserts one `uploads` row per run (kind "data file", status confirmed), like `load_kmz`, and fills
  `upload_id`.
- Q14: migration 0008 backfills: upload notes get `upload_id` from their trailing "#N" (only when that uploads row
  exists); old "data file load" rows link to one new uploads row "data file load, before 0008". Dashboard rows stay
  NULL. Remarks unchanged.
- After tests: commit on dev, push, sync runtime code to main (same pattern as earlier "main: sync runtime code from
  dev" commits), push main.

## Comments
