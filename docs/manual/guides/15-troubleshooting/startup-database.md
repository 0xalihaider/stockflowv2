# The program or database does not open

## StockFlow is already open

- **Symptom:** "StockFlow is already open on this PC."
- **Cause:** a second copy was started. One database is used by one program only.
- **Safe repair:** look for the window in the taskbar. If there is none, restart Windows. The program notices by itself when an
  earlier copy crashed.
- **Do not:** delete `stockflow.lock` while a copy may be running.
- **Who:** the user.

## Nothing happens when you start it

- **Diagnose:** wait 30 seconds. Look in Task Manager for `StockFlow.exe`. Open the log
  (`%LOCALAPPDATA%\StockFlow\Logs\stockflow.log`) and look at the last lines.
- **Causes:** antivirus blocks an unsigned program; the installation is not complete; a second screen is switched off and the
  window is there.
- **Safe repair:** restart Windows. Check the antivirus history and allow StockFlow. Install the **same** version again; data is
  kept.
- **Do not:** uninstall and answer Yes to deleting data.
- **Who:** support.

## The database cannot be opened

- **Symptom:** a window that begins "StockFlow cannot open its database and has changed nothing." It then gives the reason, the
  path of the database, the newest backup, and ends with the restore command.

Read the **reason**, because the repair depends on it:

| Reason | Meaning | Repair |
| --- | --- | --- |
| "database version … is newer than this app (…); install the newer app" | An older program meets a newer database | Install the newer version. **Do not restore** |
| "file is not a database" or "database disk image is malformed" | The file is damaged | See below |
| "database is locked" | Another program holds the file, for example a backup or antivirus tool | Close it or restart Windows |
| "database or disk is full" | No space | Free some space, then start again |
| "unable to open database file", "attempt to write a readonly database" | Rights or disk problem | Support checks the folder's rights and the disk |
| "WAL not available for … (network drive?). Keep the database on a local disk." | The data folder is on a network drive or an unsuitable disk | Move it back to a local disk with support |
| "foreign key violations after migration: …" | The data did not pass a check after an upgrade | Do not go on. Support, with the copy `stockflow-before-v…` |
| "backup integrity_check failed: …" | The copy before an upgrade failed the check: the present database is probably damaged | See below |
| "migration numbers must be 1..N without gaps, got …" | The program's own files are incomplete or mixed | Install the same version again |

The texts about locked, full, read-only and damaged files come from SQLite, the database engine.

## The database is damaged

- **Causes:** power cuts together with a failing disk, a full disk, or programs that changed the file.
- **Who:** support. Two copies first, then the repair.

1. Close StockFlow. Do not start it again and again.
2. Copy the **whole** folder `%LOCALAPPDATA%\StockFlow` to another disk, with the `-wal` and `-shm` files. Never work on the
   only copy.
3. Check the disk's health. A new database on a dying disk is soon damaged too.
4. Restore the newest good backup with `--force`: [Restore a PC](../backup-restore/restore.md).
5. Sign in online and let it download.
6. Find out what was not uploaded: entries since the last sync, on this PC. Enter them again from paper. Support may be able to
   read them from the damaged copy.
7. Run the [Integrity Check](../../admin/12-7-integrity-check.md).

- **Do not:** delete the damaged files or the `stockflow-damaged-…` copy before step 6 is finished. Do not delete the `-wal`
  file: the latest entries can be in it. Do not run "repair" tools from the internet on the only copy.

## The upgrade of the database failed

- **Symptom:** the same window directly after installing a new version.
- **What happened:** the program made a copy `stockflow-before-v…` first. The step that failed was undone.
- **Safe repair:** note the reason. Free disk space if it is full, and start again. If it fails again, stop and call support.
  They can go back: [Roll back one PC](../deployment/upgrade-rollback-uninstall.md#roll-back-one-pc).
- **Do not:** install the old version over the new one.

## Settings file problems

- **Symptom:** "The settings file cannot be read: …"
- **Safe repair:** rename the named `config.toml` to `config-old.toml` and start again. The installer's own settings are then used.
- **Who:** the technical person. See [Settings and environment variables](../deployment/configuration.md).

## The data belongs to another server

- **Symptom:** "The data on this PC belongs to …, not to …. Nothing was changed."
- **Cause:** normally a restored backup from another server, for example a test server.
- **Safe repair:** restore a backup of the right server, or use the program made for the server named first.
- **Do not:** edit the database to change the address. Entries would be sent to the wrong factory's server.
- **Who:** support.

## Source and verification

- `src/stockflow/app.py`: `instance_lock`, `open_database`, `startup_failure`, `run`
- `src/stockflow/infrastructure/db/migrations.py`, `db/connection.py`; `src/stockflow/services/server_scope.py`, `backup.py`
- A damaged database was refused and then restored with `--force` in a temporary folder, from source, on 29 December 2026.
  SQLite's own texts are known from SQLite and were not each provoked
