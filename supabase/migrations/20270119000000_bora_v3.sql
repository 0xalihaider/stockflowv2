-- P6R-09 (PRD v3 Part 6 §2.1, F-11, F-12, F-36, CC-01): Bora Entry keeps the billed and the weighed weight. The
-- supplier bill is at Bill lbs, stock is added at Weighed lbs, and the lot costs bill amount / weighed lbs.
-- A line's `total_lbs` stays the weighed weight, so every reader of a lot is unchanged. Saved rows are not touched.
create or replace function private.doc_bora_entry(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_owner  text := private.one_of(d, 'owner', array['own', 'client'], 'own');
    v_party  public.party;
    v_on     date := (ctx ->> 'date')::date;
    v_before jsonb;  -- this entry's lines before an edit
    v_old    jsonb;
    v_line   jsonb;
    v_lines  jsonb := '[]';
    v_lots   text[] := '{}';
    v_uses   text[] := '{}';
    v_items  text[] := '{}';
    v_lot_no text;
    v_use    text;
    v_count  numeric;
    v_bags   numeric;
    v_per    numeric;
    v_bill_lbs numeric;
    v_lbs    numeric;
    v_rate   numeric;
    v_amount numeric;
    v_total  numeric := 0;
    v_short  numeric := 0;
    v_bill   numeric := 0;
    v_total_bags numeric := 0;
    v_paid   numeric;
    v_due    date;
    v_days   numeric;
    v_bill_id uuid;
    v_who    jsonb;
    n        integer := 0;
begin
    v_party := private.need_party(d ->> 'party_id', case when v_owner = 'client' then array['Job Work Client']
                                  else array['Supplier', 'Job Work Client'] end);
    perform private.need_order(d ->> 'order_id', v_owner, v_party.id);
    if jsonb_typeof(d -> 'lines') is distinct from 'array' or jsonb_array_length(d -> 'lines') = 0 then
        perform private.block('lines', 'add at least one line');
    end if;
    select data -> 'lines' into v_before from public.document where id = (ctx ->> 'source_id')::uuid;
    for v_line in select value from jsonb_array_elements(d -> 'lines') loop
        v_use := private.one_of(v_line, 'use', array['Tana', 'Bana']);
        v_bags := private.num(v_line, 'bags', null, true);
        v_per := private.num(v_line, 'lbs_per_bag', private.setting('weight_per_bag_lbs')::numeric, true);
        v_bill_lbs := round(v_bags * v_per, 6);
        select value into v_old from jsonb_array_elements(coalesce(v_before, '[]'))
         where value ->> 'id' = v_line ->> 'id';
        if v_old is not null and (v_old ->> 'bags')::numeric = v_bags and (v_old ->> 'lbs_per_bag')::numeric = v_per
        then  -- a version 2 line billed its typed weight
            v_bill_lbs := coalesce(v_old ->> 'bill_lbs', v_old ->> 'total_lbs')::numeric;
        elsif v_old is null and not v_line ?| array['bill_lbs', 'weighed_lbs']
              and coalesce(v_line ->> 'total_lbs', '') <> '' then  -- saved by version 2, one weight only
            v_bill_lbs := private.num(v_line, 'total_lbs', null, true);
        end if;
        v_lbs := private.num(v_line, case when v_line ? 'weighed_lbs' then 'weighed_lbs' else 'total_lbs' end,
                             v_bill_lbs, true);
        v_rate := private.num(v_line, 'rate_per_10', 0, false);
        if v_owner = 'own' and v_rate = 0 then
            perform private.block('rate_per_10', 'our own yarn needs a rate');
        elsif v_owner = 'client' and v_rate <> 0 then
            perform private.block('rate_per_10', 'job work yarn has no rate');
        end if;
        v_lot_no := btrim(coalesce(v_line ->> 'lot_no', ''));
        if v_lot_no = '' or lower(v_lot_no) = any (v_lots)
           or exists (select 1 from private.yarn_lot where lower(lot_no) = lower(v_lot_no)) then
            perform private.block('lot_no', 'lot ' || v_lot_no || ' is already used');
        end if;
        v_lots := v_lots || lower(v_lot_no);
        v_count := private.num(v_line, 'count', null, true);
        v_amount := round(v_bill_lbs / 10 * v_rate, 6);
        v_total := v_total + v_lbs;
        v_short := v_short + (v_lbs - v_bill_lbs);
        v_bill := v_bill + v_amount;
        v_total_bags := v_total_bags + v_bags;
        v_lines := v_lines || jsonb_build_object('id', (v_line ->> 'id')::uuid,
            'yarn_type', private.one_of(v_line, 'yarn_type', array['Cotton', 'PC', 'Polyester', 'Other']),
            'count', private.txt(v_count), 'use', v_use, 'lot_no', v_lot_no, 'bags', private.txt(v_bags),
            'lbs_per_bag', private.txt(v_per), 'bill_lbs', private.txt(v_bill_lbs),
            'weighed_lbs', private.txt(v_lbs), 'total_lbs', private.txt(v_lbs),
            'short_excess_lbs', private.txt(v_lbs - v_bill_lbs),
            'rate_per_10', private.txt(v_rate), 'rate_per_lb', private.txt(v_rate / 10),
            'cost_per_lb', private.txt(round(v_amount / v_lbs, 6)), 'amount', private.txt(v_amount));
    end loop;
    v_days := private.num(d, 'credit_days', v_party.credit_days, false);
    v_due := v_on + v_days::integer;
    v_paid := private.num(d, 'paid_now', 0, false);
    if v_paid > v_bill then
        perform private.block('paid_now', 'cannot be more than the bill');
    end if;
    if v_paid > 0 and private.setting('paid_now_needs_payment_permission')::boolean
       and not private.has_perm('finance.make_payment', 'add') then
        perform private.block('PERM', 'your role cannot make payments');
    end if;

    v_who := private.owner_of(v_owner, case when v_owner = 'client' then v_party.id end);
    for v_line in select value from jsonb_array_elements(v_lines) loop
        n := n + 1;
        perform private.movement(ctx, n, 'bora', case v_line ->> 'use' when 'Tana' then 'tana_store'
            else 'bana_store' end, (v_line ->> 'total_lbs')::numeric, 'lbs', v_who,
            jsonb_build_object('lot_id', v_line ->> 'id'));
        v_items := v_items || format('%ss %s %s x %s bags', v_line ->> 'count', v_line ->> 'yarn_type',
                                     v_line ->> 'use', v_line ->> 'bags');
    end loop;
    if v_bill > 0 then
        v_bill_id := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'bora', 'direction', 'payable',
            'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_bill));
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'bora', 'party_id', v_party.id,
            'debit', 0, 'credit', round(v_bill, 6)));
        if v_paid = 0 then
            perform private.apply_advances(ctx, v_party.id, v_bill_id);
        end if;
    end if;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'inward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'bora_entry', 'items', array_to_string(v_items, '; '),
        'quantity', v_total, 'unit', 'lbs', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'returnable', false));

    select array_agg('lot:' || (value ->> 'id')) into v_uses from jsonb_array_elements(v_lines);
    return private.result(d || jsonb_build_object('owner', v_owner, 'owner_party_id', v_who -> 'owner_party_id',
            'lines', v_lines, 'credit_days', v_days::integer, 'due_date', v_due, 'bill_total', private.txt(v_bill),
            'total_lbs', private.txt(v_total), 'short_excess_lbs', private.txt(v_short),
            'total_bags', private.txt(v_total_bags), 'paid_now', private.txt(v_paid)),
        v_party.id, array['order:' || (d ->> 'order_id')], v_uses);
end $$;

-- PERM-E3: the lot cost is a cost figure like the rate it comes from
update public.app_setting set value = value || '["cost_per_lb"]'::jsonb
 where key = 'cost_fields' and not value ? 'cost_per_lb';
