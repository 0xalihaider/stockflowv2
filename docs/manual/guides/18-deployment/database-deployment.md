# Database deployment

The server database is built by **migrations**: files in `supabase/migrations/`, applied in the order of their names. On
29 December 2026 there are 123 files; the last is `20270208000000_payment_invoice_add_permission.sql`.

The long number is an order counter written like a date. It is not the day the file was made.

!!! danger "Rules that protect the data"
    - Never change a migration file that has been applied anywhere. Write a new one.
    - Never apply a migration to production before it worked on development and on a test project.
    - Never apply one without a **checked** backup.
    - Never run `supabase db reset` against a real project: it is made to rebuild a database from nothing.
    - Upgrade the server **before** the PCs. A new program on an old server has entries kept back or refused.

## 1. Look at what will change

1. Read the new files. For each one write down: does it add, change, or remove anything? How would a later migration
   undo it?
2. Look for `drop`, `delete`, `truncate` and `update`. Each needs an explanation.
3. Run `tools/test_server_sql.sh`. It applies all files to a temporary database and runs the tests.

`docs/qa/DEPLOYMENT_CHECKLIST_migrations.md` shows this list for 20270193 to 20270203.

## 2. Connect the tool to the right project

```bash
supabase login
supabase link --project-ref YOUR-PROJECT-REF
```

!!! danger "The folder may already be linked to another project"
    The Supabase CLI remembers the last linked project in `supabase/.temp/`. In a developer's folder this is normally the
    development project. Link again and check the reference **every time**, in the same window you will use.

**Which command reaches the hosted server depends on the CLI version.** Check with `supabase --version`.

| CLI | Command for the linked project |
| --- | --- |
| Version 3 (current documentation) | `supabase db push --remote`. Without `--remote` it targets a **local** database |
| Older versions | `supabase db push` targets the linked project |

The project's own notes show the older form. Version 3 prints a `Target:` line that names the database. Read it before
you agree. The commands below use the version 3 form.

## 3. Back up, and check the backup

For a new, empty project skip this step. For a project with data:

1. Make a dump: [Server backup](../backup-restore/server-backup.md).
2. Restore it into a throwaway database (the *drill*). A backup that was never restored is only a hope.
3. Record the file name, size and SHA-256 checksum, and keep it off the build PC too.
4. Download the attached files separately; no database dump contains them.

## 4. Apply

First compare, then rehearse, then apply:

```bash
supabase migration list --remote
supabase db push --remote --dry-run
supabase db push --remote
```

`--dry-run` only prints the list of files. Continue only if the list is **exactly** the files you reviewed.

- If files you know are applied appear as missing, stop. The project may be the wrong one, or someone applied them by
  hand in the SQL Editor.
- Choose a quiet time. Ask people to stop saving; the PCs keep entries and send them later.
- If the release changes a function, deploy it after the migrations. `name-sign-in` needs migrations 20270199, 20270202
  and 20270204 first.

!!! note "SQL Editor instead of the CLI"
    You can paste the files into the SQL Editor in order. Then the CLI's history table does not know about them, and a
    later `db push` tries to apply them again. Use one method for the life of a project; the CLI is the better one.

## 5. Verify the schema

These statements only read. Run them in the SQL Editor.

```sql
-- 1. How many migrations, and the last one (123 and 20270208000000 on 29 December 2026)
select count(*), max(version) from supabase_migrations.schema_migrations;

-- 2. Tables without Row Level Security: must return no rows
select relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public' and c.relkind = 'r' and not c.relrowsecurity;

-- 3. The file bucket: one row, public = false
select id, public, file_size_limit from storage.buckets where id = 'attachments';

-- 4. The two file rules: attachments_add and attachments_read
select policyname from pg_policies where schemaname = 'storage' and tablename = 'objects';

-- 5. The nightly job (fails with "does not exist" when pg_cron is not enabled)
select jobname, schedule from cron.job where jobname = 'stockflow-integrity';
```

Then, with the program: sign in as each role, save one entry, let it upload, open it on a second PC, and run
**Check on the server** in [Integrity Check](../../admin/12-7-integrity-check.md).

For an upgrade also compare row counts of the main tables before and after.

## 6. When a migration fails

Stop. Do not run the command again and again, and do not install the new program anywhere.

```mermaid
flowchart TD
    A[Migration failed] --> B[Save the full error text]
    B --> C["supabase migration list --remote"]
    C --> D{Is there real data in this project?}
    D -- No, new project --> E[Fix the cause. Start again with a new empty project if unsure]
    D -- Yes --> F{Which file is the first one not in the list?}
    F --> G[Restore the dump into a throwaway project and repeat the failure there]
    G --> H[Write a fix, test it there]
    H --> I[Apply on production with the owner's agreement]
    I --> J[Verify the schema]
```

| Situation | Safe action |
| --- | --- |
| Connection lost during the push | Reconnect and compare with `supabase migration list --remote`. Files listed as applied stay applied; push the rest |
| The error names an object that "already exists" | The file, or part of it, was applied by hand. Compare the real database with the file before anything else |
| The error names something that "does not exist" | An earlier file is missing, or the project is the wrong one |
| The failing file was never applied anywhere | A developer may correct the file itself |
| The failing file is applied on another project | A developer writes a new file that prepares the way; the released file stays as it is |

Do not assume that a failed file left nothing behind. Check for its objects in the throwaway copy and in the real project
(**Not verified** for the CLI you use).

`supabase migration repair` only edits the history list. It does not change the database. A wrong use makes the tool
believe something was applied when it was not. Use it only after you have proved what the database contains.

**The PCs meanwhile.** People can go on working. Entries stay on each PC and upload later. When the server lacks a function
that a PC asks for, the program treats it as "try again later", not as a refusal.

**Going back.** There are no "down" migrations. Fix forward with a new migration. Restore a dump over a live project only for
damaged data: everything saved on the server after the dump is lost, except what PCs still hold unsent. Only the
owner can decide that.

## Local database of each PC

The PC's own database has its own numbered steps (59 on 29 December 2026). They run by themselves at the first start of a
new version, after an automatic copy. See [Upgrade](upgrade-rollback-uninstall.md).

## Source and verification

- `supabase/migrations/` (counted), `supabase/README.md`, `docs/qa/DEPLOYMENT_CHECKLIST_migrations.md`,
  `docs/ROLLBACK.md`, `tools/test_server_sql.sh`
- `src/stockflow/infrastructure/supabase_gateway.py`: `_TRANSIENT_PG_CODES` includes `PGRST202`
- `src/stockflow/infrastructure/db/migrations.py`: `migrate`
- CLI behaviour: Supabase CLI reference (`supabase db push`, `migration list`, `migration repair`), read 29 December 2026.
  No command on this page was run against a server for this manual, and the statements in step 5 were not run
