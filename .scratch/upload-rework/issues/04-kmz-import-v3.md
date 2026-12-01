# 04 KMZ import box v3 additions

Type: task
Status: resolved (dev 97a437d, main 5abad26)
Blocked by: none (owner 27 Nov 2026: "same" = exact match, shape equal to ~10 cm, same rule as the KMZ routes card)

Add to the built import box: line end distances and km vs Excel ("km differs" over 10 %), duplicate flag across
folders, "closest" name suggestion with Accept, "same" for routes identical to the stored one.
Done when: pytest for end distance, duplicate and closest; e2e for Accept.

Reworked 27 Nov 2026 as v4 (owner): To check / Ready / Skipped, no KMZ distances, no Confirm step, suggest-by-location
endpoint removed. dev 099142c, 92c3778; main 26f2e99.
