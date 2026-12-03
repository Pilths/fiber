# Known e2e test gaps

Specs in `web/e2e` that fail on the 3 Dec 2026 UI because the spec is out of date, not because the feature is broken (unless noted). Most of the UI changes came in commit `a228517` ("core details show requested and approved times… paste ports and KMZ group move removed"), which did not update the specs. Baseline run on 3 Dec 2026: 77 passed, 13 failed, 3 did not run.

Fixed on 4 Dec 2026: the `editSegment` helper (`web/e2e/helpers.ts`) now uses the Segments list name `A-B`; the two paste-ports specs were deleted; `admin-edit:104` now uses the label "Verified cores" (not re-run yet).

| Spec | Why it fails |
|---|---|
| `admin-edit.spec.ts` "planner sees no Keep on others' cores and no edit buttons" | Expects a "Reserved by: DEV planner1, reservation #N" line. Core details no longer show it; they show a Planner / Customer / SRF facts grid. |
| `admin-edit.spec.ts` "admin edits segment distance with remarks; the diagram follows; then reverts" | Checked in the browser on 4 Dec 2026 as admin1: the history shows in Edit segment as a table (`data-testid="edit-history"`, columns Date, Field, Change, By, Remark; 11 rows, newest first). The spec reads it as a list (`getByRole("listitem")`, 0 found). The feature works; only the spec is stale. |
| `admin-edit.spec.ts` "admin picks an FDF port in the ports dialog, then puts the old ports back" | Expects the text "FDF902-MOD8-T9-P21 to Not recorded". Core details now show one port block per site end. |
| `customer-mode.spec.ts` "request picker narrows customer mode to one request" | Asserts "Seroja Bank Berhad has one request". The demo seed now gives customers requests round-robin, so Seroja has two. Data assumption, not a UI change. |
| `kmz-edit.spec.ts` "Edit segment: add a folder from KMZ, hide and show it" | The KMZ group move was removed from Edit segment in `a228517`. Needs a rewrite or removal. |
| `kmz-routes-card.spec.ts` "KMZ routes card: upload one route…" | Expects an "Open or close" button on a Segments row. The row expander and the `KmzRoutesCard` import were removed from `SegmentsTab.tsx`; the component is no longer rendered anywhere. Delete the spec, or restore the card. |
| `loss.spec.ts` "a measured core: its Calculated loss and Measured loss in core details" | Expects the list "Measured loss tests, newest first". Core details now show only the latest Measured loss. Decide if the test list should come back (CLAUDE.md says a measurement keeps its test type, date and team). |
| `loss.spec.ts` "admin adds a Measured loss test from core details" | Expects the team ("E2E team") next to the Measured loss value. The UI shows only "7.16 dB". Same decision as above. The Add test button still works. |
| `upload.spec.ts` "reservation workbook: preview, confirm, re-upload shows Already imported" | Preview showed "Reservations to import (0)". Cause not confirmed: probably the target segment `DEV Kuala Lumpur DC-DEV Kuantan Hut` had no free cores after earlier e2e runs (rows go to Needs review when the count is above free cores). Re-run after `seed_dev_demo --reset`. |

Also: every e2e run creates new `e2e<digits>` users. Run `docker compose exec api python -m app.seed_dev_demo --reset` afterwards; it deactivates them.
