# Rollback plan (P14-08)

Migrations only go forward. Going back means reinstalling the old version and putting the old database back.

## One PC
1. Sync first, while the new version still runs. Check that nothing is left unsent.
2. Close the app. Uninstall it (data in the user folder is kept).
3. Install the previous installer.
4. Restore the copy made before the upgrade: `StockFlow --restore <file>`. Upgrades write it to the `backups` folder
   (`uv run stockflow --paths` shows where). It is a plain `.sqlite3` file: copy it over `stockflow.sqlite3` while the
   app is closed, and delete the `-wal` and `-shm` files next to it.

Entries made after the upgrade and already synced come back at the next download. Entries made after the upgrade and
not synced are only in the newer database, so keep that file and never delete it.

## Server
Fix forward with a new migration. Restore from a backup only for damaged data, never to undo a release: financial
tables have no down-migrations. Practise the restore on a throwaway database with `tools/server_backup.sh`.
The dumps do not hold Storage files or the policies on `storage.objects`: after a real restore, run the policy
statements of `supabase/migrations/20270101000000_attachments.sql` again.
