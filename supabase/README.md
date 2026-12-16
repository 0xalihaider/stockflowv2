# Supabase (server)

- `migrations/`: apply in filename order. Never edit a released file; add a new timestamped one.
- `tests/local_stub_auth.sql`: only for testing on plain PostgreSQL (CI job `server-sql`); Supabase already has `auth`.
- `tests/rpc_test.sql`: permission, idempotency, conflict, validation and RLS checks.

Local check without Supabase:
```bash
cat tests/local_stub_auth.sql migrations/*.sql tests/rpc_test.sql | psql -v ON_ERROR_STOP=1 -q <empty database>
```
Expected output: `RPC checks passed` and `RLS checks passed`.

Keys: the desktop app uses only the publishable key. The secret/service_role key stays in the Supabase dashboard and in server-side tooling.
