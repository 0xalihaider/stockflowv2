# ADR-0002: Conflicting entries from several PCs, and offline users

- **Status:** Accepted (project owner approved the plan, 17 Dec 2026)
- **Extends:** ADR-0001

## Context

Several PCs can work offline at once (EQ-03), and offline login is allowed (EQ-06). Two questions follow: what happens when two people enter the same thing, and what a deactivated user can still do.

## How two entries for the same thing are resolved

The server is the single referee. Nothing is merged automatically and nothing is deleted (SYNC-08, SYNC-09).

| Case | Result |
| --- | --- |
| The same document sent twice | Same `client_doc_id`, saved once (SYNC-03) |
| Both PCs online | The server locks the record; the first is saved, the second is refused at once |
| Both offline | Both save locally. At sync the first to **arrive** is accepted; the second goes to Sync Conflicts with the reason |

Example: two users, both offline, sell than TH-0501. The first PC to sync is accepted. The other invoice is refused because the than is already sold. The Owner cancels it, or changes the thans and resends it as a new document with a new `client_doc_id`.

- **Refused for certain:** than sold twice, beam loaded twice, same loom, date and shift, reused lot or beam number, stock going negative, locked month, old version of a master.
- **Only warned as a possible duplicate** (not in the PRD): the same supplier bill, payment or expense typed twice, or one physical roll doffed twice. The software cannot know these are one event.

## Decisions

1. **A resend reports the first answer.** `duplicate` carries `original_status`; only `applied` counts as saved (SYNC-21). Built.
2. **Entries upload under their author.** The outbox records the author; each user has their own saved session. An entry whose author is inactive or not permitted waits for the Owner, who approves it (both names audited) or cancels it (SYNC-22). Not built.
3. **PC duties.** The Owner can assign each kind of document to one PC. Settings: off; while offline only (default); always. "Offline only" stops two offline PCs from clashing, but an online PC can still clash with the assigned offline PC. "Always" closes that too (SYNC-23). Not built.
4. **Refused documents do not count.** They leave local stock and money totals until resolved, and documents that depend on them wait (SYNC-24). Not built.
5. **Possible-duplicate warnings** on documents the server cannot refuse (SYNC-25). Not built.
6. **Offline login lasts 3 days** since the last online sign-in (setting). An online PC removes a deactivated user's offline login (SYNC-20). Not built.

## What stays true

- A PC that never connects cannot learn of a deactivation. Until the limit expires, that user can open it and view or enter data. Those entries reach the server only if the Owner approves.
- The first entry to arrive wins, even if the other was typed earlier. The Owner corrects this in Sync Conflicts.
- A gatepass or invoice may already be printed when its document is refused.
- Until decision 2 is built, do not use one PC's queue with more than one user.

## Not chosen

A factory network server that lets PCs share data without internet. It prevents more clashes but is a large change to ADR-0001. It stays a later option.
