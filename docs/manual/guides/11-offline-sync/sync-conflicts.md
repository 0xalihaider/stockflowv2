# Sync conflicts

The server checks every entry again: permission, stock, month lock, duplicate numbers and whether someone else changed the
record first. When it says no, nothing is lost. The entry stays on the PC that made it and waits for the **Owner**.

## Where to find it

A button **Sync conflicts (*N*)** appears at the bottom of the main window. It is shown only when the signed-in user is the
Owner and something is waiting. There is no menu entry.

!!! note "It lists this PC only"

    The refused entry is stored on the PC where it was saved. The Owner must sign in **on that PC** to settle it.
    Other users see only "Needs attention" in the status bar.

## What the window shows

The upper list has one row per entry: Record, Status, Reason, Saved by, When.

| Status | Meaning |
| --- | --- |
| Refused | A rule stopped it. The reason is the server's own message |
| Conflict | The record was changed elsewhere after this copy was taken |
| Needs approval | The person who saved it is deactivated, or the PC has no record of who saved it. It was never sent |
| Waiting on a cancelled entry | It depends on an entry that was cancelled, so it can never be sent |
| Waiting for ... | It is fine, but it waits behind the entry named. Settle that one first |

The lower list compares the selected entry with the server's copy: **This entry** and **On the server**. The server column
is filled only when this PC has downloaded that copy.

## What the Owner can do

Type a **reason** first; it is required and goes to the audit log.

| Button | Use it when | What happens |
| --- | --- | --- |
| **Send again** | The cause is gone, or your version should win | The entry is sent as a new document with your name as approver. On a conflict it starts from the server's version, so **your values replace the other person's** |
| **Cancel entry** | The entry is wrong, or the other version should win | It will not be uploaded. A new entry becomes cancelled here. An edit is dropped and the server's version is downloaded again |
| **Approve and send** | Status is *Needs approval* | It is sent with both names: who saved it and who approved it |

The change takes effect at the next sync, usually within a second or two.

### Correcting a refused entry

- **A document** (Bora Entry, invoice, payment and so on): Edit is blocked while it is refused. Either remove the cause and
  press **Send again**, or press **Cancel entry** and enter it again correctly.
- **A master** (party, quality, employee and so on): you can edit it on its own screen, then press **Send again**. The latest
  version is sent.

## Common reasons and answers

| Reason | Usual cause | Answer |
| --- | --- | --- |
| Another PC already used this entry number | Two PCs without PC codes were offline together | The number cannot be changed: cancel the entry and enter it again. Then set [PC codes](daily-use.md#numbers-on-paper-and-the-pc-code) |
| Changed by *name* at *time* | Two people edited the same record | Compare the two columns. Keep one: send again, or cancel |
| Stock would go below zero | The goods were used on another PC first | Find the other entry. Usually cancel this one |
| The month is locked | The entry date is in a closed month | Unlock the month and send again, or cancel and use another date |
| Your role cannot add or edit | Permission was taken away after the entry was saved | The Owner sends it again if it is right |
| Cannot change: already used by ... | A later entry depends on this one | Cancel this edit, or undo the later entry first |
| The server failed 5 times | A fault on the server, not in your entry | Keep the entry. Contact support, then **Send again** |

The month, stock and permission wording above is shortened; the screen shows the server's full text.

## Example (DEMO DATA)

1. PC A and PC B are offline. Both open the party *Demo Yarn Traders* and change the phone number.
2. PC A comes online first. Its change is accepted.
3. PC B comes online. The server answers "conflict", because PC B started from an older version.
4. The Owner signs in on PC B and opens **Sync conflicts (1)**. The two numbers are side by side.
5. PC A's number is right. The Owner types "PC A has the new number" and presses **Cancel entry**.
6. PC B downloads the party again and shows PC A's number.

## Source and verification

- `src/stockflow/services/conflict_service.py`: `ConflictService.list_open`, `ConflictService.held`,
  `ConflictService.resend`, `ConflictService.cancel`, `ConflictService.approve`
- `src/stockflow/ui/pages/conflicts.py`: `ConflictsDialog`
- `src/stockflow/services/ops/service.py`: `DocumentService._may_change`, `on_cancel()`
- `src/stockflow/services/masters.py`: `MasterService.update` has no such block, `on_cancel()`
- `src/stockflow/infrastructure/db/migrations/0016_live_books.sql`, `0056_superseded_line.sql`: refused entries do not count
- `supabase/migrations/20270142000000_edit_safety.sql`: `sf_save_document()`
- **Verified by running**: `tests/test_conflicts.py`, `tests/test_two_pcs.py`. The table of reasons is **inferred** from
  the checks in the code; not every message was produced on a real server.
