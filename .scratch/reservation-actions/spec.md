# Reservation actions decided once (architecture candidate 5)

Status: done, committed 4069c9c.

Origin: `/mattpocock-skills:improve-codebase-architecture` review, see `.scratch/upload-pipeline/architecture-review.html`
(candidate 5). Candidates 1-4 are done (capacity.py, upload pipeline, CLI loaders in `.scratch/cli-loaders/spec.md`;
4 folded into 2).

## Goal

The reservation module decides, per reservation and per viewer, which actions are allowed. The API's 403/409 checks
and the web's buttons read that same answer, so a button never leads to a refusal and a refusal never hides behind a
missing button.

## What exists today (dev, checked 23 Nov 2026)

### Stale rule (database)

- `api/alembic/versions/0001_baseline.py:307-338` `reservation_state_v`: `status` (pending, approved, ended, rejected,
  withdrawn), `last_event`, `stale_since` (later of first approval, or planned date for an imported dated reservation,
  and the last keep) and `is_stale` = approved, last event not `release_requested`, `stale_since + 3 mons` before
  today in Asia/Kuala_Lumpur (line 314). Migration 0007 only renamed `last_reason` to `last_remarks`; the rule is
  unchanged since baseline.

### Server guards (api/app/reservations/service.py)

Each write locks the row (`_lock`, line 230) and checks inline:

| Action | Router guard | Service checks | Lines |
|---|---|---|---|
| withdraw | any user | planner only (403, admin not allowed); pending (409) | 352-360 |
| keep | any user | own or admin (403); approved; no release waiting; `is_stale` (409) | 363-373 |
| request-release | any user | own or admin; approved; no release waiting; cores held (400) | 397-409 |
| approve | admin | pending | 414-419 |
| reject | admin | pending | 422-428 |
| release | admin | approved (no need for a release request); cores held | 431-440 |
| decline-release | admin | approved; release waiting | 443-450 |
| correct | admin | approved; undated imported cannot get a date; customer exists | 453-467 |
| assign | admin | approved; cores within `remaining`; same segment; Available | 470-491 |

Read side derives the same states again:

- `_awaiting` (line 151): pending = "approval", approved + `release_requested` = "release". Sent as
  `ReservationOut.awaiting`.
- `APPROVALS_WHERE` (line 79) and `NEEDS_REVIEW_WHERE` (line 80) repeat the "release waiting" test in SQL.
- `needs_review` (line 215-217) builds the "Stale ... Keep it or request release." text from `stale`.

### Inventory side (api/app/inventory/service.py)

- `CORE_SQL` line 57 reads `st.is_stale` and `st.stale_since` for each held core.
- `_holder_state` (line 282-289) maps the view to a third vocabulary: `requested`, `approved`, `release_requested`
  (`Holder.state`, `api/app/inventory/schemas.py:66`).
- `_holder` (line 292-307) sends `stale`, `stale_since`, `state`, `is_mine`.

### Web rebuilds "may do X"

- `web/src/components/CoreDrawer.tsx:85-93`: `canRequestRelease = (is_mine || admin) && state === "approved"`,
  `canKeep = canRequestRelease && holder.stale`, `canRelease = admin && state === "release_requested"`.
- `CoreDrawer.tsx:98-103` `releaseRequestedCores`: Holder has no requested-cores list, so an admin's Release
  fetches every reservation to find them.
- `web/src/components/reservations/ReservationCard.tsx:62-79`: Withdraw = own and pending; Keep / Request release =
  (own or admin) and approved and not awaiting release, Keep also needs `stale`.
- `web/src/components/reservations/Approvals.tsx:76-90`: Release/Decline when `awaiting === "release"`, else
  Approve/Reject (the list is pending or release waiting, from the API).
- Assign: `CoresTable.tsx` shows it on unassigned rows when `onAssign` is passed (admin); `AssignDialog.tsx:47`.
- Correct: no web screen calls `/correct` today (API only).
- `web/src/lib/status.ts:55-67` `EVENT_WORD`: display words for the 10 event types (history lines). Labels only; it
  does not gate any action.

### Known disagreements found

1. Admin Release: the API allows an admin to release any approved reservation directly; the drawer and Approvals
   show Release only when a release is requested.
2. Three state vocabularies: `status` + `last_event` (view), `awaiting` (ReservationOut), `state` (Holder).
3. The stale wording ("no approval or keep for over 3 months") is written in three places: service.py:370,
   ReservationCard.tsx:125, Approvals.tsx:122.

### Tests

- `api/tests/test_reservations.py:246, 283-302` (keep 409 when fresh, 403 for another planner, stale review list),
  `456-484` (holder endpoint, stale flags).

## Decisions so far

Round 1, confirmed by the owner 23 Nov 2026:

1. `ReservationOut` and `Holder` get `actions: list[str]`, built for the viewer. Names are the URL slugs: `withdraw`,
   `keep`, `request-release`, `approve`, `reject`, `release`, `decline-release`, `correct`, `assign`.
2. One function `allowed_actions(row, user) -> dict[action, refusal | None]` in `reservations/service.py`. Writes
   call it after `_lock` and raise the refusal (same 403/409 codes and messages as today); reads send the allowed
   names. Checks that need the request body (cores held, customer exists, `remaining`, undated-import date) stay in
   each action.
3. Admin Release without a request stays allowed: `actions` lists `release` for an admin on any approved
   reservation, so the drawer shows Release on any held core for an admin. When no release is waiting, Release
   opens the Release box (decision 16), which shows "No request" when none is waiting.
4. The 3-month stale rule stays only in `reservation_state_v`; Python reads `is_stale`. One test on the boundary day.
5. `EVENT_WORD` (status.ts) stays as is: display words, out of scope.
6. `correct` and `assign` are in `actions`. The Assign row is gated on `actions`. No Correct screen in this change.

Round 2 (owner, 23 Nov 2026):

10. An admin gets `release`, never `request-release`: `allowed_actions` refuses `request-release` for an admin
    (403 "Admins release directly"). Add it back only if a need shows up.
9.  `Holder` gets `release_requested_cores: list[int]`; `releaseRequestedCores` in CoreDrawer.tsx (fetch of every
    reservation) is deleted.
11. Keep stays allowed for the own planner or an admin.
12. `Holder.state` and `ReservationOut.awaiting` stay as display fields only (pill, waiting text, Approvals row
    kind); no button reads them.
13. Tests: one table test over `allowed_actions` (states pending, approved, approved+stale, approved+release
    waiting, ended, rejected, withdrawn x viewers own planner, other planner, admin); one stale boundary-day test;
    existing refusal tests in `test_reservations.py` keep their codes; one Playwright check of the Release box (decision 16:
    requested cores ticked, "Stays held" names an unticked core).
8.  Planner picks, admin adjusts: Request release keeps its pick-cores step (planner ticks cores); admins never
    request (see 10).
16. One Release box is the only way to release, opened from Approvals (Release), the reservation card (admin's
    Release) and the core drawer (admin's Release). It lists every core the reservation holds, grouped by segment,
    with a tick box each. Requested cores start ticked when a request is waiting; with no request nothing starts
    ticked and the box shows "No request" at the top. Before Confirm it shows "Release: N cores" and
    "Stays held:" with each unticked core by segment. Confirm release / Cancel. Cores left held stay on the
    reservation; the planner may request again. Decline stays in Approvals only. This replaces the drawer's
    one-core release and the inline warning in decision 3 and in 14.
17. `request-release` takes optional `remarks` (blank = NULL), stored on the `release_requested` event, shown in the
    Release box and in history. No schema change (`reservation_events.remarks` exists).
18. Unassigned counts show in the Release box as their own line in the segment group ("4 not assigned"). When the
    release frees every named core, the summary adds "Also ends: 4 not assigned, A - B" (the view ends the
    reservation, and its count with it). A count-only reservation shows only that line with one tick box. No API
    change.
19. UI wording in the box and buttons is short words and labels, never sentences (owner rule, see memory
    ui-status-short-words): "No request", "Release: N cores", "Stays held:", "Also ends:", "N not assigned",
    "Confirm release", "Cancel". API error messages are unchanged.
15. Docs: CLAUDE.md domain rule (admin direct release with warning; admins do not request release),
    `docs/architecture.md` (`allowed_actions`, `actions` field, Last verified line). Skip `docs/LEARNING.md`.
14. Reservation card: an admin sees a **Release** button (never "Request release") in the same place, same
    pick-cores step, opening the Release box (decision 16).

20. No sentences on a reservation (card, Approvals details, Release box): short labels and values only.
    Card meta: "Planner X · Planned 2026-12-01 (or -) · Imported · Last Approved · 12 d". Chips: "Waiting approval",
    "Release requested", "Stale". Core lines: "A - B: 5, 6, 7 (released)"; count: "A - B: 4 by count · 2 not
    assigned"; "Release requested: 5, 6". Remarks shown as "Rejected: <remarks>" / "Declined: <remarks>".
21. Button labels differ: the planner's is "Request release", the admin's is "Release". Never the same word.

Implementation notes (main chat, 24 Nov 2026):

- `allowed_actions` lives in a new `api/app/reservations/actions.py` (no import of inventory) so
  `inventory/service.py` can use it for `Holder.actions` without an import cycle.
- Add `GET /api/reservations/{rid}` (own planner or admin, 404 otherwise) so the Release box can load a reservation
  from the drawer. That replaces the fetch-every-reservation workaround, so decision 9's
  `Holder.release_requested_cores` is not needed.
- `ReservationOut` gets `release_request_remarks` (remarks of the waiting `release_requested` event) for the box.

Fact noted for the owner: a correction never changes the `reservations` row; each is a permanent insert-only
`corrected` event, screens show the newest value, history shows "Corrected by X; now ..." (new value only).

## Draft round 1 questions

1. Shape of the answer. Recommended: `actions: list[str]` on `ReservationOut` and on `Holder`, the names equal to the
   URL slugs (`withdraw`, `keep`, `request-release`, `approve`, `reject`, `release`, `decline-release`, `correct`,
   `assign`), computed for the viewer making the request. Alternative: one boolean per action.
2. One function decides: `allowed_actions(row, user) -> dict[action, refusal | None]` in the reservation module.
   The write path calls it after `_lock` and raises the refusal (403 or 409, same messages as today); the read path
   sends the allowed names. Checks that need the request body (which cores, customer exists, count within
   remaining) stay in the action. Agree?
3. Admin Release without a request (disagreement 1): keep it as an API-only power, show it in the UI, or refuse it
   (release only after a request)?
4. Stale rule stays in `reservation_state_v` (SQL, one place) and the Python function only reads `is_stale`?
   Moving the 3-month rule to Python would put it in one testable place but every list query uses the view.
5. `Holder.state` and `ReservationOut.awaiting`: keep them for chips ("Release requested", "Waiting for approval")
   and stop using them for buttons, or replace both with one field?
6. `EVENT_WORD` (status.ts) is display text, not action logic. Leave it as is (recommended), or should the API send
   event words?
7. Drawer admin Release (CoreDrawer.tsx:98): add `release_requested_cores` to `Holder` so it stops loading every
   reservation? In scope or not?
8. Correct and Assign: include them in `actions` now (Assign has a UI, Correct has none), or only the actions with
   buttons today?
9. Tests: one table test (state x viewer: own planner, other planner, admin) over `allowed_actions`, plus one check
   that each refusal code is unchanged. Enough?
