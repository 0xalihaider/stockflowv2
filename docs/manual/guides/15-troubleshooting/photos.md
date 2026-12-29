# Photos and receipts

A photo or PDF is stored on the PC first. It uploads after its entry has reached the server. On another PC it is downloaded only
when someone opens it. Then it stays there and opens offline too.

## A photo could not be uploaded

- **Symptom:** "1 photo(s) could not be uploaded".
- **Diagnose:** open the entry's Detail View, tab **Attachments**, and look at the status. The exact reason is stored in the
  local database; support can read it.

| Reason | Meaning | Repair |
| --- | --- | --- |
| "the file is missing on this PC: …" | The stored file was moved or deleted, or the database came from another PC's backup | Restore the file from a backup, or attach the picture again |
| "PERM: this file cannot be attached" | The person has no right to add or edit on this screen | The Owner corrects the right |
| A number and the server's text, such as `413: …` or `403: …` | The storage refused the file | Support checks the bucket and its rules |

- **Safe repair:** remove the cause, then close and start StockFlow. Refused photos are tried again at every start.
- **Do not:** delete files in the `attachments` folder.
- **Who:** the user or the Owner; support for storage errors.

## A receipt is missing on another PC

- **Symptom:** the entry is there, but **Attachments (0)**, or "Server not reachable: only files on this PC are listed."
- **Causes:** this PC is offline; the photo has not uploaded from the first PC; the first PC's user has not signed in since;
  no photo was attached; your role may not see this screen's files.
- **Diagnose:** open the entry on the PC where it was made. Is the photo there, and is it uploaded?
- **Safe repair:** bring both PCs online, with the person who attached the photo signed in on the first one. Then open the entry
  again.
- **Who:** the user.

## A receipt does not open

| Message | Cause | Repair |
| --- | --- | --- |
| "… is not on this PC and cannot be fetched now" | Offline, or signed in without the server | Go online, sign in again, open again |
| "… cannot be shown: cannot reach server" | The connection broke | Try again |
| "… cannot be shown: it is missing on the server or you may not view it" | The file is gone, or your role may not see it. The server does not say which | Ask the Owner to open it. If the Owner cannot either, look on the PC that made it, then in the copy of the storage |
| "… cannot be shown: photo: the downloaded file is damaged; try again" | The download was not complete. It was not kept | Try again |
| "… cannot be shown: the file is damaged" | The file on this PC is not readable | Support: put that one file aside, so that it is downloaded again |
| "No program on this PC opens PDF files" | No PDF reader | Install one |

## A photo cannot be attached

| Message | Repair |
| --- | --- |
| "photo: this file is not a picture or a PDF" | Use JPG, PNG, WebP, BMP or PDF |
| "photo: this picture could not be converted" | Open it in a picture program and save it as JPG |
| "photo: the PDF is larger than 5 MB" | Scan with a lower quality, or split it |
| "photo: the file is larger than 5 MB" | Make the picture smaller |
| "photo: the file could not be read" | Copy it from the phone or USB drive to the PC first |

Pictures are made smaller and saved as WebP. Keep the paper receipt until you have seen the photo in the entry.

## Source and verification

- `src/stockflow/sync/uploads.py`, `services/receipts.py`, `infrastructure/images.py`, `ui/pages/detail_view.py`,
  `ui/attach_photo.py`
- `supabase/migrations/20270101000000_attachments.sql`
- Older reports that say a synced receipt cannot be viewed are out of date: the download on demand is in the code
