# Offline data integrity

Date: 28-12-2026. Evidence: rig, unless said otherwise.

| Question | Answer | Status |
|---|---|---|
| Duplicate upload | Prevented: one `client_doc_id` per save; lost reply and app death gave one copy | Runtime Verified |
| Entry without its parts | One transaction locally, one per document on the server | Local Database and Runtime Verified |
| Child before parent | Child waits; in one queue the order is kept | Runtime Verified |
| Child of another user on a shared PC | Parent waits for its author; a child may be sent first and be refused | Source only, Not Tested |
| Stock | Exact with one writer. **Can be wrong on a second PC** (SYNC-02) | Known Defect, flagged |
| Money | Over-payment refused. **Advance can show as used twice on a second PC** (SYNC-03). The server stays right | Known Defect, flagged for Owner |
| Server records | No case found where offline work made the server's books wrong. Two counts both post: the later wins | Runtime Verified |
| Client ownership | Owner fields uploaded and matched in the all-module run. Known wrong owner of opening waste is not a sync fault (BUG-03) | Runtime Verified |
| Edits, cancels, reversals | Reversal lines matched after sync; 20 types edited and 31 cancelled | Runtime Verified |
| Audit trail | Local audit holds this PC's actions; the server writes its own. Not compared row by row | Partially Tested |
| ID mapping | No temporary IDs | Source Code Verified |
| Safe retry | Yes | Runtime Verified |

## Can a local record disappear before the server has it?

No path was found. A refused or clashing entry stays in the database and the queue. Downloads do not delete and do
not overwrite a record with unsent changes. Cases to know:

- **Resolving by cancel** (Owner, Sync conflicts) removes the entry's effects on purpose; the entry is kept.
- **A rejected entry is not counted** in balances until resolved: the figures differ from the paper on the floor.
- **One disk.** Unsent work exists only on that PC. A daily backup is written to the same disk by default. A dead
  disk or a deleted Windows profile loses it. Point the backup folder to another drive.
- Restoring an old backup brings back an old queue; resends are recognised, but entries made after the backup and not
  yet uploaded are gone (Source only).
- A photo is removed from the PC only after upload and link are both confirmed (source and unit tests).

## Risks for production, in order

1. SYNC-02 and SYNC-03: wrong balances on a second PC that stays in use.
2. Uploading to the real project has never been tried with entries or photos.
3. Manager-role sync with hidden fields: incomplete books on that PC (PD-91), not tested here.
4. No second copy of unsent work.

**Until SYNC-02/03 are fixed:** enter stock counts and supplier or customer money on one PC only, and sync before
doing so.
