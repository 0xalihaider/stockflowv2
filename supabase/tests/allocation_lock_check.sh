#!/usr/bin/env bash
# FIN-E5: two payments at once cannot over-pay one bill. Arguments: the psql command to use.
set -euo pipefail
run() { "$@" -v ON_ERROR_STOP=1 -qtA; }
who=b0000000-0000-0000-0000-0000000000a1
bill=b0000000-0000-0000-0000-0000000000f3
run "$@" <<SQL
insert into public.party (id, party_code, party_name, party_type, roles, created_by)
values ('b0000000-0000-0000-0000-0000000000f1', 'P-LOCK', 'Lock', 'Company', array['Supplier'], '$who');
insert into public.bill (id, direction, party_id, bill_no, bill_date, due_date, total, source_type, source_id,
                         source_no, created_by)
values ('$bill', 'payable', 'b0000000-0000-0000-0000-0000000000f1', 'PB-LOCK', '2026-12-01', '2026-12-31', 5000,
        'purchase', gen_random_uuid(), 'PB-LOCK', '$who');
SQL
pay="insert into public.bill_allocation (id, bill_id, amount, entry_date, source_type, source_id, source_no,
     created_by) values (gen_random_uuid(), '$bill', 3000, '2026-12-18', 'payment', gen_random_uuid(), 'P', '$who');"
printf 'begin;\n%s\nselect pg_sleep(2);\ncommit;\n' "$pay" | run "$@" >/dev/null &
first=$!
sleep 0.5
if echo "$pay" | run "$@" >/dev/null 2>&1; then
    echo "a second payment over-paid the bill" >&2
    exit 1
fi
wait "$first"
paid=$(echo "select paid::text from public.bill_status where bill_no = 'PB-LOCK'" | run "$@")
[ "$paid" = 3000 ] || { echo "paid is $paid" >&2; exit 1; }
echo "Allocation lock check passed"
