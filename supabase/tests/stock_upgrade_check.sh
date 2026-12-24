#!/usr/bin/env bash
# P6R-04: the v3 stock migration upgrades a populated database and keeps every movement. Runs in its own database.
# Usage: supabase/tests/stock_upgrade_check.sh psql <connection options>
set -euo pipefail
cd "$(dirname "$0")/../.."
PSQL=("$@")
new=20270116000000_stock_v3.sql
run() { "${PSQL[@]}" -X -q -tA -v ON_ERROR_STOP=1 "$@"; }
upgrade() { run -d stock_upgrade "$@"; }
rows="select jsonb_agg(to_jsonb(t) order by t.id)::text from public.stock_movement t"

run -c "create database stock_upgrade"
older=()
for f in supabase/migrations/*.sql; do
    [[ ${f##*/} < $new ]] && older+=("$f")
done
cat supabase/tests/local_stub_auth.sql "${older[@]}" | upgrade >/dev/null
upgrade -c "insert into public.stock_movement (id, move_date, place, lot_id, owner, quantity, unit, source_type,
                source_id, source_no, created_by)
            select gen_random_uuid(), '2026-12-18', 'tana_store', gen_random_uuid(), 'own', n, 'lbs', 'bora',
                gen_random_uuid(), 'BE-' || n, gen_random_uuid() from generate_series(1, 3) n"
upgrade -c "insert into public.stock_movement (id, move_date, place, waste_source, owner, quantity, unit,
                source_type, source_id, source_no, created_by)
            values (gen_random_uuid(), '2026-12-18', 'waste', 'bana', 'own', -0.000001, 'lbs', 'waste_sale',
                gen_random_uuid(), 'WS-0001', gen_random_uuid())"
before=$(upgrade -c "$rows")
upgrade < "supabase/migrations/$new" >/dev/null
# the added columns are all empty, so without them the rows must be exactly as before
after=$(upgrade -c "select jsonb_agg(jsonb_strip_nulls(to_jsonb(t)) order by t.id)::text from public.stock_movement t")
same=$(upgrade -v before="$before" -v after="$after" <<<"select jsonb_strip_nulls(:'before'::jsonb) = :'after'::jsonb")
[ "$same" = t ] || { echo "upgrade changed saved movements" >&2; exit 1; }
if upgrade -c "delete from public.stock_movement" >/dev/null 2>&1; then
    echo "delete allowed after upgrade" >&2; exit 1
fi
run -c "drop database stock_upgrade"
echo "Stock upgrade check passed"
