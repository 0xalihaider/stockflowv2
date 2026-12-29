#!/usr/bin/env bash
# Run the server migrations and RPC/RLS checks on a throwaway PostgreSQL cluster (same steps as CI job server-sql).
# Needs the PostgreSQL server binaries (Debian/Ubuntu: sudo apt install postgresql). No service or password is used:
# the cluster lives in a temporary folder, listens only on a socket there, and is removed afterwards.
set -euo pipefail
cd "$(dirname "$0")/.."

bin=${PG_BIN:-$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)}
[ -x "${bin:-}/initdb" ] || { echo "PostgreSQL server binaries not found (set PG_BIN)" >&2; exit 1; }

work=$(mktemp -d)
cleanup() {
    "$bin/pg_ctl" -D "$work/data" -m immediate stop >/dev/null 2>&1 || true
    rm -rf "$work"
}
trap cleanup EXIT

"$bin/initdb" -D "$work/data" -U postgres -A trust >/dev/null
"$bin/pg_ctl" -D "$work/data" -l "$work/server.log" -o "-c listen_addresses='' -k $work" -w start >/dev/null
cat supabase/tests/local_stub_auth.sql supabase/migrations/*.sql supabase/tests/*_test.sql |
    "$bin/psql" -h "$work" -U postgres -d postgres -v ON_ERROR_STOP=1 -q
supabase/tests/pull_cursor_check.sh "$bin/psql" -h "$work" -U postgres -d postgres
supabase/tests/allocation_lock_check.sh "$bin/psql" -h "$work" -U postgres -d postgres
supabase/tests/stock_upgrade_check.sh "$bin/psql" -h "$work" -U postgres -d postgres
supabase/tests/name_sign_in_race_check.sh "$bin/psql" -h "$work" -U postgres -d postgres
supabase/tests/posting_concurrency_check.sh "$bin/psql" -h "$work" -U postgres -d postgres
echo "Server SQL checks finished"
