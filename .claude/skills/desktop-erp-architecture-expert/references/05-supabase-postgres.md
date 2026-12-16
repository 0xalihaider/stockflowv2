# 05. Supabase and PostgreSQL

## Keys and what may ship [DOC D10]

| Key | Postgres role | May be in the desktop app? |
| --- | --- | --- |
| Publishable (`sb_publishable_...`, legacy `anon`) | `anon` / `authenticated` (RLS applies) | Yes — desktop apps are public components |
| Secret (`sb_secret_...`, legacy `service_role`) | `service_role` with BYPASSRLS | **Never.** Anyone can extract it from a build and bypass every RLS policy |
Privileged operations (user admin, bulk fixes) run in Edge Functions or a server you control, authorised by the caller's JWT and role checks. [REC]

## Auth and sessions [DOC D12, D13]

- Sign in with email/password (or SSO) to get an access token (JWT, default expiry 1 hour) and a refresh token.
- Refresh tokens never expire but are **single-use**; reuse is allowed only within a 10-second window; reuse outside it revokes the whole session [DOC D12]. Consequence for desktops: only one component may refresh (the sync worker), and the new refresh token must be persisted atomically before use.
- Python: `supabase.auth.refresh_session()` returns a new session [DOC D13].
- Store the refresh token in the OS credential store (Windows Credential Manager via `keyring`), not in plain config files. [REC]
- **Offline login** [REC]: allow opening the app offline only for a user who signed in on this device before, verified against a locally stored salted hash (e.g. scrypt/argon2) of a local PIN/password; limit offline duration (e.g. 7 days) by policy; roles cached from last online login; revocation takes effect on next online contact.

## Schema, RLS and roles

- Enable RLS on every table in exposed schemas; a table without RLS is readable/writable by any role with a grant; revoke default grants where present [DOC D11].
- Separate policies per operation; `USING` filters existing rows, `WITH CHECK` validates new rows [DOC D11].
- `auth.uid()` returns the caller's user id or null; never add `OR auth.uid() IS NULL` [DOC D11].
- Index columns used in policies; wrap function calls as `(select auth.uid())` for per-statement caching [DOC D11].
- Views: `security_invoker = true` on Postgres 15+ [DOC D11].
- Roles for an ERP [REC]: `company_members(user_id, company_id, role)`; policies check membership and role (e.g. Viewer = SELECT only; Manager = INSERT of documents, no UPDATE of posted; Owner/Accountant = payments). Column-level hiding (costs, salaries) via views or RPCs that return only permitted columns.

## Writes through RPC functions [REC]

Posting a document = `rpc('post_goods_receipt', payload)` → a `SECURITY INVOKER` (or carefully written `SECURITY DEFINER` with explicit checks) Postgres function that: checks op_id in `applied_ops`; validates; inserts header, lines, ledgers in one transaction; records op_id result; returns new version/number. This keeps invariants server-side and makes sync idempotent.

## Migrations

Versioned SQL migration files in the repo (Supabase CLI migrations or plain numbered SQL); enable RLS and policies in the same migration that creates a table; never edit applied migrations; test on a staging project first. [REC]

## REST, Realtime, Storage

- REST (PostgREST) for reads: select only needed columns; paginate with `limit/offset` or Range headers; `count=exact` is expensive on large tables, `planned`/`estimated` are cheaper [DOC D17]. Prefer keyset pagination on `(updated_seq)` for sync pulls [REC].
- Realtime [OPT]: can notify clients that new data exists; treat it as a hint and still pull by cursor (messages can be missed while offline).
- Storage: buckets with RLS policies on `storage.objects`; standard upload recommended up to 6 MB, resumable (TUS) for larger [DOC D14]; uploading to an existing path fails unless upsert; upsert needs SELECT and UPDATE policies too; CDN may serve stale content for overwritten paths, so upload new versions to new paths [DOC D14].

## Egress and cost [DOC D16]

Egress counts data sent from Supabase to clients (database, auth, storage, realtime). Reduce it by selecting fewer columns/rows, fewer queries (cache locally), not returning full rows on insert/update, incremental pulls, thumbnails instead of full images.

## Local vs server responsibilities

| Local (device) | Server (Supabase) |
| --- | --- |
| All data entry, drafts, posting to local ledgers, offline reports, printing, image compression, outbox | Authentication, authorisation (RLS), final validation and posting, document numbering (if central), cross-device stock truth, backups (platform), audit of applied ops |
| Fast UI queries on local SQLite | Aggregations across branches/devices, admin functions (Edge Functions with secret key) |

## Connection handling

Use HTTPS APIs (PostgREST/RPC) from desktops, not direct Postgres connections with a database password in the app. Set timeouts on every call; reuse one HTTP client (connection pooling); never call from the GUI thread.

## Backup and recovery

Rely on platform backups for the cloud database (check your plan) and additionally schedule logical exports (`pg_dump`) from a trusted server for long retention; test restores. Devices keep their own local backups (03). [REC]
