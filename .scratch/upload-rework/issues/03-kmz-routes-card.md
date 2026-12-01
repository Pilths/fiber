# 03 KMZ routes card per segment

Type: task
Status: resolved (dev 1c263da, main 4dd8f17)
Blocked by: none

Expanded row shows the "KMZ routes" card: Folder, Name, km, File, Uploaded, Export, Remove (hide, confirm "Remove
route?", Undo). "Upload KMZ route" opens a box for that segment only: choose file, tick routes, "replaces route",
"Add N routes". Uses the KMZ route storage from kmz-elements ticket 08.
Done when: e2e covers upload of one route to a segment and Remove with Undo; pytest covers hide keeps history.
