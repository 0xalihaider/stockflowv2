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
| C-13 | Same item put on two Dispatch Gatepasses, or a gatepass for items whose invoice was cancelled | item not Sold awaiting dispatch | cancel one gatepass | PRD Part 9 §5.2, CC-41 |
| C-14 | Doffing whose rate-card row was changed or whose worker was deactivated meanwhile | missing rate on the doffing date (CC-55) | Owner adds the rate or sets the share to 0 with reason | PRD Part 6 §2.8 |
| C-15 | Two receipts close or over-receive the same processing issue | still at processor / over-receipt % | Owner approves or edits one receipt | PRD Part 7 §3.2, CC-25 |
| C-16 | Same worker advance recovered on two pay entries | advance outstanding < recovery | edit one pay entry; extra becomes advance | PRD Part 11 §7.8, F-43 |
| C-17 | Document of a feature switched off meanwhile | switch off | Owner switches it back on or cancels the entry | PRD Part 4 §4.3 |
| C-18 | Second edit of the same entry from another device | version check (CC-69) | reload and retry | SYNC-03, SYNC-12 |
| C-19 | Field hidden for the author meanwhile, value typed offline | field rule | server keeps the default / stored value; Owner reviews | PRD Part 4 §4.2 |

## Resolution rules

- The conflict inbox lists: document, device, user, business date, server reason, dependants waiting.
- Resolutions are normal audited documents (edit or cancel). There is no "force push" and no silent drop.
- Dependants of a rejected document stay queued until it is resolved; they may then be rejected themselves (e.g. a Sizing Output whose Sizing Input was cancelled).
