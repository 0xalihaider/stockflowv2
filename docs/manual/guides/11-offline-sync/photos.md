# Photos and receipts

You can attach a photo or a PDF to an entry, for example a supplier's bill. It works without internet.

## Where a photo can be attached

Bora Entry, Sizing Output, Receive from Processing, Sales Invoice, Other Sales, Dispatch Gatepass, purchase bills, Receive
Payment, Daily Expenses, the signed copy of a Payment Invoice, and the Employee and Design masters.
The Make Payment form has no photo field, although the server would accept a file for a payment.

## What happens to the file

```mermaid
flowchart TD
    A[Choose a picture or PDF] --> B{Picture?}
    B -->|yes| C[Turn upright, shrink to 1600 px, save as WebP]
    B -->|PDF| D[Keep as it is, 5 MB at most]
    C --> E[Kept in this PC's attachments folder]
    D --> E
    E -->|you press Save| F[File queue: Not yet uploaded]
    F --> G{Is its entry on the server?}
    G -->|no| F
    G -->|yes| H[Upload, then link to the entry]
    H --> I[Uploaded]
    H -->|refused| J[Upload failed]
```

- **WebP** is a picture format that makes small files. The longer side becomes 1600 pixels at most, at quality 80.
  The camera's hidden data, such as the place where the photo was taken, is not copied.
- You can pick JPG, JPEG, PNG, WebP, BMP or PDF. Your original file is not changed.
- The limit is 5 MB: for a PDF as it is, for a picture after it was made smaller.
- **Save** waits while a picture shows "Preparing...".
- The entry never waits for its photo. The photo waits for its entry.
- After the upload the file also stays on this PC, so it still opens offline.

## Status of a file

Open the entry and choose the **Attachments** tab.

| Status | Meaning |
| --- | --- |
| Not yet uploaded | In the file queue |
| Uploaded | On the server and linked to the entry |
| Upload failed | The server refused it, or the file is missing on this PC |
| On the server | Added on another PC. Double-click to download and open it |

The queue count in the status bar counts entries, not files. A photo can still be waiting when it says 0. Check the
Attachments tab if a receipt matters.

## Photos from other PCs

Only the **list** of files is fetched when you open an entry. A file is downloaded when you open it, and is then kept on this
PC for offline use. If the server cannot be reached you see "Server not reachable: only files on this PC are listed."
The program checks each download; a damaged one is not kept. You see a file only if your role may view that screen.

## When an upload fails

1. Check that you are online and that the entry itself says **Synced**.
2. Close StockFlow and open it again. Failed files are tried once more at each start.
3. If it fails again, tell support. The program stores the reason in this PC's database, but **no screen and no log line
   shows it** (known limit). Usual reasons: your role may not add or edit that kind of entry, the file is over 5 MB, or the
   file is missing on this PC because the attachments folder was cleaned.
4. For a missing file, restore a backup. See [Backup and restore](../backup-restore/index.md).

!!! warning "Do not clean the attachments folder"

    A photo that is not uploaded yet exists only there. Backups include this folder.

## Source and verification

- `src/stockflow/infrastructure/images.py`: `prepare()`
- `src/stockflow/ui/attach_photo.py`: `AttachPhoto`; `src/stockflow/ui/pages/operations.py`,
  `src/stockflow/ui/pages/finance.py`, `src/stockflow/services/masters.py`: which forms have `photo=True`
- `src/stockflow/sync/uploads.py`: `queue()`, `upload_pending()`, `requeue_failed()`
- `src/stockflow/services/receipts.py`: `remote_paths()`, `download()`, `remember()`
- `src/stockflow/ui/pages/detail_view.py`: `DetailView.open_attachment`
- `supabase/migrations/20270101000000_attachments.sql`, `20270191000000_attachment_kinds.sql` and the later migrations that
  add kinds: which screens accept a file
- **Verified by running**: `tests/test_images.py`, `tests/test_uploads.py`, `tests/test_receipts.py`. **Not verified** in
  this work: an upload to a real server.
