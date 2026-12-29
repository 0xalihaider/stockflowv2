# Server problems

For the technical person with access to the Supabase dashboard. Before you change anything on a server with real data, make a
[server backup](../backup-restore/server-backup.md) and get the owner's agreement.

## Look first

1. Is it the **right project**? Compare its address with `server=` in a PC's log.
2. Does the project run? Look at its status and at Supabase's own status page.
3. Read the logs in the dashboard: Database, API, Auth, Edge Functions.
4. What changed last: a migration, a function, a setting, a new program version?

## Which layer fails?

| Symptom | Likely layer |
| --- | --- |
| All PCs offline, websites work | Project paused, stopped or limited |
| Email sign-in works, User Name does not | Function `name-sign-in` |
| Users page: "the server function admin-users is not installed" | Function `admin-users` |
| Sign-in fails for everyone on a new project with "No internet. The first sign-in on this PC needs internet." | Migrations not applied (**Inferred**) |
| Entries stay in "waiting", other calls work | A server function is missing: the program is newer than the database |
| Entries "rejected" with a code and a database text | A rule or a fault in a server function |
| Entries work, photos do not | Bucket or its rules |

## A migration failed

See [When a migration fails](../deployment/database-deployment.md#6-when-a-migration-fails). In short: stop, save the error text,
compare the list of applied migrations, repeat the failure in a throwaway copy, fix forward.

- **Do not:** edit a released file, mark a file as applied without checking, reset the database, or install the new program
  meanwhile.
- **Who:** a developer; the owner for the decision.

## The program is newer than the server

- **Symptoms:** entries wait although the status says online; "Could not download … (see log)"; the log shows `PGRST202`,
  which means that the server does not know a function.
- **Cause:** PCs were upgraded before the server.
- **Safe repair:** apply the missing migrations. The waiting entries then go up by themselves.
- **Do not:** cancel the waiting entries.

## User Name sign-in fails for everyone

| Answer in the program | Cause | Repair |
| --- | --- | --- |
| "User name sign-in is not set up on the server. Sign in with your email." | Not deployed, JWT check on, or wrong key | Deploy with `--no-verify-jwt` |
| The program behaves as offline | The function fails (HTTP 500). Its log says "the user names cannot be read" or "the sign-in limiter is not available" | Migration 20270204, or 20270202, is missing |
| "Too many attempts. …" | Five tries for this name in 15 minutes | Wait |

People can sign in with their email meanwhile.

## Photos are refused

Check, only reading:

```sql
select id, public, file_size_limit, allowed_mime_types from storage.buckets where id = 'attachments';
select policyname, cmd from pg_policies where schemaname = 'storage' and tablename = 'objects';
```

Expected: one bucket with `public = false`, 5242880 bytes, WebP and PDF; and the rules `attachments_add` and
`attachments_read`. They are missing after a restore from a dump. Create them again from `20270101000000_attachments.sql`.

- **Do not:** make the bucket public. Then anyone with a link can read receipts.

## The nightly Integrity Check does not run

- **Diagnose:** `select jobname, schedule, active from cron.job;`. An error "does not exist" means that `pg_cron` is not enabled.
- **Safe repair:** enable the extension and run the last block of `20270143000000_integrity_check.sql`, first on a test project.
  Until then press **Check on the server** each morning.

## The Integrity Check finds a difference

- **Do:** write down the rule and the records it names. Is it on the PC or on the server? A difference on one PC only, with
  entries waiting, can go away after the sync.
- **Do not:** correct tables by hand. That hides the cause and leaves no trace.
- **Who:** a developer, for any difference on the server.

## A secret key was exposed

1. Replace the key in the Supabase dashboard at once. Check that both functions still work.
2. Look at the logs for calls you do not know.
3. Remove it from the place where it was found, also from old copies and chats.
4. Tell the client's owner. The key gives full access to all data.

The publishable key is not a secret. More in [Security](../security/index.md).

## Nobody can sign in as Owner

See the recovery statement in [Supabase project setup](../deployment/supabase-setup.md#6-create-the-first-owner). It leaves no line
in the audit log: write down who used it and why.

## Source and verification

- `src/stockflow/infrastructure/supabase_gateway.py` (error mapping), `src/stockflow/sync/worker.py`
- `supabase/functions/name-sign-in/index.ts`, `supabase/functions/admin-users/`
- `supabase/migrations/20270101000000_attachments.sql`, `20270143000000_integrity_check.sql`, `20270202000000_…`,
  `20270204000000_…`
- No server was contacted; the statements were not run
