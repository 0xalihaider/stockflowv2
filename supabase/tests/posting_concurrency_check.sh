#!/usr/bin/env bash
# SYNC-03, SYNC-04, SYNC-10: two PCs saving at once, on two real connections. Arguments: the psql command.
# The setup and the entries are the app's own saves, read from zz_parity_test.sql. Commits: run it last.
set -euo pipefail
here="$(dirname "$0")"
parity="$here/zz_parity_test.sql"
run() { "$@" -v ON_ERROR_STOP=1 -qtA; }
owner=e0000000-0000-0000-0000-0000000000a1

payload() { grep -m1 "^select pg_temp.send($1, " "$parity" | sed 's/^[^$]*\$j\$//; s/\$j\$);\r\{0,1\}$//'; }
# one call as the Owner in its own transaction; $2 holds the transaction open so the next call meets it
save() {
    printf "begin;\nset local request.jwt.claim.sub = '%s';\n" "$owner"
    printf "set local role authenticated;\nselect public.sf_save_document(\$j\$%s\$j\$)->>'status';\n" "$1"
    printf "select pg_sleep(%s);\ncommit;\n" "${2:-0}"
}
count() { echo "select count(*) from public.$1" | run "${psql[@]}"; }
# $1 and $2 at once: prints "<first answer> <second answer>"
race() {
    local out first second
    out="$(mktemp)"
    save "$1" 2 | run "${psql[@]}" >"$out" 2>&1 &
    local pid=$!
    sleep 0.5
    second="$(save "$2" | run "${psql[@]}" 2>&1 || true)"
    wait "$pid" || true
    first="$(cat "$out")"
    rm -f "$out"
    echo "$(tr -d '\r\n' <<<"$first") | $(tr -d '\r\n' <<<"$second")"
}
psql=("$@")

# parties, masters and switches (steps 1 to 10), committed
{ sed -n '/^begin;/,/^select pg_temp.send(10, /p' "$parity"; echo 'commit;'; } | run "${psql[@]}" >/dev/null

uuid() { echo "select gen_random_uuid()" | run "${psql[@]}" | tr -d '\r'; }
new="$(payload 11)"
bills="$(count bill)"  # other checks leave committed rows
got="$(race "$new" "$new")"
[[ "$got" == "applied | duplicate" ]] || { echo "same upload twice: $got" >&2; exit 1; }
[ "$(count bill)" = $((bills + 1)) ] || { echo "the same upload made more than one bill" >&2; exit 1; }

edit="$(payload 12)"
other="$(sed "s/\"client_doc_id\":\"[^\"]*\"/\"client_doc_id\":\"$(uuid)\"/" <<<"$edit")"
got="$(race "$edit" "$other")"
[[ "$got" == "applied | conflict" ]] || { echo "two edits of one version: $got" >&2; exit 1; }

lot="$(payload 14)"
# another entry from another PC: its own ids and number, the same lot
again="$(sed "s/d0950cf0-939f-5cb0-b5cc-841e8eb27901/$(uuid)/g; s/5f6843b4-a975-556d-adfc-008159605b9e/$(uuid)/g;
    s/49def209-2835-5a7a-8ecb-b48e21d38791/$(uuid)/g; s/GP-IN-002/GP-IN-902/g; s/BE-0002/BE-0902/g" <<<"$lot")"
[ "$again" != "$lot" ] || { echo "the parity entry changed: update this check's ids" >&2; exit 1; }
bills="$(count bill)"
got="$(race "$lot" "$again")"
[[ "$got" == "applied | rejected" ]] || { echo "one lot number from two PCs: $got" >&2; exit 1; }
[ "$(count bill)" = $((bills + 1)) ] || { echo "a refused entry left a bill" >&2; exit 1; }
echo "Posting concurrency check passed"
