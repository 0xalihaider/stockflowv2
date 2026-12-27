#!/usr/bin/env bash
# P14-07: dump the server database, and optionally drill the restore into a throwaway database.
# Usage: SOURCE_DB_URL=postgres://... tools/server_backup.sh [DRILL_DB_URL]
# The drill database must be a fresh one that already has the auth schema, as a new Supabase project does.
# Attached files live in Supabase Storage, and the two policies on storage.objects live in the storage schema:
# neither is in these dumps. After a real restore, run the policy statements of 20270101000000_attachments.sql again.
set -euo pipefail
: "${SOURCE_DB_URL:?set SOURCE_DB_URL}"
stamp=$(date +%Y%m%d-%H%M%S)
out="stockflow-server-$stamp.dump"
users="stockflow-server-$stamp-users.dump"  # the rows our app_user points at
umask 077
pg_dump --format=custom --no-owner --schema=public --schema=private --file="$out" "$SOURCE_DB_URL"
pg_dump --format=custom --no-owner --data-only --table=auth.users --file="$users" "$SOURCE_DB_URL"
echo "Wrote $out and $users"
if [ "${1:-}" != "" ]; then
    list=$(mktemp)
    trap 'rm -f "$list"' EXIT
    pg_restore -l "$out" | grep -vE ' (SCHEMA - public|COMMENT - SCHEMA public) ' > "$list"  # every database has it
    pg_restore --no-owner --exit-on-error --dbname="$1" "$users"
    pg_restore --no-owner --exit-on-error --use-list="$list" --dbname="$1" "$out"
    echo "Restore drill passed"
fi
