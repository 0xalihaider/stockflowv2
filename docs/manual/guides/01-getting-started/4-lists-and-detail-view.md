# Lists and Detail View

## Working with a list

Every list has the same tools above it.

| Tool | Use |
| --- | --- |
| **Search** | Type part of any shown text. The list keeps only matching rows. |
| **From / To** | Limit the list to a range of dates, where the list has a date. |
| Drop-down filters | For example "Status: all". Choose one value to see only those rows. |
| **Columns** | Tick which columns are shown. The choice is not remembered for the next time. |
| Column heading | Click to sort. Click again to turn the order round. |
| Totals line | Under the list: the number of rows, and the sum of the number columns. |
| **Excel**, **PDF**, **Print** | Send the rows you see to a file or a printer. |

The three output buttons are available only when the whole list has been loaded. Fields that are hidden from you are left
out of the list, the totals, the files and the prints.

An empty list says how old this PC's copy is: "Only what is on this PC is listed. Last full download: ...". If somebody
made a record on another PC, it appears here after both PCs have synced.

![Grey cloth stock as a list with filters](screenshots/inv_grey_cloth_stock.png)

## The Detail View

Click a row to open its **Detail View**: one window with everything about that record. It is for reading. Changes are
made with its buttons.

![Detail View of a Bora Entry](screenshots/bora_entry_detail.png)

| Tab | Shows |
| --- | --- |
| **Summary** | The fields of the record and their values |
| **Lines** | The rows inside the entry, such as yarn lots or beams |
| **Effects** | What the entry wrote in the books: stock, ledger, cash, worker |
| **Linked entries** | Entries before and after this one. Double-click one to open it. |
| **Attachments** | Photos and PDF files. Double-click to open. |
| **History** | Who created or changed it, when, the old and new value, and the reason |

| Button | Use | When you see it |
| --- | --- | --- |
| **◄ Prev** / **Next ►** | The previous or next row of the list you came from | Always |
| **Print / PDF** | Saves the shown details as a PDF file | Always |
| **Edit** | Puts the record in the form | You may edit it, and it was opened from its own screen |
| **Cancel entry** | Asks for a reason and cancels the entry | You may cancel it |
| **Pay** | Opens Make Payment for this bill | It has a bill, and you may make payments |
| **Than Tools** | Opens [Than Tools](../../inventory/6-6-than-tools.md) for this than | It is a than, and you may use the tools |

A cancelled record shows a red band across the top.

!!! tip "The Effects tab is the best teacher"
    If you wonder what an entry does, save one in the training copy and open **Effects**. It shows the exact lines that
    the entry wrote. See [Training](../training/index.md).

**Attachments** made on another PC show the status "On the server". Such a file is downloaded when you open it, and is kept
on this PC afterwards. Without internet you see only the files that are already here.

In stock screens a click shows where the figure comes from. From there you can go to the
[Stock Movement History](../../inventory/6-10-stock-movement-history.md) and open the entry behind each line.

## Source and verification

- **Verified** (source read): `src/stockflow/ui/list_view.py`, `src/stockflow/ui/pages/detail_view.py`,
  `src/stockflow/ui/freshness.py`, `src/stockflow/services/detail_service.py`, `src/stockflow/services/receipts.py`.
- **Not verified**: printing on a real printer.
