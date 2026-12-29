# Upgrade, roll back, uninstall

## Upgrade

Order: **server first, then the PCs.** Read the release notes for exceptions.

1. Take a server backup and check it: [Server backup](../backup-restore/server-backup.md).
2. Apply the new server migrations and functions: [Database deployment](database-deployment.md).
3. On each PC:
    1. Wait for `Not yet synced: 0`. Settle everything under **Sync conflicts**.
    2. Settings > Backup > **Back up now**. Copy that file to another disk.
    3. Close StockFlow. The installer waits while it is open.
    4. Check the new installer's checksum **and** that it is made for this client's server.
    5. Run it. It removes the old `_internal` program folder and writes the new files. It does not touch data.
    6. Start StockFlow. The first start copies the database to the backups folder as
       `stockflow-before-v<number>-<time>.sqlite3`, then upgrades it.
4. Sign in and compare a few figures with those noted before the upgrade. Run the
   [Integrity Check](../../admin/12-7-integrity-check.md).
5. Do one PC first. Continue with the others only when it works.

Keep the previous installer. You need it to roll back.

If the upgrade of the local database fails, the failed step is undone, and the program says "StockFlow cannot open its
database and has changed nothing." Earlier steps of the same upgrade may already be done. Do not delete the database. See
[The program or database does not open](../troubleshooting/startup-database.md).

## Roll back one PC

Rolling back means: the old program **and** the old database copy. The older program refuses a newer database.

!!! danger "Never install an older version over a newer one"
    Older installers do not clear the program folder. The old program then finds the newer database steps and opens the
    newer database, which it does not understand. Uninstall first.

1. Let the newer program sync until nothing is waiting. Anything unsent is not in the old copy.
2. Close it. Copy the whole folder `%LOCALAPPDATA%\StockFlow` to a safe place.
3. Uninstall StockFlow. Answer **No** when asked to delete data.
4. Run the previous installer. **Untick "Start StockFlow"**: the old program would meet the newer database.
5. Restore the copy that the upgrade made:

    ```powershell
    & "$env:LOCALAPPDATA\Programs\StockFlow\StockFlow.exe" --restore "$env:LOCALAPPDATA\StockFlow\backups\stockflow-before-v59-<time>.sqlite3"
    ```

6. Start and sign in. Entries that were uploaded after the upgrade come back with the next download.

!!! warning "Version 0.1.0 cannot restore that file"
    It accepts only `.zip` backups. `docs/ROLLBACK.md` describes copying the file by hand for this case. Have support do
    it, with the copy from step 2 in place.

If entries were not uploaded, they exist only in the newer database. Keep that file until they are entered again.

An old program also needs a server that still understands it. The server is not rolled back: problems there are fixed
with a new migration.

## Uninstall

Windows Settings > Apps > StockFlow > Uninstall. The program must be closed.

The uninstaller asks up to three questions. Every one has **No** as its default.

| Question | Yes | No |
| --- | --- | --- |
| "Also delete all StockFlow data on this PC? …" | Goes to the second question | Data stays. Done |
| "… This cannot be undone. … Delete the data on this PC?" It first says how many entries or photos are not uploaded | Deletes this Windows account's data | Data stays |
| "Also delete the StockFlow backups in the data folder? …" | Backups there are deleted too | Backups stay |

| | Normal uninstall | "Yes" to delete data |
| --- | --- | --- |
| Program | Removed | Removed |
| Local database, photos, logs, `config.toml` | **Kept** | Deleted, for every server used on this PC |
| Saved sign-ins | **Kept** | StockFlow's own ones deleted |
| Backups in the data folder | **Kept** | Kept, unless the third answer is Yes |
| Backups in a folder you chose elsewhere | **Kept** | **Kept** |
| Data on the server | **Kept** | **Kept** |
| Other Windows accounts on this PC | **Kept** | **Kept** |

A silent uninstall asks nothing and always keeps the data.

!!! danger "Deleting data loses unsent entries for good"
    When the second question names entries that have not uploaded, choose **No**, open StockFlow, and let it sync. When it
    says it "could not check for entries that have not uploaded", choose **No** and call support.

On Linux there is no uninstaller: delete the unpacked folder. The data folders stay until you delete them.

## Taking a PC out of use

1. Sync until nothing waits. Make a last backup and store it safely: it contains wages, prices and balances.
2. Uninstall and delete data (Yes, Yes). Decide about the backups.
3. Delete backup copies on the old PC in other folders. Then erase the disk before you sell or give the PC away.
4. If a person leaves, the Owner deactivates them in [Users](../../admin/12-1-users.md).

## Source and verification

- `packaging/windows/StockFlow.iss` (`[InstallDelete]`, `CurUninstallStepChanged`), `src/stockflow/services/uninstall.py`
- `src/stockflow/infrastructure/db/migrations.py`, `src/stockflow/services/backup.py`, `docs/ROLLBACK.md`
- Upgrade 56 to 59, restore of the pre-upgrade copy, old over new, and a silent uninstall were tested with a test identity
  (`docs/qa/Final_Verification_2026-12-29.md`). The interactive questions were read in the code only
