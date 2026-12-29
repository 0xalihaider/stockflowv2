# Restore a PC

!!! danger "Restoring replaces the database on this PC"
    Everything saved on this PC after the backup leaves the program. What was already uploaded comes back from the server.
    What was **not** uploaded exists only in the replaced database. Do not restore to undo a wrong entry: cancel the entry
    instead.

## Do you need a restore?

| Situation | Do |
| --- | --- |
| Wrong entry | Cancel or correct it on its screen |
| One entry was refused by the server | [Sync problems](../troubleshooting/sync.md) |
| Lists are empty after a new installation | Usually another server address or Windows account; see [Sign-in problems](../troubleshooting/sign-in.md) |
| "StockFlow cannot open its database …" | Read the reason first: [The program or database does not open](../troubleshooting/startup-database.md) |
| Database damaged | Restore |
| Disk or PC lost | Install, then restore, or only sign in and download again |
| Going back to an older version | [Roll back](../deployment/upgrade-rollback-uninstall.md#roll-back-one-pc) |

On a new PC, if everything had been uploaded, a restore is not needed: sign in online, and the program downloads what the
user may see.

## Before you restore

1. If the program still opens and is online, let it sync until `Not yet synced: 0`.
2. Close StockFlow.
3. Copy the whole folder `%LOCALAPPDATA%\StockFlow` to another disk. This is your way back.
4. Choose the backup: normally the newest one from **before** the problem.

## Restore

There is no Restore button. Use PowerShell with the full path of the file:

```powershell
& "$env:LOCALAPPDATA\Programs\StockFlow\StockFlow.exe" --restore "D:\Backups\stockflow-full-20261229-150602.zip"
```

The file may be a `.zip` backup or one of the `.sqlite3` copies the program makes. A `.sqlite3` copy has no photos; the
photos on the PC stay as they are.

What the program does:

1. Refuses if StockFlow is open.
2. Counts entries that are not uploaded. If there are any, it stops.
3. Checks that the file is a StockFlow backup and that its database is not damaged.
4. Copies the present database to the `backups` folder.
5. Replaces the database in one step, then puts the photos back. It does not delete newer photos.

| Message | Meaning | Do |
| --- | --- | --- |
| "Restored …; the old database is in …" | Done. Note where the old database is | Go to "After the restore" |
| "Failed: StockFlow is open. Close it, then restore again." | The program is running | Close it. Look in Task Manager if you cannot see it |
| "Failed: restore: … entries are not sent to the server yet: sync first, or force" | Unsent entries would leave the program | Sync first. See below |
| "Failed: restore: the database is damaged, so unsent entries cannot be counted: force to go on" | The present database is damaged | Make the copy of step 3 above, then use `--force` |
| "Failed: restore: the database in this backup is damaged" | This backup is not usable | Try the one before it |
| "Failed: restore: this is not a StockFlow backup" or "Failed: File is not a zip file" | Wrong file | Choose the right file |
| "Failed: restore: this backup holds a path outside the attachments folder" | The file was changed by someone | Do not use it. Tell support |

### `--force`

Add `--force` at the end only when:

- the present database is damaged and cannot sync, or
- support has decided that the unsent entries may be left behind.

It does not destroy the old database. That one is kept as `stockflow-before-restore-…` or `stockflow-damaged-…`. But its
unsent entries are no longer in the program, and somebody must enter them again. Never delete that file before this is done.

The count covers entries, not photos. A photo still waiting to upload is not mentioned.

## After the restore

1. Start StockFlow and sign in **online**.
2. Wait for `Synced`. Uploaded entries that were made after the backup come down again.
3. Entries that wait in the restored copy but had been uploaded before are sent again. The server recognises them and does
   not save them twice.
4. Compare the last entries, stock and balances with paper or another PC.
5. Run the [Integrity Check](../../admin/12-7-integrity-check.md), on this PC and on the server.
6. Enter lost entries again.
7. Press **Back up now**.

## Restoring on a different PC

| Point | What to do |
| --- | --- |
| Saved sign-ins are not in the backup | Each person's first sign-in needs internet |
| The **PC code** comes with the backup | If the old PC stays in use, change the code on one of them at once, **before** any new entry. Two PCs with one code give the same numbers |
| The **backup folder** setting comes with it | Check that this folder exists on the new PC |
| Photos not yet uploaded | The database remembers the old PC's full path. With another Windows user name they are not found: "the file is missing on this PC". Attach them again (**Inferred** from the code) |
| The backup belongs to one server | On a program made for another server: "The data on this PC belongs to …, not to …. Nothing was changed." |
| Program version | It must be the same or newer than the one that made the backup |

Do not run two PCs from the same backup with entries waiting.

## Source and verification

- `src/stockflow/services/backup.py`: `restore`, `unsent`, `_keep_damaged`; `src/stockflow/app.py`: `backup_command`
- `src/stockflow/services/server_scope.py`: `bind`; `src/stockflow/sync/uploads.py`: `queue`, `upload_pending`
- Run from source in a temporary folder: normal restore, wrong file, damaged database refused, then restored with
  `--force`. A restore with unsent entries was read in the code; its test is reported in
  `docs/qa/Final_Verification_2026-12-29.md`. Restore on a second physical PC: **Not verified**
