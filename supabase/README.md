# Supabase (server)

- `migrations/`: apply in filename order. Never edit a released file; add a new timestamped one.
- `functions/`: Edge Functions. `admin-users` (create a user, reset a password; Owner only) and `name-sign-in`
  (sign in by User Name). Each has a `handler.ts` with Deno tests and an `index.ts` that wires it to Supabase.
- `tests/local_stub_auth.sql`: only for testing on plain PostgreSQL (CI job `server-sql`); Supabase already has `auth`.
- `tests/*_test.sql`: permission, user, audit, idempotency, conflict, validation and RLS checks.

Local checks without Supabase:

```bash
../tools/test_server_sql.sh          # from the repo root: tools/test_server_sql.sh
deno test supabase/functions/        # from the repo root
```

Deploying (a development project first):

```bash
supabase db push
supabase functions deploy admin-users --no-verify-jwt
supabase functions deploy name-sign-in --no-verify-jwt
```

Both functions check the caller themselves. `--no-verify-jwt` is needed because the app sends a publishable key,
which is not a JWT. The first Owner is added once by hand: create the sign-in in the dashboard, then insert its
row into `public.app_user` with role `owner`.

Keys: the desktop app uses only the publishable key. The secret/service_role key stays in the Supabase dashboard and
inside the Edge Functions, where Supabase provides it.
