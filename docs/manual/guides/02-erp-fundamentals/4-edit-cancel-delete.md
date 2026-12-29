# Edit, cancel and delete

| Action | What it means | What stays visible |
| --- | --- | --- |
| **Edit** | The entry was real, but something in it is wrong. | The same number, the old and new values, the reason |
| **Cancel** | The event did not happen, or the entry was made twice. | The entry, marked Cancelled, with who, when and why |
| **Delete** | Not possible for entries, masters or users | |

Both edit and cancel need a **reason** and the right permission. By default the Owner may do both. A Manager may add entries but not
edit or cancel them. The Owner can allow a Manager to edit their own entries on the same day in
[Settings](../../admin/12-8-settings.md).

## How a correction works

StockFlow never rubs out a line in a book.

- **Cancel**: for each line, an opposite line is added. Together they make zero.
- **Edit**: the old lines are reversed, then new lines are written.

Example (DEMO DATA): a sale of 500 metres is corrected to 450 metres.

| Line | Grey cloth |
| --- | --- |
| First save | −500 |
| Edit: the reversal | +500 |
| Edit: the new line | −450 |
| **Total** | **−450** |

**Contract earnings** are the exception. An earning is not reversed. StockFlow adds an **adjustment** for the
difference, so a worker can see why the pay changed.

## When StockFlow refuses

| Message | Why | What to do |
| --- | --- | --- |
| cannot change: already used by ... | A later entry depends on this one. | Cancel the later entries first, newest first. |
| is never edited: cancel it with a reason and enter it again | This kind of entry cannot be edited (list below). | Cancel it, then enter it again. |
| was made by another entry; change that one | It is a child entry. | Change its parent. |
| 2027-01 is locked; the Owner must unlock it first | The Owner has closed that month. | Ask the Owner. The lock can be opened again. |
| changed by ... at ...; reload and try again | Somebody changed it while you had it open. | Open it again and repeat your change. |
| the server refused it; settle it in Sync Conflicts first | The entry is waiting for the Owner. | The Owner settles it. |
| the bill is already paid by another entry; cancel that first | A payment is allocated to its bill. | Cancel that payment first. |

The exact words can differ slightly from screen to screen.

### Example: undo in the right order

You want to cancel a Bora Entry, but its yarn was sent to sizing and a beam came back.

```mermaid
flowchart LR
    A["1. Cancel<br/>Sizing Output"] --> B["2. Cancel<br/>Sizing Input"] --> C["3. Cancel<br/>Bora Entry"]
```

If the beam is already on a loom, cancel the Beam Loading before these. If cloth has been doffed, it is usually better to leave
the entry and correct the present with a [Stock Adjustment](../../inventory/6-8-stock-adjustment.md) (Owner only).

## Entries that cannot be edited

Cancel these and enter them again:

- Pay Worker
- Final Settlement
- Cheque status change (only the Owner cancels one)
- Left Gate tick on a gatepass (only the Owner cancels one)

A Month Lock is neither edited nor cancelled. The Owner opens the month again.

## Before you cancel, ask yourself

1. Did the event really not happen? If it did, edit instead.
2. Is this a **return**? Goods that came back need a Sales Return or a Yarn Purchase Return, not a cancel. The sale did happen.
3. Has anything been paid? Look at the bill first.

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/service.py` (`cancel`, `_may_change`, `_reverse`), `earnings.py`,
  `month_lock.py`, `finance.py`; `manager_edit_own_same_day` in `src/stockflow/domain/settings.py`.
- **Verified** (run): cancel and edit cases in `tests/test_ops_rules.py` and `tests/test_accept_corner.py`.
