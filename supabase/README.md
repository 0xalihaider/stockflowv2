# Supabase (server)

- `migrations/`: apply in filename order. Never edit a released file; add a new timestamped one.
- `functions/`: Edge Functions. `admin-users` (create a user, reset a password; Owner only) and `name-sign-in`
  (sign in by User Name). Each has a `handler.ts` with Deno tests and an `index.ts` that wires it to Supabase.
- `tests/local_stub_auth.sql`: only for testing on plain PostgreSQL (CI job `server-sql`); Supabase already has `auth`.
- `tests/*_test.sql`: permission, user, audit, idempotency, conflict, validation and RLS checks.

Local checks without Supabase:

```bash
tools/test_server_sql.sh             # run from the repo root
deno test supabase/functions/
```

Deploying (a development project first):

```bash
supabase db push
supabase functions deploy admin-users --no-verify-jwt
supabase functions deploy name-sign-in --no-verify-jwt
```

Both functions check the caller themselves. `--no-verify-jwt` is needed because the app sends a publishable key,
which is not a JWT. The first Owner is added once by hand (below).

## First admin (Owner)

The admin role in StockFlow is `owner`. A sign-in in Supabase Auth has no rights until it has a row in
`public.app_user`. Do this once per project, after the migrations are applied.

1. **Create the sign-in.** In the Supabase dashboard open Authentication > Users > Add user > Create new user.
   Enter the email and a strong password, and tick Auto Confirm User.
2. **Make it the Owner.** In the SQL Editor run this with your email and name:

   ```sql
   insert into public.app_user (user_id, full_name, user_name, role)
   select id, 'Full Name', 'admin', 'owner' from auth.users where lower(email) = lower('admin@example.com')
   returning user_id, full_name, user_name, role;
   ```

   `user_name` (2 to 40 characters, no spaces or `@`) is what the person types to sign in. Without it only the
   email works. It must return one row. No row means the email does not match the sign-in.
3. **Sign in** to StockFlow with that email and password.

### Promote an existing user to Owner

If an Owner already exists, sign in as that Owner, open Admin > Users, select the user, click **Change role**,
choose Owner and give a reason. The change is written to the audit log.

If nobody can sign in as Owner, run this in the SQL Editor. It is not written to the audit log.

```sql
update public.app_user set role = 'owner', active = true
where user_id = (select id from auth.users where lower(email) = lower('admin@example.com'))
returning user_id, full_name, role;
```

To give an existing user a User Name, run
`update public.app_user set user_name = 'admin' where user_id = '<id>';`.

A `duplicate key` error in step 2 means the user already has a row: use this `update` instead. The new role
applies at the user's next sign-in while online.

Add all later users from Admin > Users > **Add user**, not by hand.

Keys: the desktop app uses only the publishable key. The secret/service_role key stays in the Supabase dashboard and
inside the Edge Functions, where Supabase provides it.
