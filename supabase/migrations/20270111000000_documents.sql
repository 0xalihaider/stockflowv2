-- P5 and P8-07 (ADR-0003): every operations and finance document. One function saves, edits and cancels them all;
-- private.doc_<type> repeats the app's checks and posts the same lines in the same order, so both give every line
-- the same id. Keep in step with src/stockflow/services/ops/ (tests/test_parity_sql.py).

-- settings added with Phase 5 --------------------------------------------------------------------------------
insert into public.app_setting (key, value) values
    ('bana_wastage_posting', '"beam_finished"'),
    ('day_start_hour', '6'),
    ('paid_now_needs_payment_permission', 'true'),
    ('supplier_limit_warn_at_pct', '""'),
    ('gsm_alert_pct', '"5"'),
    ('label_width_mm', '"50"'),
    ('label_height_mm', '"30"');

alter function private.setting_ok(text, jsonb) rename to setting_ok_p4;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    case
        when v is null then return false;
        when k = 'bana_wastage_posting' then
            return v in ('"entry"'::jsonb, '"doffing"'::jsonb, '"beam_finished"'::jsonb);
        when k = 'day_start_hour' then return private.setting_whole_ok(v, 0, 23);
        when k = 'paid_now_needs_payment_permission' then return jsonb_typeof(v) = 'boolean';
        when k = 'supplier_limit_warn_at_pct' then
            return v = '""'::jsonb or private.setting_number_ok(v, 100, true);
        when k = 'gsm_alert_pct' then return private.setting_number_ok(v, 100, false);
        when k in ('label_width_mm', 'label_height_mm') then return private.setting_number_ok(v, 300, true);
        else return private.setting_ok_p4(k, v);
    end case;
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

create function private.setting(p_key text) returns text
language sql stable security definer set search_path = '' as $$
    select value #>> '{}' from public.app_setting where key = p_key
$$;

-- the table ----------------------------------------------------------------------------------------------------
create function private.doc_menu(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'bora_entry' then 'operations.bora_entry'
        when 'sizing_input' then 'operations.sizing_input'
        when 'sizing_output' then 'operations.sizing_output'
        when 'client_beams' then 'operations.sizing_output'
        when 'beam_loading' then 'operations.beam_loading'
        when 'beam_finish' then 'operations.beam_loading'
        when 'loom_state' then 'operations.beam_loading'
        when 'production' then 'operations.daily_production'
        when 'doffing' then 'operations.doffing'
        when 'job_order' then 'operations.job_work_orders'
        when 'payment' then 'finance.make_payment'
    end
$$;
revoke all on function private.doc_menu(text) from public, anon;
grant execute on function private.doc_menu(text) to authenticated;

create table public.document (
    id            uuid primary key,
    doc_type      text not null check (private.doc_menu(doc_type) is not null),
    doc_no        text not null check (length(btrim(doc_no)) > 0),
    doc_date      date not null,
    party_id      uuid references public.party (id),
    data          jsonb not null,
    uses          jsonb not null default '[]',
    creates       jsonb not null default '[]',
    parent_id     uuid references public.document (id),
    status        text not null default 'active' check (status in ('active', 'cancelled')),
    cancel_reason text,
    version       integer not null,
    created_by    uuid not null,
    created_at    timestamptz not null default now(),
    updated_at    timestamptz not null default now(),
    change_id     bigint not null default nextval('public.change_seq')
);
-- paper numbers are unique; a Beam Finished carries its load's number, so a second one after a cancel may repeat it
create unique index document_number_idx on public.document (doc_type, doc_no) where doc_type <> 'beam_finish';
create index document_change_id_idx on public.document (change_id);
create index document_type_date_idx on public.document (doc_type, doc_date);
create index document_parent_idx on public.document (parent_id);
create trigger document_change_id before insert or update on public.document
    for each row execute function private.stamp_change_id();
alter table public.document enable row level security;
revoke all on public.document from anon, authenticated;
grant select on public.document to authenticated;
create policy document_read on public.document for select to authenticated
    using (private.has_perm(private.doc_menu(doc_type), 'view'));

create function public.sf_pull_documents(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) from public.document t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_documents(bigint, integer) from public, anon;
grant execute on function public.sf_pull_documents(bigint, integer) to authenticated;

-- derived records (only the posting functions read these) ---------------------------------------------------
create view private.yarn_lot as
select (l.value ->> 'id')::uuid as id, l.value ->> 'lot_no' as lot_no, l.value ->> 'use' as use,
       l.value ->> 'count' as count, (l.value ->> 'lbs_per_bag')::numeric as lbs_per_bag,
       d.data ->> 'owner' as owner, (d.data ->> 'owner_party_id')::uuid as owner_party_id,
       d.data ->> 'order_id' as order_id
from public.document d, jsonb_array_elements(d.data -> 'lines') l
where d.doc_type = 'bora_entry' and d.status = 'active';

create view private.sizing_order as
select d.id, d.doc_no, d.party_id, (d.data ->> 'lot_id')::uuid as lot_id, (d.data ->> 'weight')::numeric as weight,
       d.data ->> 'quality_id' as quality_id, d.data ->> 'ends' as ends, (d.data ->> 'rate')::numeric as rate,
       d.data ->> 'rate_basis' as rate_basis, d.data ->> 'owner' as owner,
       (d.data ->> 'owner_party_id')::uuid as owner_party_id, d.data ->> 'order_id' as order_id,
       d.data ->> 'count' as count,
       exists (select 1 from public.document o where o.doc_type = 'sizing_output' and o.status = 'active'
               and o.data ->> 'input_id' = d.id::text and (o.data ->> 'close')::boolean) as closed
from public.document d where d.doc_type = 'sizing_input' and d.status = 'active';

create view private.beam_load as
select d.id, d.doc_no, d.doc_date, (d.data ->> 'loom_id')::uuid as loom_id, (d.data ->> 'beam_id')::uuid as beam_id,
       exists (select 1 from public.document f where f.doc_type = 'beam_finish' and f.status = 'active'
               and f.data ->> 'load_id' = d.id::text) as finished
from public.document d where d.doc_type = 'beam_loading' and d.status = 'active';

create view private.beam as
select (b.value ->> 'id')::uuid as id, b.value ->> 'beam_no' as beam_no, (b.value ->> 'length')::numeric as length,
       (b.value ->> 'yarn_lbs')::numeric as yarn_lbs, (d.data ->> 'quality_id')::uuid as quality_id,
       (d.data ->> 'lot_id')::uuid as lot_id, d.data ->> 'owner' as owner,
       (d.data ->> 'owner_party_id')::uuid as owner_party_id,
       case when exists (select 1 from private.beam_load l where l.beam_id = (b.value ->> 'id')::uuid and l.finished)
                then 'Finished'
            when exists (select 1 from private.beam_load l where l.beam_id = (b.value ->> 'id')::uuid) then 'On loom'
            else 'Ready' end as status
from public.document d, jsonb_array_elements(d.data -> 'beams_in') b
where d.doc_type in ('sizing_output', 'client_beams') and d.status = 'active';
revoke all on private.yarn_lot, private.sizing_order, private.beam_load, private.beam from public, anon, authenticated;

-- checks every document shares ----------------------------------------------------------------------------------
create function private.block(p_field text, p_message text) returns void
language plpgsql set search_path = '' as $$
begin
    raise exception '%: %', p_field, p_message;
end $$;

create function private.num(d jsonb, k text, dflt numeric, positive boolean) returns numeric
language plpgsql immutable set search_path = '' as $$
declare
    v numeric := coalesce(nullif(d ->> k, '')::numeric, dflt);
begin
    if v is null or v = 'NaN'::numeric or v < 0 or v >= 1e18 or (positive and v = 0) then
        raise exception '%: must be %', k, case when positive then 'above 0' else '0 or more' end;
    end if;
    return round(v, 6);
end $$;

create function private.txt(v numeric) returns text
language sql immutable set search_path = '' as $$ select trim_scale(round(v, 6))::text $$;

create function private.one_of(d jsonb, k text, allowed text[], dflt text default null) returns text
language plpgsql immutable set search_path = '' as $$
declare
    v text := coalesce(nullif(d ->> k, ''), dflt);
begin
    if v is null or not v = any (allowed) then
        raise exception '%: must be one of %', k, array_to_string(allowed, ', ');
    end if;
    return v;
end $$;

create function private.need_party(p_id text, p_roles text[]) returns public.party
language plpgsql stable set search_path = '' as $$
declare
    v public.party;
begin
    select * into v from public.party where id = p_id::uuid;
    if not found or not v.active then
        raise exception 'party_id: choose an active party';
    end if;
    if p_roles is not null and not v.roles && p_roles then
        raise exception 'party_id: choose a %', array_to_string(p_roles, ' or ');
    end if;
    return v;
end $$;

create function private.need_quality(p_id text) returns public.quality
language plpgsql stable set search_path = '' as $$
declare
    v public.quality;
begin
    select * into v from public.quality where id = p_id::uuid;
    if not found or not v.active then
        raise exception 'quality_id: choose an active quality';
    end if;
    return v;
end $$;

create function private.need_order(p_order text, p_owner text, p_party uuid) returns void
language plpgsql stable set search_path = '' as $$
begin
    if p_order is not null and not exists (
        select 1 from public.document where id = p_order::uuid and doc_type = 'job_order' and status = 'active'
        and party_id = p_party and p_owner = 'client') then
        raise exception 'order_id: is not this client''s order';
    end if;
end $$;

-- the stock at a place; keys that are null are not filtered
create function private.stock(p_place text, p_lot uuid default null, p_beam uuid default null) returns numeric
language sql stable set search_path = '' as $$
    select coalesce(sum(quantity), 0) from public.stock_movement
    where place = p_place and (p_lot is null or lot_id = p_lot) and (p_beam is null or beam_id = p_beam)
$$;

create function private.bill_balance(p_bill uuid) returns numeric
language sql stable set search_path = '' as $$
    select case when exists (select 1 from public.bill_void v where v.bill_id = b.id) then 0
           else b.total - coalesce((select sum(amount) from public.bill_allocation a where a.bill_id = b.id), 0) end
    from public.bill b where b.id = p_bill
$$;

-- FIN-07: money paid but not yet set against a bill is used on the next bill. Returns the lines written.
create function private.apply_advances(ctx jsonb, p_party uuid, p_bill uuid) returns integer
language plpgsql security definer set search_path = '' as $$
declare
    v_pay  record;
    v_take numeric;
    n      integer := 0;
begin
    for v_pay in select id, doc_no, (data ->> 'amount')::numeric as amount from public.document
                 where doc_type = 'payment' and status = 'active' and party_id = p_party
                 order by doc_date, doc_no collate "C", id
    loop
        v_take := least(v_pay.amount - coalesce((select sum(amount) from public.bill_allocation
                                                 where source_id = v_pay.id), 0), private.bill_balance(p_bill));
        if v_take > 0 then
            n := n + 1;
            perform private.post_allocation(ctx, n, jsonb_build_object('source_type', 'advance', 'bill_id', p_bill,
                'amount', v_take, 'source_id', v_pay.id, 'source_no', v_pay.doc_no));
        end if;
    end loop;
    return n;
end $$;

create function private.movement(ctx jsonb, n integer, p_source text, p_place text, p_qty numeric, p_unit text,
                                 p_owner jsonb, p_keys jsonb) returns void
language sql security definer set search_path = '' as $$
    select private.post_movement(ctx, n, p_owner || p_keys || jsonb_build_object(
        'source_type', p_source, 'place', p_place, 'quantity', p_qty, 'unit', p_unit))
$$;

create function private.owner_of(p_owner text, p_party uuid) returns jsonb
language sql immutable set search_path = '' as $$
    select jsonb_build_object('owner', p_owner, 'owner_party_id', p_party)
$$;

create function private.result(p_data jsonb, p_party uuid, p_uses text[], p_creates text[]) returns jsonb
language sql immutable set search_path = '' as $$
    select jsonb_build_object('data', p_data, 'party_id', p_party,
        'uses', to_jsonb(array_remove(p_uses, null)), 'creates', to_jsonb(p_creates))
$$;

-- Bora Entry ------------------------------------------------------------------------------------------------------
create function private.doc_bora_entry(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_owner  text := private.one_of(d, 'owner', array['own', 'client'], 'own');
    v_party  public.party;
    v_on     date := (ctx ->> 'date')::date;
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
    v_lbs    numeric;
    v_rate   numeric;
    v_amount numeric;
    v_total  numeric := 0;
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
    for v_line in select value from jsonb_array_elements(d -> 'lines') loop
        v_use := private.one_of(v_line, 'use', array['Tana', 'Bana']);
        v_bags := private.num(v_line, 'bags', null, true);
        v_per := private.num(v_line, 'lbs_per_bag', private.setting('weight_per_bag_lbs')::numeric, true);
        v_lbs := private.num(v_line, 'total_lbs', v_bags * v_per, true);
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
        v_amount := round(v_lbs / 10 * v_rate, 6);
        v_total := v_total + v_lbs;
        v_bill := v_bill + v_amount;
        v_total_bags := v_total_bags + v_bags;
        v_lines := v_lines || jsonb_build_object('id', (v_line ->> 'id')::uuid,
            'yarn_type', private.one_of(v_line, 'yarn_type', array['Cotton', 'PC', 'Polyester', 'Other']),
            'count', private.txt(v_count), 'use', v_use, 'lot_no', v_lot_no, 'bags', private.txt(v_bags),
            'lbs_per_bag', private.txt(v_per), 'total_lbs', private.txt(v_lbs),
            'rate_per_10', private.txt(v_rate), 'rate_per_lb', private.txt(v_rate / 10),
            'amount', private.txt(v_amount));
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
            'total_lbs', private.txt(v_total), 'total_bags', private.txt(v_total_bags),
            'paid_now', private.txt(v_paid)),
        v_party.id, array['order:' || (d ->> 'order_id')], v_uses);
end $$;

-- Make Payment ----------------------------------------------------------------------------------------------------
create function private.doc_payment(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_amount  numeric := private.num(d, 'amount', null, true);
    v_account public.account;
    v_mode    text;
    v_given   jsonb := d -> 'allocations';
    v_alloc   jsonb := '[]';
    v_row     jsonb;
    v_bill    record;
    v_value   numeric;
    v_left    numeric;
    v_total   numeric := 0;
    v_seen    text[] := '{}';
    n         integer := 0;
begin
    v_party := private.need_party(d ->> 'party_id', null);
    select * into v_account from public.account where id = (d ->> 'account_id')::uuid;
    if not found or not v_account.active then
        perform private.block('account_id', 'choose an active account');
    end if;
    v_mode := private.one_of(d, 'mode', array['Cash', 'Bank transfer', 'Cheque', 'Online'],
                             case v_account.type when 'Cash' then 'Cash' else 'Bank transfer' end);
    if v_mode = 'Cheque' and btrim(coalesce(d ->> 'cheque_no', '')) = '' then
        perform private.block('cheque_no', 'required');
    end if;
    if jsonb_typeof(v_given) is distinct from 'array' then
        v_left := v_amount;
        for v_bill in select id from public.bill where direction = 'payable' and party_id = v_party.id
                      order by bill_date, bill_no collate "C", id loop
            v_value := least(v_left, private.bill_balance(v_bill.id));
            if v_value > 0 then
                v_alloc := v_alloc || jsonb_build_object('bill_id', v_bill.id, 'amount', private.txt(v_value));
                v_left := v_left - v_value;
                v_total := v_total + v_value;
            end if;
        end loop;
    else
        for v_row in select value from jsonb_array_elements(v_given) loop
            v_value := private.num(v_row, 'amount', 0, false);
            continue when v_value = 0;
            if (v_row ->> 'bill_id') = any (v_seen) or not exists (
                select 1 from public.bill where id = (v_row ->> 'bill_id')::uuid and direction = 'payable'
                and party_id = v_party.id)
               or v_value > private.bill_balance((v_row ->> 'bill_id')::uuid) then
                perform private.block('allocations', 'more than the bill still has to be paid');
            end if;
            v_seen := v_seen || (v_row ->> 'bill_id');
            v_alloc := v_alloc || jsonb_build_object('bill_id', v_row ->> 'bill_id', 'amount', private.txt(v_value));
            v_total := v_total + v_value;
        end loop;
        if v_total > v_amount then
            perform private.block('allocations', 'allocated is more than the amount');
        end if;
    end if;
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'payment', 'party_id', v_party.id,
        'debit', v_amount, 'credit', 0));
    if v_mode <> 'Cheque' then  -- a cheque moves money when it clears (FIN-12)
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'payment', 'account_id', v_account.id,
            'money_in', 0, 'money_out', v_amount, 'party_id', v_party.id));
    end if;
    for v_row in select value from jsonb_array_elements(v_alloc) loop
        n := n + 1;
        perform private.post_allocation(ctx, n, v_row || jsonb_build_object('source_type', 'payment'));
    end loop;
    return private.result(d || jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id,
            'account_id', v_account.id, 'cheque_no', coalesce(d ->> 'cheque_no', ''),
            'cheque_date', case when v_mode = 'Cheque'
                then coalesce(nullif(d ->> 'cheque_date', ''), ctx ->> 'date') end,
            'reference', coalesce(d ->> 'reference', ''), 'notes', coalesce(d ->> 'notes', ''),
            'amount', private.txt(v_amount), 'mode', v_mode,
            'allocations', v_alloc, 'allocated', private.txt(v_total), 'advance', private.txt(v_amount - v_total)),
        v_party.id, '{}', '{}');
end $$;

-- Sizing ----------------------------------------------------------------------------------------------------------
create function private.doc_sizing_input(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_lot     record;
    v_quality public.quality;
    v_weight  numeric;
    v_ends    numeric;
    v_length  numeric;
    v_beams   numeric;
    v_rate    numeric;
    v_basis   text;
    v_needed  numeric;
    v_order   text;
    v_who     jsonb;
begin
    v_party := private.need_party(d ->> 'party_id', array['Sizing Unit']);
    select * into v_lot from private.yarn_lot where id = (d ->> 'lot_id')::uuid;
    if not found or v_lot.use <> 'Tana' then
        perform private.block('lot_id', 'choose a tana lot');
    end if;
    v_weight := private.num(d, 'weight', private.num(d, 'bags', 0, false) * v_lot.lbs_per_bag, true);
    if v_weight > private.stock('tana_store', p_lot => v_lot.id) then
        perform private.block('weight', 'more than the lot balance');
    end if;
    v_quality := private.need_quality(d ->> 'quality_id');
    v_ends := private.num(d, 'ends', v_quality.epi * v_quality.width_in, true);
    v_length := private.num(d, 'beam_length', null, true);
    v_beams := private.num(d, 'beams', null, true);
    if v_beams <> trunc(v_beams) then
        perform private.block('beams', 'a whole number');
    end if;
    v_basis := private.one_of(d, 'rate_basis', array['beam', 'lb'], 'beam');
    v_rate := private.num(d, 'rate', coalesce(v_party.default_rate, 0), false);
    v_needed := round(v_ends * v_length * 1.0936 / (840 * v_lot.count::numeric) * v_beams, 6);
    v_order := coalesce(nullif(d ->> 'order_id', ''), v_lot.order_id);
    perform private.need_order(v_order, v_lot.owner, v_lot.owner_party_id);
    v_who := private.owner_of(v_lot.owner, v_lot.owner_party_id);
    perform private.movement(ctx, 1, 'sizing_in', 'tana_store', -v_weight, 'lbs', v_who,
        jsonb_build_object('lot_id', v_lot.id));
    perform private.movement(ctx, 2, 'sizing_in', 'at_sizing', v_weight, 'lbs', v_who,
        jsonb_build_object('lot_id', v_lot.id, 'sizing_party_id', v_party.id, 'sizing_input_id', ctx ->> 'source_id'));
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'outward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'sizing_input', 'items', 'Tana yarn lot ' || v_lot.lot_no,
        'quantity', v_weight, 'unit', 'lbs', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''),
        'driver_name', coalesce(d ->> 'driver_name', ''), 'returnable', true));
    return private.result(d || jsonb_build_object('count', v_lot.count, 'owner', v_lot.owner,
            'owner_party_id', v_lot.owner_party_id, 'order_id', v_order, 'weight', private.txt(v_weight),
            'ends', private.txt(v_ends), 'beam_length', private.txt(v_length), 'beams', private.txt(v_beams),
            'yarn_needed', private.txt(v_needed), 'spare', private.txt(v_weight - v_needed),
            'rate', private.txt(v_rate), 'rate_basis', v_basis,
            'expected_bill', private.txt(v_rate * case v_basis when 'beam' then v_beams else v_weight end),
            'expected_cloth', private.txt(v_length / (1 + v_quality.tana_crimp_pct / 100))),
        v_party.id, array['lot:' || v_lot.id, 'order:' || v_order], array['si:' || (ctx ->> 'source_id')]);
end $$;

create function private.beam_rows(p_rows jsonb, p_ends numeric, p_count numeric) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_row   jsonb;
    v_out   jsonb := '[]';
    v_seen  text[] := '{}';
    v_no    text;
    v_ends  numeric;
    v_len   numeric;
    v_wt    numeric;
    v_yarn  numeric;
begin
    for v_row in select value from jsonb_array_elements(coalesce(p_rows, '[]')) loop
        v_no := btrim(coalesce(v_row ->> 'beam_no', ''));
        if v_no = '' or lower(v_no) = any (v_seen)
           or exists (select 1 from private.beam where lower(beam_no) = lower(v_no)) then
            perform private.block('beam_no', 'beam ' || v_no || ' is already used');
        end if;
        v_seen := v_seen || lower(v_no);
        v_ends := private.num(v_row, 'ends', p_ends, true);
        v_len := private.num(v_row, 'length', null, true);
        v_wt := private.num(v_row, 'weight', 0, false);
        v_yarn := round(v_ends * v_len * 1.0936 / (840 * p_count), 6);
        v_out := v_out || jsonb_build_object('id', (v_row ->> 'id')::uuid, 'beam_no', v_no, 'ends', private.txt(v_ends),
            'length', private.txt(v_len), 'weight', private.txt(v_wt), 'yarn_lbs', private.txt(v_yarn),
            'pickup_pct', case when v_wt > 0 then private.txt((v_wt - v_yarn) / v_yarn * 100) end);
    end loop;
    return v_out;
end $$;

create function private.doc_sizing_output(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order    record;
    v_party    public.party;
    v_on       date := (ctx ->> 'date')::date;
    v_beams    jsonb;
    v_close    boolean := coalesce((d ->> 'close')::boolean, true);
    v_returned numeric := private.num(d, 'returned', 0, false);
    v_in       numeric;
    v_before   numeric;
    v_waste    numeric := 0;
    v_expected numeric;
    v_bill     numeric;
    v_due      date;
    v_bill_id  uuid;
    v_who      jsonb;
    v_beam     jsonb;
    v_uses     text[];
    v_creates  text[];
    v_earlier  text[];
    n          integer := 0;
begin
    select * into v_order from private.sizing_order where id = (d ->> 'input_id')::uuid;
    if not found or v_order.closed then
        perform private.block('input_id', 'the sizing order is closed or does not exist');
    end if;
    v_party := private.need_party(v_order.party_id::text, null);
    v_beams := private.beam_rows(d -> 'beams_in', v_order.ends::numeric, v_order.count::numeric);
    if jsonb_array_length(v_beams) = 0 and not v_close then
        perform private.block('beams_in', 'add a beam, or close the order');
    end if;
    select coalesce(sum((value ->> 'yarn_lbs')::numeric), 0) into v_in from jsonb_array_elements(v_beams);
    select coalesce(sum((select coalesce(sum((b.value ->> 'yarn_lbs')::numeric), 0)
                         from jsonb_array_elements(o.data -> 'beams_in') b) + (o.data ->> 'returned')::numeric), 0),
           array_agg('so:' || o.id)
      into v_before, v_earlier
      from public.document o
     where o.doc_type = 'sizing_output' and o.status = 'active' and o.data ->> 'input_id' = v_order.id::text;
    if v_before + v_in + v_returned > v_order.weight then
        perform private.block('returned', 'yarn in beams and returned is more than was sent');
    end if;
    if v_close then
        v_waste := v_order.weight - v_before - v_in - v_returned;
    end if;
    v_expected := round(v_order.rate * case v_order.rate_basis when 'beam' then jsonb_array_length(v_beams)
                                        else v_in + v_returned + v_waste end, 6);
    v_bill := private.num(d, 'bill', v_expected, false);
    v_due := coalesce(nullif(d ->> 'due_date', '')::date, v_on + v_party.credit_days);
    v_who := private.owner_of(v_order.owner, v_order.owner_party_id);

    if v_in + v_returned + v_waste <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_out', 'at_sizing', -(v_in + v_returned + v_waste), 'lbs', v_who,
            jsonb_build_object('lot_id', v_order.lot_id, 'sizing_party_id', v_party.id,
                               'sizing_input_id', v_order.id));
    end if;
    v_creates := array['so:' || (ctx ->> 'source_id')];
    for v_beam in select value from jsonb_array_elements(v_beams) loop
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_out', 'beams_ready', 1, 'beam', v_who,
            jsonb_build_object('beam_id', v_beam ->> 'id'));
        v_creates := v_creates || ('beam:' || (v_beam ->> 'id'));
    end loop;
    if v_returned <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_out', 'tana_store', v_returned, 'lbs', v_who,
            jsonb_build_object('lot_id', v_order.lot_id));
    end if;
    if v_waste <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_out', 'waste', v_waste, 'lbs', v_who,
            jsonb_build_object('lot_id', v_order.lot_id, 'waste_source', 'sizing'));
    end if;
    if v_bill > 0 then
        v_bill_id := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'sizing_out', 'direction', 'payable',
            'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_bill));
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'sizing_bill', 'party_id', v_party.id,
            'debit', 0, 'credit', v_bill));
        perform private.apply_advances(ctx, v_party.id, v_bill_id);
    end if;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'inward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'sizing_output', 'items', 'Sized beams',
        'package_count', jsonb_array_length(v_beams)::text, 'vehicle_no', coalesce(d ->> 'vehicle_no', ''),
        'returnable', false));

    v_uses := array['si:' || v_order.id, 'lot:' || v_order.lot_id, 'order:' || v_order.order_id];
    if v_close and v_earlier is not null then
        v_uses := v_uses || v_earlier;
    end if;
    return private.result(d || jsonb_build_object('party_id', v_party.id, 'beams_in', v_beams,
            'returned', private.txt(v_returned), 'close', v_close, 'wastage', private.txt(v_waste),
            'wastage_pct', private.txt(v_waste / v_order.weight * 100), 'expected_bill', private.txt(v_expected),
            'bill', private.txt(v_bill), 'due_date', v_due, 'lot_id', v_order.lot_id,
            'quality_id', v_order.quality_id, 'count', v_order.count, 'owner', v_order.owner,
            'owner_party_id', v_order.owner_party_id, 'order_id', v_order.order_id),
        v_party.id, v_uses, v_creates);
end $$;

create function private.doc_client_beams(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_quality public.quality;
    v_order   text := nullif(d ->> 'order_id', '');
    v_beams   jsonb;
    v_beam    jsonb;
    v_creates text[] := '{}';
    n         integer := 0;
begin
    v_party := private.need_party(d ->> 'party_id', array['Job Work Client']);
    v_quality := private.need_quality(d ->> 'quality_id');
    perform private.need_order(v_order, 'client', v_party.id);
    v_beams := private.beam_rows(d -> 'beams_in', v_quality.epi * v_quality.width_in, v_quality.tana_count);
    if jsonb_array_length(v_beams) = 0 then
        perform private.block('beams_in', 'add a beam');
    end if;
    for v_beam in select value from jsonb_array_elements(v_beams) loop
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_out', 'beams_ready', 1, 'beam',
            private.owner_of('client', v_party.id), jsonb_build_object('beam_id', v_beam ->> 'id'));
        v_creates := v_creates || ('beam:' || (v_beam ->> 'id'));
    end loop;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'inward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'client_beams', 'items', 'Client beams',
        'package_count', jsonb_array_length(v_beams)::text, 'vehicle_no', coalesce(d ->> 'vehicle_no', ''),
        'returnable', false));
    return private.result(d || jsonb_build_object('beams_in', v_beams, 'order_id', v_order,
            'count', private.txt(v_quality.tana_count), 'lot_id', null, 'owner', 'client',
            'owner_party_id', v_party.id),
        v_party.id, array['order:' || v_order], v_creates);
end $$;

-- Looms ------------------------------------------------------------------------------------------------------------
create function private.need_loom(p_id text) returns public.loom
language plpgsql stable set search_path = '' as $$
declare
    v public.loom;
begin
    select * into v from public.loom where id = p_id::uuid;
    if not found or not v.active then
        raise exception 'loom_id: choose an active loom';
    end if;
    return v;
end $$;

create function private.need_employee(p_id text, p_field text) returns void
language plpgsql stable set search_path = '' as $$
begin
    if p_id is not null and not exists (select 1 from public.employee where id = p_id::uuid and active) then
        raise exception '%: choose an active employee', p_field;
    end if;
end $$;

-- (lot, lbs) still to be moved to waste for a beam, and the production entries that covers
create function private.bana_waste_due(p_load uuid) returns jsonb
language sql stable set search_path = '' as $$
    with covered as (
        select w.value as id from public.document d, jsonb_array_elements_text(d.data -> 'waste_rows') w
        where d.status = 'active'),
    due as (
        select d.id, d.data from public.document d
        where d.doc_type = 'production' and d.status = 'active' and d.data ->> 'load_id' = p_load::text
          and d.id::text not in (select id from covered))
    select jsonb_build_object(
        'rows', coalesce((select jsonb_agg(id order by id) from due), '[]'),
        'lots', coalesce((select jsonb_agg(jsonb_build_object('lot', lot, 'lbs', lbs) order by lot collate "C")
                          from (select data ->> 'bana_lot_id' as lot,
                                       sum((data ->> 'bana_lbs')::numeric - (data ->> 'bana_expected')::numeric) as lbs
                                from due where data ->> 'bana_lot_id' is not null group by 1) x
                          where lbs > 0), '[]'))
$$;

create function private.post_bana_waste(ctx jsonb, n integer, p_source text, p_lots jsonb, p_owner jsonb)
returns void language plpgsql security definer set search_path = '' as $$
declare
    v_lot jsonb;
    i     integer := n;
begin
    for v_lot in select value from jsonb_array_elements(p_lots) loop
        i := i + 1;
        perform private.movement(ctx, i, p_source, 'waste', (v_lot ->> 'lbs')::numeric, 'lbs', p_owner,
            jsonb_build_object('lot_id', v_lot ->> 'lot', 'waste_source', 'bana'));
    end loop;
end $$;

create function private.doc_beam_loading(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_loom public.loom;
    v_beam record;
    v_who  jsonb;
begin
    v_loom := private.need_loom(d ->> 'loom_id');
    if exists (select 1 from private.beam_load where loom_id = v_loom.id and not finished) then
        perform private.block('loom_id', 'this loom already has a beam');
    end if;
    select * into v_beam from private.beam where id = (d ->> 'beam_id')::uuid;
    if not found or v_beam.status <> 'Ready' then
        perform private.block('beam_id', 'the beam is not ready');
    end if;
    perform private.need_employee(d ->> 'fitter_id', 'fitter_id');
    v_who := private.owner_of(v_beam.owner, v_beam.owner_party_id);
    perform private.movement(ctx, 1, 'beam_load', 'beams_ready', -1, 'beam', v_who,
        jsonb_build_object('beam_id', v_beam.id));
    perform private.movement(ctx, 2, 'beam_load', 'on_loom', v_beam.length, 'm', v_who,
        jsonb_build_object('beam_id', v_beam.id, 'loom_id', v_loom.id));
    return private.result(d, null, array['beam:' || v_beam.id], array['load:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_beam_finish(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_load  record;
    v_beam  record;
    v_left  numeric;
    v_waste numeric;
    v_due   jsonb;
    v_who   jsonb;
    v_uses  text[];
    n       integer := 0;
begin
    select * into v_load from private.beam_load where id = (d ->> 'load_id')::uuid;
    if not found or v_load.finished then
        perform private.block('load_id', 'this beam is already finished');
    end if;
    if (ctx ->> 'date')::date < v_load.doc_date then
        perform private.block('date', 'is before the beam was loaded');
    end if;
    select * into v_beam from private.beam where id = v_load.beam_id;
    v_left := private.stock('on_loom', p_beam => v_beam.id);
    v_waste := round(greatest(v_left, 0) * v_beam.yarn_lbs / v_beam.length, 6);
    v_due := private.bana_waste_due(v_load.id);
    v_who := private.owner_of(v_beam.owner, v_beam.owner_party_id);
    if v_left <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'beam_finished', 'on_loom', -v_left, 'm', v_who,
            jsonb_build_object('beam_id', v_beam.id, 'loom_id', v_load.loom_id));
    end if;
    if v_waste <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'beam_finished', 'waste', v_waste, 'lbs', v_who,
            jsonb_build_object('beam_id', v_beam.id, 'waste_source', 'beam_ends'));
    end if;
    perform private.post_bana_waste(ctx, n, 'beam_finished', v_due -> 'lots', v_who);
    select array['load:' || v_load.id] || coalesce(array_agg('prod:' || value), '{}') into v_uses
      from jsonb_array_elements_text(v_due -> 'rows');
    return private.result(d || jsonb_build_object('loom_id', v_load.loom_id, 'beam_id', v_beam.id,
            'meters_left', private.txt(v_left), 'waste_lbs', private.txt(v_waste), 'waste_rows', v_due -> 'rows'),
        null, v_uses, array['finish:' || v_load.id]);
end $$;

create function private.running(p_loom text, p_on date, out loom public.loom, out load_id uuid, out beam_id uuid,
                                out owner text, out owner_party_id uuid, out lot_id uuid, out quality public.quality)
language plpgsql stable set search_path = '' as $$
declare
    v_load record;
    v_beam record;
begin
    loom := private.need_loom(p_loom);
    select * into v_load from private.beam_load l where l.loom_id = (loom).id and not l.finished
     order by l.doc_date limit 1;
    if not found then
        raise exception 'loom_id: there is no beam on this loom';
    end if;
    if p_on < v_load.doc_date then
        raise exception 'date: is before the beam was loaded';
    end if;
    select * into v_beam from private.beam b where b.id = v_load.beam_id;
    load_id := v_load.id;
    beam_id := v_beam.id;
    owner := v_beam.owner;
    owner_party_id := v_beam.owner_party_id;
    lot_id := v_beam.lot_id;
    quality := private.need_quality(v_beam.quality_id::text);
end $$;

create function private.doc_production(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    r          record;
    v_q        public.quality;
    v_hours    numeric;
    v_weaver   text;
    v_meters   numeric := private.num(d, 'meters', null, false);
    v_per_hour numeric;
    v_stop     numeric := private.num(d, 'stop_min', 0, false);
    v_reason   text;
    v_used     numeric;
    v_bana_m   numeric;
    v_expected numeric;
    v_bana     numeric := private.num(d, 'bana_lbs', 0, false);
    v_lot      record;
    v_lot_id   uuid;
    v_entry    boolean := private.setting('bana_wastage_posting') = 'entry';
    v_who      jsonb;
    n          integer := 0;
begin
    r := private.running(d ->> 'loom_id', v_on);
    v_q := r.quality;
    select (s.value ->> 'hours')::numeric into v_hours from public.app_setting a, jsonb_array_elements(a.value) s
     where a.key = 'shifts' and s.value ->> 'name' = d ->> 'shift';
    if v_hours is null then
        perform private.block('shift', 'choose a shift from Settings');
    end if;
    if exists (select 1 from public.document where doc_type = 'production' and status = 'active'
               and data ->> 'loom_id' = (r.loom).id::text and doc_date = v_on and data ->> 'shift' = d ->> 'shift') then
        perform private.block('shift', 'this loom already has an entry for this date and shift');
    end if;
    v_weaver := coalesce(nullif(d ->> 'weaver_id', ''), (r.loom).default_weaver_id::text);
    perform private.need_employee(v_weaver, 'weaver_id');
    v_per_hour := (r.loom).rpm * 60 / (v_q.ppi * 39.37);
    if v_meters > round(v_per_hour * v_hours, 6) then
        perform private.block('meters', 'the loom cannot make that many meters in this shift');
    end if;
    if v_stop > v_hours * 60 then
        perform private.block('stop_min', 'is longer than the shift');
    end if;
    if v_stop > 0 then
        v_reason := private.one_of(d, 'stop_reason', array['Warp break', 'Weft break', 'Beam change', 'Power cut',
                                   'No weaver', 'Mechanical', 'Air pressure', 'Other']);
    end if;
    v_used := round(v_meters * (1 + v_q.tana_crimp_pct / 100), 6);
    v_bana_m := v_q.ppi * 39.37 * (v_q.width_in * (1 + v_q.bana_crimp_pct / 100)) / 36 / (840 * v_q.bana_count);
    v_expected := round(v_meters * v_bana_m, 6);
    if v_bana > 0 or nullif(d ->> 'bana_lot_id', '') is not null then
        select * into v_lot from private.yarn_lot where id = (d ->> 'bana_lot_id')::uuid;
        if not found or v_lot.use <> 'Bana' then
            perform private.block('bana_lot_id', 'choose a bana lot');
        end if;
        if v_lot.count::numeric <> v_q.bana_count then
            perform private.block('bana_lot_id', 'the count is not the beam''s bana count');
        end if;
        if (v_lot.owner, v_lot.owner_party_id) is distinct from (r.owner, r.owner_party_id) then
            perform private.block('bana_lot_id', 'the yarn has a different owner from the beam');
        end if;
        if v_bana > private.stock('bana_store', p_lot => v_lot.id) then
            perform private.block('bana_lbs', 'more than the lot balance');
        end if;
        v_lot_id := v_lot.id;
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    if v_bana > 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'production', 'bana_store', -v_bana, 'lbs', v_who,
            jsonb_build_object('lot_id', v_lot_id));
    end if;
    if v_used > 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'production', 'on_loom', -v_used, 'm', v_who,
            jsonb_build_object('beam_id', r.beam_id, 'loom_id', (r.loom).id));
    end if;
    if v_entry and v_lot_id is not null and v_bana > v_expected then
        perform private.post_bana_waste(ctx, n, 'production',
            jsonb_build_array(jsonb_build_object('lot', v_lot_id, 'lbs', v_bana - v_expected)), v_who);
    end if;
    return private.result(d || jsonb_build_object('hours', private.txt(v_hours), 'load_id', r.load_id,
            'beam_id', r.beam_id, 'quality_id', v_q.id, 'weaver_id', v_weaver, 'meters', private.txt(v_meters),
            'bana_lot_id', v_lot_id, 'bana_lbs', private.txt(v_bana), 'bana_expected', private.txt(v_expected),
            'stop_min', private.txt(v_stop), 'stop_reason', v_reason,
            'max_meters', private.txt(v_per_hour * v_hours),
            'efficiency', private.txt(v_meters / (v_per_hour * v_hours) * 100),
            'running_efficiency', case when v_stop < v_hours * 60
                then private.txt(v_meters / ((r.loom).rpm * (v_hours * 60 - v_stop) / (v_q.ppi * 39.37)) * 100) end,
            'picks', private.txt(v_meters * case when private.setting('pick_rate_unit') = 'yard' then 1.0936 else 1 end
                                 * v_q.ppi),
            'tana_used', private.txt(v_used),
            'waste_rows', case when v_entry then jsonb_build_array(ctx ->> 'source_id') else '[]' end),
        null, array['load:' || r.load_id, 'lot:' || v_lot_id], array['prod:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_doffing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on     date := (ctx ->> 'date')::date;
    r        record;
    v_q      public.quality;
    v_meters numeric := private.num(d, 'meters', null, true);
    v_grade  text := private.one_of(d, 'grade', array['A', 'B', 'Rag'], 'A');
    v_weight numeric := private.num(d, 'weight_kg', 0, false);
    v_last   date;
    v_lots   jsonb;
    v_due    jsonb := '{"rows": [], "lots": []}';
    v_who    jsonb;
    v_uses   text[];
begin
    r := private.running(d ->> 'loom_id', v_on);
    v_q := r.quality;
    select max(doc_date) into v_last from public.document
     where doc_type = 'doffing' and status = 'active' and data ->> 'load_id' = r.load_id::text and doc_date <= v_on;
    select coalesce(jsonb_agg(lot order by lot collate "C"), '[]') into v_lots from (
        select distinct data ->> 'bana_lot_id' as lot from public.document
         where doc_type = 'production' and status = 'active' and data ->> 'load_id' = r.load_id::text
           and data ->> 'bana_lot_id' is not null and doc_date <= v_on and (v_last is null or doc_date >= v_last)) x;
    if private.setting('bana_wastage_posting') = 'doffing' then
        v_due := private.bana_waste_due(r.load_id);
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    perform private.movement(ctx, 1, 'doffing', 'grey_cloth', v_meters, 'm', v_who,
        jsonb_build_object('than_id', ctx ->> 'source_id', 'quality_id', v_q.id, 'grade', v_grade));
    perform private.post_bana_waste(ctx, 1, 'doffing', v_due -> 'lots', v_who);
    select array['load:' || r.load_id] || coalesce(array_agg('prod:' || value), '{}') into v_uses
      from jsonb_array_elements_text(v_due -> 'rows');
    return private.result(d || jsonb_build_object('load_id', r.load_id, 'beam_id', r.beam_id, 'quality_id', v_q.id,
            'owner', r.owner, 'owner_party_id', r.owner_party_id, 'tana_lot_id', r.lot_id, 'bana_lot_ids', v_lots,
            'meters', private.txt(v_meters), 'grade', v_grade, 'weight_kg', private.txt(v_weight), 'cost', null,
            'measured_gsm', case when v_weight > 0
                then private.txt(v_weight * 1000 / (v_meters * v_q.width_in * 0.0254)) end,
            'waste_rows', v_due -> 'rows'),
        null, v_uses, array['than:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_loom_state(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    perform private.need_loom(d ->> 'loom_id');
    perform private.one_of(d, 'state', array['Running', 'Stopped', 'Repair']);
    return private.result(d, null, '{}', '{}');
end $$;

create function private.doc_job_order(ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_quality public.quality;
begin
    v_party := private.need_party(d ->> 'party_id', array['Job Work Client']);
    v_quality := private.need_quality(d ->> 'quality_id');
    if p_old is not null and exists (
        select 1 from public.document o, jsonb_array_elements_text(o.uses) u
        where o.status = 'active' and u = 'order:' || (ctx ->> 'source_id'))
       and (p_old ->> 'party_id', p_old ->> 'quality_id') is distinct from (v_party.id::text, v_quality.id::text) then
        perform private.block('party_id', 'yarn or cloth is already recorded on this order');
    end if;
    return private.result(d || jsonb_build_object('meters', private.txt(private.num(d, 'meters', null, true)),
            'rate', private.txt(private.num(d, 'rate', null, false)),
            'wastage_pct', private.txt(private.num(d, 'wastage_pct', private.setting('wastage_pct')::numeric, false)),
            'closed', coalesce((d ->> 'closed')::boolean, false)),
        v_party.id, '{}', array['order:' || (ctx ->> 'source_id')]);
end $$;

create function private.apply_document(p_type text, ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    case p_type  -- never build a function name from input
        when 'bora_entry' then return private.doc_bora_entry(ctx, d);
        when 'payment' then return private.doc_payment(ctx, d);
        when 'sizing_input' then return private.doc_sizing_input(ctx, d);
        when 'sizing_output' then return private.doc_sizing_output(ctx, d);
        when 'client_beams' then return private.doc_client_beams(ctx, d);
        when 'beam_loading' then return private.doc_beam_loading(ctx, d);
        when 'beam_finish' then return private.doc_beam_finish(ctx, d);
        when 'production' then return private.doc_production(ctx, d);
        when 'doffing' then return private.doc_doffing(ctx, d);
        when 'loom_state' then return private.doc_loom_state(ctx, d);
        when 'job_order' then return private.doc_job_order(ctx, d, p_old);
    end case;
end $$;

-- INV-05 backstop: nothing a document touched may be left below zero. Cloth on a loom may overrun.
create function private.check_not_negative(p_source uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
    if exists (
        select 1 from (select distinct place, lot_id, beam_id, than_id, sizing_input_id, waste_source, owner, unit
                       from public.stock_movement where source_id = p_source and place <> 'on_loom') t
        where (select sum(m.quantity) from public.stock_movement m where m.place = t.place
               and m.lot_id is not distinct from t.lot_id and m.beam_id is not distinct from t.beam_id
               and m.than_id is not distinct from t.than_id
               and m.sizing_input_id is not distinct from t.sizing_input_id
               and m.waste_source is not distinct from t.waste_source and m.owner = t.owner and m.unit = t.unit) < 0)
    then
        raise exception 'stock: this would leave less than nothing' using errcode = '23514';
    end if;
end $$;

create function private.store_document(p_id uuid, p_type text, ctx jsonb, p_built jsonb, p_version integer,
                                       p_creator uuid, p_parent uuid) returns void
language sql security definer set search_path = '' as $$
    insert into public.document (id, doc_type, doc_no, doc_date, party_id, data, uses, creates, parent_id, status,
                                 version, created_by)
    values (p_id, p_type, ctx ->> 'source_no', (ctx ->> 'date')::date, (p_built ->> 'party_id')::uuid,
            p_built -> 'data', p_built -> 'uses', p_built -> 'creates', p_parent, 'active', p_version, p_creator)
    on conflict (id) do update set doc_date = excluded.doc_date, party_id = excluded.party_id, data = excluded.data,
        uses = excluded.uses, creates = excluded.creates, status = 'active', cancel_reason = null,
        version = excluded.version, updated_at = now()
$$;

create function public.sf_save_document(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid     uuid := (select auth.uid());
    v_doc     uuid := (payload ->> 'client_doc_id')::uuid;
    v_id      uuid := (payload ->> 'id')::uuid;
    v_type    text := payload ->> 'doc_type';
    v_action  text := payload ->> 'action';
    v_post    uuid := coalesce((payload ->> 'post_id')::uuid, (payload ->> 'client_doc_id')::uuid);
    v_reason  text := btrim(coalesce(payload ->> 'reason', ''));
    v_data    jsonb := coalesce(payload -> 'data', '{}');
    v_menu    text := private.doc_menu(payload ->> 'doc_type');
    v_old     public.document;
    v_child   public.document;
    v_found   boolean;
    v_version integer := 1;
    v_ctx     jsonb;
    v_child_ctx jsonb;
    v_built   jsonb;
    v_pay     jsonb;
    v_perm    text;
    v_users   text;
    v_bill    uuid;
    v_pay_id  uuid;
    v_result  jsonb;
    v_claimed jsonb;
begin
    if v_doc is null or v_id is null or v_menu is null or v_action is null or v_action not in ('save', 'cancel') then
        return jsonb_build_object('status', 'rejected', 'reason', 'this entry is incomplete');
    end if;
    if not private.has_perm(v_menu, 'view') then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: your role cannot use this screen');
    end if;
    v_claimed := private.claim_doc(v_doc, 'sf_save_document', v_uid);
    if v_claimed is not null then
        return v_claimed;
    end if;
    perform pg_advisory_xact_lock(hashtext('stockflow.posting'));  -- one posting at a time: checks cannot race
    begin
        select * into v_old from public.document where id = v_id for update;
        v_found := found;
        if not v_found then
            if v_action <> 'save' or coalesce((payload ->> 'base_version')::integer, 0) <> 0 then
                perform private.block('entry', 'does not exist on the server');
            end if;
            if not private.has_perm(v_menu, 'add') then
                perform private.block('PERM', 'your role cannot add this');
            end if;
            if private.pc_duty_refusal(v_type, coalesce(payload ->> 'device_code', '')) is not null then
                perform private.block('PC', private.pc_duty_refusal(v_type, coalesce(payload ->> 'device_code', '')));
            end if;
        else
            if (payload ->> 'base_version')::integer is distinct from v_old.version then
                raise exception using errcode = 'SF409', message = 'changed elsewhere';
            end if;
            v_perm := case v_action when 'save' then 'edit' else 'cancel' end;
            if v_old.doc_type <> v_type or v_old.status = 'cancelled' or v_old.parent_id is not null then
                perform private.block('entry', 'cannot be changed');
            end if;
            if not private.has_perm(v_menu, v_perm) and not (
                v_perm = 'edit' and private.current_app_role() = 'manager'
                and private.setting('manager_edit_own_same_day')::boolean and v_old.created_by = v_uid
                and (v_old.created_at at time zone 'Asia/Karachi')::date = (now() at time zone 'Asia/Karachi')::date)
            then
                perform private.block('PERM', 'your role cannot ' || v_perm || ' saved entries');
            end if;
            if v_reason = '' then
                perform private.block('reason', 'required');
            end if;
            if not (v_action = 'save' and v_type = 'job_order') then
                select string_agg(distinct d.doc_no, ', ') into v_users
                  from public.document d, jsonb_array_elements_text(d.uses) u
                 where d.status = 'active' and d.id <> v_id and d.parent_id is distinct from v_id
                   and v_old.creates ? u;
                if v_users is not null then
                    perform private.block('entry', 'cannot change: already used by ' || v_users);
                end if;
            end if;
            v_version := v_old.version + 1;
        end if;
        v_ctx := jsonb_build_object('post_id', v_post, 'user_id', v_uid, 'source_id', v_id,
            'source_no', coalesce(v_old.doc_no, payload ->> 'doc_no'), 'version', v_version,
            'date', case v_action when 'save' then (v_data ->> 'date')::date else v_old.doc_date end);
        if exists (select 1 from public.month_lock where locked
                   and month = date_trunc('month', (v_ctx ->> 'date')::date)::date) then
            perform private.block('date', 'the month is locked');
        end if;

        if v_found then  -- undo the books and set the old version aside, so the new one is checked without it
            for v_child in select * from public.document where parent_id = v_id and status = 'active' loop
                v_child_ctx := v_ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 1),
                    'source_id', v_child.id, 'source_no', v_child.doc_no, 'date', v_child.doc_date);
                perform private.reverse_source(v_child_ctx, v_reason, false);
                update public.document set status = 'cancelled', version = v_version,
                       cancel_reason = v_reason where id = v_child.id;
            end loop;
            perform private.reverse_source(v_ctx, v_reason, false);
            update public.document set status = 'cancelled', version = v_version, cancel_reason = v_reason,
                   updated_at = now() where id = v_id;
        end if;

        if v_action = 'save' then
            v_built := private.apply_document(v_type, v_ctx, v_data, case when v_found then v_old.data end);
            perform private.store_document(v_id, v_type, v_ctx, v_built, v_version,
                                           coalesce(v_old.created_by, v_uid), null);
            if v_type = 'bora_entry' and (v_built -> 'data' ->> 'paid_now')::numeric > 0 then  -- FIN-11
                v_pay_id := (v_built -> 'data' ->> 'payment_id')::uuid;
                select b.id into v_bill from public.bill b where b.source_id = v_id
                   and not exists (select 1 from public.bill_void x where x.bill_id = b.id);
                v_child_ctx := v_ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 1),
                    'source_id', v_pay_id, 'source_no', v_built -> 'data' ->> 'payment_no');
                v_pay := private.doc_payment(v_child_ctx, jsonb_build_object('date', v_ctx ->> 'date',
                    'party_id', v_built ->> 'party_id', 'amount', v_built -> 'data' ->> 'paid_now',
                    'account_id', v_built -> 'data' ->> 'paid_from',
                    'notes', 'Paid now with ' || (v_ctx ->> 'source_no'),
                    'allocations', jsonb_build_array(jsonb_build_object('bill_id', v_bill,
                        'amount', v_built -> 'data' ->> 'paid_now'))));
                perform private.store_document(v_pay_id, 'payment', v_child_ctx, v_pay, v_version,
                                               coalesce(v_old.created_by, v_uid), v_id);
            end if;
        end if;
        perform private.check_not_negative(v_id);
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, case when v_action = 'cancel' then 'Cancelled' when v_found then 'Edited' else 'Created' end,
                v_type, v_id::text, jsonb_build_object('reason', v_reason,
                    'old', case when v_found then v_old.data end, 'new', v_built -> 'data'));
        v_result := jsonb_build_object('status', 'applied', 'version', v_version);
    exception
        when sqlstate 'SF409' then
            v_result := jsonb_build_object('status', 'conflict', 'version', v_old.version,
                                           'reason', 'this entry was changed on another PC');
        when raise_exception or check_violation or unique_violation or data_exception or not_null_violation
             or foreign_key_violation or case_not_found then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;
revoke all on function public.sf_save_document(jsonb) from public, anon;
grant execute on function public.sf_save_document(jsonb) to authenticated;

-- helpers are for the functions above only
do $$
declare
    f record;
begin
    for f in select p.oid::regprocedure as sig from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where n.nspname = 'private' and (p.proname like 'doc\_%' or p.proname in ('setting', 'block', 'num', 'txt',
                 'one_of', 'need_party', 'need_quality', 'need_order', 'stock', 'bill_balance', 'apply_advances',
                 'movement', 'owner_of', 'result', 'beam_rows', 'need_loom', 'need_employee', 'bana_waste_due',
                 'post_bana_waste', 'running', 'apply_document', 'check_not_negative', 'store_document'))
               and p.proname <> 'doc_menu'
    loop
        execute format('revoke all on function %s from public, anon, authenticated', f.sig);
    end loop;
end $$;

-- the Owner can send an orphaned entry of this kind too (SYNC-09)
create or replace function public.sf_approve_entry(p_rpc text, p_author uuid, p_reason text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
    v_result jsonb;
begin
    if private.current_app_role() is distinct from 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner approves entries');
    end if;
    if coalesce(btrim(p_reason), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'a reason is required');
    end if;
    -- one branch per posting function; never build a function name from input
    case p_rpc
        when 'sf_upsert_party' then v_result := public.sf_upsert_party(payload);
        when 'sf_upsert_setting' then v_result := public.sf_upsert_setting(payload);
        when 'sf_upsert_quality' then v_result := public.sf_upsert_quality(payload);
        when 'sf_upsert_employee' then v_result := public.sf_upsert_employee(payload);
        when 'sf_upsert_loom' then v_result := public.sf_upsert_loom(payload);
        when 'sf_upsert_expense_head' then v_result := public.sf_upsert_expense_head(payload);
        when 'sf_upsert_account' then v_result := public.sf_upsert_account(payload);
        when 'sf_save_document' then v_result := public.sf_save_document(payload);
        else return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end case;
    if v_result ->> 'status' <> 'duplicate' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Approve entry', p_rpc, coalesce(payload ->> 'id', payload ->> 'key', ''), jsonb_build_object(
            'client_doc_id', payload ->> 'client_doc_id', 'reason', btrim(p_reason), 'outcome', v_result ->> 'status',
            'author_id', p_author,
            'author_name', (select full_name from public.app_user where user_id = p_author),
            'approved_by_name', (select full_name from public.app_user where user_id = v_uid)));
    end if;
    return v_result;
end $$;
