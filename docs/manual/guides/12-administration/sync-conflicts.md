# Sync Conflicts

A **sync conflict** is an entry that was saved on a PC but that the server did not accept. Nothing is lost. The entry waits until the Owner decides.

The button **Sync conflicts (n)** appears in the status bar only for the Owner, and only when something waits.

## Why entries land here

| Status | Meaning | Example |
| --- | --- | --- |
| Refused | The server said no | The stock was already sold from another PC, or the month is locked |
| Conflict | Somebody else changed the same record first | Two people edited one party |
| Needs approval | The author is no longer active, or is unknown | A worker left before the PC was online |
| Waiting for … | It depends on another entry in this list | A payment for a bill that was refused |

## Settle one

1. Open the list and select the entry. The lower table compares **This entry** with **On the server**.
2. Read the reason.
3. Fix the cause if you can. For example, correct the stock first, or edit the entry on its own screen.
4. Type a **Reason**.
5. Press one button.

| Button | What it does | Use it when |
| --- | --- | --- |
| Send again | Sends the entry as it stands now, as a new request | The cause is fixed |
| Cancel entry | The entry will not be uploaded | It was wrong, or was entered twice |
| Approve and send | Sends the entry of an inactive or unknown author | You checked that it is genuine |

It takes effect at the next sync. The decision and the reason are recorded.

!!! warning "Settle the first entry first"

    Entries marked "Waiting for" cannot be cancelled on their own. Settle the entry they wait for.

!!! warning "Conflicts belong to a PC"

    The list shows entries kept on **this** PC. The Owner must open it on the PC where the entry was made.

## Avoid conflicts

- Give each PC its own PC code, so that two PCs never use the same number.
- Let one PC do one kind of work, or use the PC duties in Settings.
- Sync before and after working offline.

See [Offline work and sync](../offline-sync/index.md).

## Source and verification

- **Verified** by reading: `ui/pages/conflicts.py`, `services/conflict_service.py`, `ui/main_window.py`; `sf_approve_entry` and `sf_record_resolution` in the server migrations.
- **Inferred**: "Approve and send" does not work for a payment invoice, because the server function has no branch for it.
