# Conflict Catalogue

Conflicts arise when two devices (or one device and a server-side change) act on the same thing while one was offline. Whether more than one device may write offline is EQ-03; this catalogue is needed either way because permission and month-lock changes can also reject uploads.

| # | Conflict | Detected by server | Owner's resolution | Rule |
| --- | --- | --- | --- | --- |
| C-01 | Same than sold on two invoices | than not In stock | cancel one invoice (or replace thans) | BR-50 |
| C-02 | Same beam loaded on two looms | beam not Ready | cancel one Beam Loading | BR-25 |
| C-03 | Second production row for loom + date + shift | unique (loom, date, shift) | cancel or edit one | BR-27 |
| C-04 | Bana/tana issue makes lot negative | balance check | edit quantity / choose another lot | INV-05 |
| C-05 | Lot No or Beam No reused | unique constraint | edit number | INV-07 |
| C-06 | Sale pushes buyer over a Block credit limit | F-27 at server | Owner override with reason, or cancel | FIN-33 |
| C-07 | Allocation exceeds bill balance (bill paid elsewhere) | allocation check | edit allocation; excess becomes advance | FIN-06/07 |
| C-08 | Business date in a month locked meanwhile | month lock | Owner unlocks or entry is re-dated by edit | BR-11 |
| C-09 | User's permission revoked meanwhile | permission check | Owner re-enters or approves | PERM-E5 |
| C-10 | Master edited on two devices | stale version | Owner chooses fields; saved as new version | SYNC-10 |
| C-11 | Party deactivated meanwhile | inactive party | Owner reactivates or edits entry | BR-07 |
| C-12 | Offline document number clash | depends on EQ-02 | depends on EQ-02 | SYNC-13 |

## Resolution rules

- The conflict inbox lists: document, device, user, business date, server reason, dependants waiting.
- Resolutions are normal audited documents (edit or cancel). There is no "force push" and no silent drop.
- Dependants of a rejected document stay queued until it is resolved; they may then be rejected themselves (e.g. a Sizing Output whose Sizing Input was cancelled).
