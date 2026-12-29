#!/usr/bin/env bash
# SEC-02: twenty tries for one name at once get exactly five claims. Arguments: the psql command to use.
set -euo pipefail
run() { "$@" -v ON_ERROR_STOP=1 -qtA; }
out="$(mktemp -d)"
for n in $(seq 20); do
    printf "begin;\nselect public.sf_claim_name_login('Race');\nselect pg_sleep(0.2);\ncommit;\n" |
        run "$@" >"$out/$n" &
done
wait
granted=$(cat "$out"/* | tr -d '\r' | grep -c '^[0-9]' || true)
rm -rf "$out"
[ "$granted" = 5 ] || { echo "granted $granted of 20 parallel tries" >&2; exit 1; }
one() { echo "select coalesce(public.sf_claim_name_login('$1')::text, 'refused')" | run "${psql[@]}" | tr -d '\r'; }
psql=("$@")
[ "$(one race)" = refused ] || { echo "a sixth try was allowed" >&2; exit 1; }
[ "$(one other)" != refused ] || { echo "another name was locked too" >&2; exit 1; }
for _ in $(seq 12); do  # a sign-in that works gives its claim back
    ticket=$(one good)
    [ "$ticket" != refused ] || { echo "successful sign-ins locked the user out" >&2; exit 1; }
    echo "select public.sf_release_name_login($ticket)" | run "$@" >/dev/null
done
echo "Sign-in race check passed"
