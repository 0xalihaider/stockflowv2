# Backup of a PC

## What happens by itself

While StockFlow is open it checks at the start and then every hour whether today's backup exists. If not, it writes one.
Then it removes its own backups that are older than the number of days you chose (30 at first). The newest one always
stays.

The backup is one file: `stockflow-full-<date>-<time>.zip`. It holds a copy of the database, checked for damage, and all
photo and PDF files on this PC.

If StockFlow is not opened on a day, there is no backup for that day.

!!! warning "A failed daily backup shows no message"
    If the folder cannot be written, for example because the USB drive is unplugged or the disk is full, the program only
    writes "daily backup failed" in the log. Look in the folder every week.

## Choose the folder

1. Open **Admin > Settings > Backup** ([Settings](../../admin/12-8-settings.md)).
2. Type the **Backup folder**. The first choice is on the same disk as the data, which does not help when the disk breaks.
   Use a second disk, or a folder that is copied elsewhere.
3. Set **Keep for days**.
4. Press **Save backup settings**. This is separate from the button **Save changes**.
5. Press **Back up now**. Wait for "Saved …" with the file name. "Backup failed: …" gives the reason.

These settings belong to this PC only. Repeat them on each PC.

Without opening the screens, support can write a backup with this command. A message box shows the result.

```powershell
& "$env:LOCALAPPDATA\Programs\StockFlow\StockFlow.exe" --backup
```

## Other copies the program makes

They are database files, without photos, in the data folder's `backups` folder. The program never deletes them itself.

| File | Made when |
| --- | --- |
| `stockflow-before-v<number>-<time>.sqlite3` | A new version upgrades the database |
| `stockflow-before-restore-<time>.sqlite3` | A restore replaces the database |
| `stockflow-damaged-<time>.sqlite3` | A restore replaces a damaged database |

The normal folder is `%LOCALAPPDATA%\StockFlow\backups`. If this PC has been connected to more than one server, the
others have their own under `%LOCALAPPDATA%\StockFlow\projects\<server>\backups`. The daily backup covers only the server
in use.

## Check a backup

**Quick check, every week**

1. The newest file is from today or the last working day.
2. Its size is similar to the one before. A sudden drop needs a look.
3. A copy exists on another disk.

**Real check, every month.** Only a restore proves a backup. Do it in a separate test folder, so the real data is not
touched. In PowerShell:

```powershell
$env:STOCKFLOW_HOME = "$env:USERPROFILE\StockFlowRestoreTest"
Start-Process -Wait "$env:LOCALAPPDATA\Programs\StockFlow\StockFlow.exe" -ArgumentList '--restore', '"D:\Backups\stockflow-full-20261229-150602.zip"'
Get-ChildItem "$env:STOCKFLOW_HOME\data"
Remove-Item Env:STOCKFLOW_HOME
```

1. A message box must say "Restored …". The program checks the database inside the file before it uses it.
2. The folder `StockFlowRestoreTest\data` now holds `stockflow.sqlite3` and `attachments`.
3. Do **not** go on to open the program on this copy while it is connected to the real server. It may hold unsent entries
   and would upload them.
4. Delete the folder `StockFlowRestoreTest` afterwards. It holds confidential data.

!!! danger "Check the variable before the restore"
    `STOCKFLOW_HOME` must be set in the **same** PowerShell window. Without it the command restores over the real
    database. Type `$env:STOCKFLOW_HOME` alone and look at the answer before you go on.

## Source and verification

- `src/stockflow/services/backup.py`: `make`, `prune`, `due`, `run_daily`, `settings`
- `src/stockflow/app.py`: `daily_backup`, `backup_command`; `src/stockflow/ui/pages/settings.py`: `BackupTab`
- `src/stockflow/infrastructure/db/migrations.py`: `backup`; `src/stockflow/services/server_scope.py`
- `--backup` and `--restore` were run from source in a temporary folder. The packaged program's message box was read in the
  code (`report`), not seen
