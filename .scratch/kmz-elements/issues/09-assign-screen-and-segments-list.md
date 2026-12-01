# 09 Assign screen and Segments list

Type: task
Status: open
Blocked by: 08

UI, per spec "Decisions (24 Nov 2026)" and the mocks agreed 24 Nov 2026.
- One screen after choosing the file: folders with tri-state ticks, open to their elements with their own ticks.
  Route-like lines have a segment dropdown each; other folders a target (Segment / Site / Cluster / -) and colour
  mode. Every dropdown starts on "-".
- Suggested rows: colour and bold plus the word "Suggested" (try a symbol in testing). "Suggest by location" and
  "Accept suggestions" buttons. Apply label counts picked and suggested.
- Segments list (Upload area): search, "No line only" filter, Lines and Other counts, last KMZ file and date, Edit
  opening Edit segment > Map elements.
Done when: e2e covers ticking one element, a suggestion accepted, Apply, and the Segments list filter.

## Decisions (owner, 24 Nov 2026, after the mock review)

- Site pins in a KMZ are never stored. A site's position is always its lat/long in the database. From a KMZ only
  the route lines are drawn on the map. No "Sites in file" section.
- The screen is a box (modal) over the Upload tab, opened from the "KMZ route lines" card ("Import KMZ").
  Steps: Upload, Select, Confirm. No "Done" step: a short message, then the box closes.
- Select: segments found in the file on the left (tri-state tick, lines below each with their own tick and a source
  word: title / suggested / added), map preview on the right (picked solid, suggested dashed, left out dotted).
  A segment that already has a line shows "replaces line". Line count per segment, not "1 line each".
- Not matched: rows with a reason ("no segment", "no title") and an assign dropdown; no checkbox. "Suggest by
  location" button there.
- "Add from file" panel: waiting for the owner's new mock.
- No subtext lines ("Left out unless ...", "Box select ...").
- The map shows the free-core chip once per segment: skip features with `extra_line: true` (ticket 08).
