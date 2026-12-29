# Server backup

For the technical person. You need the database password, `pg_dump` and `pg_restore` of a version at least as new as the
server, and Bash (Linux or Git Bash).

## What the script makes

`tools/server_backup.sh` writes two files in the **current folder**:

| File | Holds |
| --- | --- |
| `stockflow-server-<time>.dump` | Structure and data of the schemas `public` and `private` |
| `stockflow-server-<time>-users.dump` | The rows of `auth.users`: emails and password hashes |

## Make a backup

1. Go to an encrypted, private folder that is not inside the repository.
2. Copy the connection address from the Supabase dashboard (**Connect**). Use a direct or session connection, not the
   transaction pooler.
3. Run:

    ```bash
    read -rs SOURCE_DB_URL && export SOURCE_DB_URL     # paste the address, press Enter: it is not shown
    /path/to/stockflow/tools/server_backup.sh
    unset SOURCE_DB_URL
    ```

4. It must end with "Wrote … and …".
5. Record size and checksum: `sha256sum stockflow-server-*.dump`
6. Copy the files to a second place.

The address has the form `postgresql://postgres:YOUR-PASSWORD@YOUR-HOST:5432/postgres`. It contains the password: do not
write it in a file, a chat or a scheduled task that others can read.

This only reads from the server.

## Check it: the restore drill

The drill restores the dumps into a **throwaway** database. It must be fresh and already have Supabase's `auth` part; a new,
empty Supabase project is suitable. Do not apply StockFlow's migrations to it first.

```bash
/path/to/stockflow/tools/server_backup.sh "postgresql://postgres:YOUR-PASSWORD@THROWAWAY-HOST:5432/postgres"
```

This makes a new dump of the source and restores it into the address you give.

!!! danger "The address you give is written to"
    `SOURCE_DB_URL` is read. The address after the command is **changed**. Never put the production database there. Read
    both hosts aloud before you press Enter.

"Restore drill passed" means that the restore ran without an error. (A drill into a hosted project is **Not verified**; the reported one used a local PostgreSQL.) Then also compare row counts of a few large tables.
Delete the throwaway project afterwards: it holds real data.

## What the dumps do not hold

| Missing | After a real restore |
| --- | --- |
| Attached photos and PDF files | Copy them back from your own copy of the bucket |
| The bucket `attachments` and its two access rules | Run the `insert into storage.buckets` and the two `create policy … on storage.objects` statements of `20270101000000_attachments.sql` |
| The trigger `stockflow_password_changed` on `auth.users` | Run its `create trigger` statement from `20270201000000_temporary_password.sql`. Without it, a user with a temporary password cannot finish changing it (**Inferred**) |
| The migration history | The CLI would try every migration again. Set the history with `supabase migration repair` after comparing the database with the files |
| The nightly Integrity Check job | Enable `pg_cron` and run the last block of `20270143000000_integrity_check.sql` |
| `auth.identities` and other sign-in tables | Test sign-in for every user. Some may need a new sign-in or a password reset (**Not verified**) |
| Edge Functions, sign-in settings, keys | Deploy and set again: [Supabase project setup](../deployment/supabase-setup.md) |

A **new** project also has a new address and key. Every PC then needs a new installer, or a `config.toml`. PCs open a new,
empty local database for the new address. Entries still waiting for the old address stay in the old one, and do not
move to the new server by themselves.

So plan a restore in this order: first ask whether Supabase's own backup can restore the **same** project; it keeps the
address and all of Supabase's own parts.

## Supabase's own backups

Supabase's documentation says:

- Pro, Team and Enterprise projects get a daily backup. Pro keeps 7 days. Free projects should export their own.
- Point-in-Time Recovery is a paid addition. It can go back to a chosen moment.
- Stored files are never in database backups. Restoring an old backup does not bring back deleted files.

Find them in the dashboard under **Database > Backups**. Use them **and** your own dumps.

## Copy the attached files

StockFlow has no tool for this (**Verified**: none in `tools/`). Use the Storage page of the dashboard or a storage tool of
your choice, and download the bucket `attachments` with its folder structure: `<kind>/<record id>/<file>`. Program users
cannot delete stored files, but someone with dashboard access can.

## Restoring the real server

!!! danger "Owner's decision, last resort"
    A restore puts the whole factory back to the time of the dump. Everything uploaded later disappears from the server.
    PCs do not send it again, because for them it is already done. Afterwards the PCs hold entries that the server does not
    have, and the books differ.

Use it only for damaged or lost data, never to undo a release or one mistake. Before it:

1. Stop all PCs. Make and keep a backup on each: they hold the newest entries.
2. Dump the present server as well, even if it is damaged.
3. Rehearse the full restore in a throwaway project.
4. Write down which entries, by date and number, were made after the dump. They must be entered again.
5. Have a developer present. How PCs behave after the server went back in time is **Not verified**.

## Source and verification

- `tools/server_backup.sh` (read in full, not run), `docs/ROLLBACK.md`
- `supabase/migrations/20270101000000_attachments.sql`, `20270143000000_integrity_check.sql`,
  `20270201000000_temporary_password.sql`
- `src/stockflow/services/server_scope.py` (one local database per address)
- Supabase documentation "Database Backups", read 29 December 2026
- Dumps restored into a local PostgreSQL: reported in `docs/qa/Final_Verification_2026-12-29.md`
