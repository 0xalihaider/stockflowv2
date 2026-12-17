#!/usr/bin/env bash
# A slow commit must not be skipped by the pull cursor (SYNC-11). Needs two sessions, so it is not a .sql test.
# Usage, after the migrations: supabase/tests/pull_cursor_check.sh psql <connection options>
set -euo pipefail
run() { "${PSQL[@]}" -X -q -tA -v ON_ERROR_STOP=1 -c "$1"; }
PSQL=("$@")
add() {
    echo "insert into public.party (id, party_name, party_type, roles, created_by)
          values (gen_random_uuid(), '$1', 'Company', array['Buyer'], gen_random_uuid());"
}

run "begin; $(add 'cursor slow') select pg_sleep(3); commit;" >/dev/null &
slow=$!
sleep 1
run "$(add 'cursor fast')" &
fast=$!
sleep 1
cursor=$(run "select coalesce(max(change_id), 0) from public.party")  # what a PC pulling now would remember
wait "$slow"
wait "$fast"

missed=$(run "select string_agg(party_name, ', ') from public.party
              where party_name = 'cursor slow' and change_id <= $cursor")
[ -z "$missed" ] || { echo "pull cursor skipped: $missed" >&2; exit 1; }

before=$(run "select change_id from public.party where party_name = 'cursor slow'")
run "update public.party set city = 'x' where party_name = 'cursor slow'"
moved=$(run "select change_id > $before from public.party where party_name = 'cursor slow'")
[ "$moved" = t ] || { echo "an update did not get a new change_id" >&2; exit 1; }
run "delete from public.party where party_name in ('cursor slow', 'cursor fast')"
echo "Pull cursor check passed"
