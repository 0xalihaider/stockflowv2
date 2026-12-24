-- Phase 7 (PRD v3 Part 9; BR-50 to BR-57, BR-73 to BR-76, INV-10, INV-R12, FIN-23, FIN-30 to FIN-35, FIN-73):
-- Sales Invoice, Other Sales, Dispatch Gatepass, Left Gate, Sales Return, delivery waiting for a gatepass.
-- Keep in step with services/ops/sales.py and services/ops/inventory.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('sales_invoice.doc_no', false, false, null, true),
    ('sales_invoice.date', false, false, null, true),
    ('sales_invoice.status', false, false, null, true),
    ('sales_invoice.created_by', false, false, null, true),
    ('sales_invoice.party_id', true, false, null, false),
    ('sales_invoice.delivery_address', false, false, null, false),
    ('sales_invoice.item', true, false, null, false),
    ('sales_invoice.quantity', false, false, null, false),
    ('sales_invoice.rate', true, false, null, false),
    ('sales_invoice.amount', false, false, null, false),
    ('sales_invoice.subtotal', false, false, null, false),
    ('sales_invoice.discount', false, false, null, false),
    ('sales_invoice.freight', false, false, null, false),
    ('sales_invoice.other_charges', false, false, null, false),
    ('sales_invoice.tax', false, false, null, false),
    ('sales_invoice.total', false, false, null, false),
    ('sales_invoice.received_now', false, false, null, false),
    ('sales_invoice.received_into', false, false, null, false),
    ('sales_invoice.credit_days', false, false, null, false),
    ('sales_invoice.due_date', false, false, null, false),
    ('sales_invoice.override_reason', false, false, null, false),
    ('sales_invoice.cost_of_goods', false, false, 'view_costs_profit', false),
    ('sales_invoice.gross_profit', false, false, 'view_costs_profit', false),
    ('sales_invoice.vehicle_no', false, false, null, false),
    ('sales_invoice.driver_name', false, false, null, false),
    ('sales_invoice.notes', false, false, null, false),
    ('other_sale.doc_no', false, false, null, true),
    ('other_sale.date', false, false, null, true),
    ('other_sale.status', false, false, null, true),
    ('other_sale.created_by', false, false, null, true),
    ('other_sale.party_id', true, false, null, false),
    ('other_sale.delivery_address', false, false, null, false),
    ('other_sale.item', true, false, null, false),
    ('other_sale.quantity', false, false, null, false),
    ('other_sale.rate', true, false, null, false),
    ('other_sale.amount', false, false, null, false),
    ('other_sale.subtotal', false, false, null, false),
    ('other_sale.discount', false, false, null, false),
    ('other_sale.freight', false, false, null, false),
    ('other_sale.other_charges', false, false, null, false),
    ('other_sale.tax', false, false, null, false),
    ('other_sale.total', false, false, null, false),
    ('other_sale.received_now', false, false, null, false),
    ('other_sale.received_into', false, false, null, false),
    ('other_sale.credit_days', false, false, null, false),
    ('other_sale.due_date', false, false, null, false),
    ('other_sale.override_reason', false, false, null, false),
    ('other_sale.cost_of_goods', false, false, 'view_costs_profit', false),
    ('other_sale.gross_profit', false, false, 'view_costs_profit', false),
    ('other_sale.vehicle_no', false, false, null, false),
    ('other_sale.driver_name', false, false, null, false),
    ('other_sale.notes', false, false, null, false),
    ('dispatch_gatepass.doc_no', false, false, null, true),
    ('dispatch_gatepass.date', false, false, null, true),
    ('dispatch_gatepass.status', false, false, null, true),
    ('dispatch_gatepass.created_by', false, false, null, true),
    ('dispatch_gatepass.vehicle_no', true, false, null, false),
    ('dispatch_gatepass.driver_name', false, false, null, false),
    ('dispatch_gatepass.driver_phone', false, false, null, false),
    ('dispatch_gatepass.driver_cnic', false, false, null, false),
    ('dispatch_gatepass.transporter', false, false, null, false),
    ('dispatch_gatepass.bilty_no', false, false, null, false),
    ('dispatch_gatepass.packages', false, false, null, false),
    ('dispatch_gatepass.loaded_by', false, false, null, false),
    ('dispatch_gatepass.checked_by', false, false, null, false),
    ('dispatch_gatepass.item', true, false, null, false),
    ('dispatch_gatepass.quantity', false, false, null, false),
    ('dispatch_gatepass.notes', false, false, null, false),
    ('gate_left.doc_no', false, false, null, true),
    ('gate_left.date', false, false, null, true),
    ('gate_left.status', false, false, null, true),
    ('gate_left.created_by', false, false, null, true),
    ('gate_left.gatepass_id', true, false, null, false),
    ('gate_left.left_time', true, false, null, false),
    ('sales_return.doc_no', false, false, null, true),
    ('sales_return.date', false, false, null, true),
    ('sales_return.status', false, false, null, true),
    ('sales_return.created_by', false, false, null, true),
    ('sales_return.return_reason', true, false, null, false),
    ('sales_return.item', true, false, null, false),
    ('sales_return.quantity', false, false, null, false),
    ('sales_return.return_grade', false, false, null, false),
    ('sales_return.amount', false, false, null, false),
    ('sales_return.settle', false, false, null, false),
    ('sales_return.account_id', false, false, null, false),
    ('sales_return.invoice_no', false, false, null, false),
    ('sales_return.total', false, false, null, false),
    ('sales_return.refund', false, false, null, false),
    ('sales_return.notes', false, false, null, false),
    ('sales_return.party_id', false, false, null, false),
    ('job_work_delivery.processing_charges', false, false, null, false)
on conflict (key) do nothing;

alter function private.setting_ok(text, jsonb) rename to setting_ok_p9;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'offline_over_limit' then
        return v in ('"follow_party"', '"block"');
    elsif k = 'sales_tax_pct' then
        return v is not null and private.setting_number_ok(v, 100, false);
    elsif k = 'return_charged_to_weaver' then
        return v is not null and jsonb_typeof(v) = 'boolean';
    end if;
    return private.setting_ok_p9(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

insert into public.app_setting (key, value) values
    ('offline_over_limit', '"follow_party"'), ('sales_tax_pct', '"0"'), ('return_charged_to_weaver', 'false')
on conflict (key) do nothing;

-- what of our own is in stock where an item is sold from (sales.stock_of)
create function private.sale_stock(p_kind text, p_item text, out have numeric, out unit text, out keys jsonb,
                                   out place text)
language plpgsql stable security definer set search_path = '' as $$
declare
    v_column text;
    r        record;
begin
    select x.place, x.col, x.unit into place, v_column, unit from (values
        ('grey', 'grey_cloth', 'than_id', 'm'), ('printed', 'printed', 'printed_lot_id', 'm'),
        ('packed', 'packed', 'packed_lot_id', ''), ('fent', 'fents', 'fent_lot_id', 'm'),
        ('tana', 'tana_store', 'lot_id', 'lbs'), ('bana', 'bana_store', 'lot_id', 'lbs'),
        ('waste', 'waste', 'waste_source', 'lbs')) x(kind, place, col, unit) where x.kind = p_kind;
    if place is null then
        perform private.block('lines', 'choose an item');
    end if;
    have := 0;
    keys := jsonb_build_object(v_column, p_item);
    for r in execute format(
        'select quality_id, grade, unit, sum(quantity) as total from public.stock_movement
          where place = $1 and %I::text = $2 and owner = ''own'' group by quality_id, grade, unit
         having sum(quantity) > 0 order by grade', v_column) using place, p_item
    loop
        if have = 0 then
            keys := keys || jsonb_strip_nulls(jsonb_build_object('quality_id', r.quality_id, 'grade', r.grade));
            unit := coalesce(nullif(unit, ''), r.unit);
        end if;
        have := have + r.total;
    end loop;
end $$;

create function private.sale_item(p_kind text, p_item text, out no text, out quality uuid, out cost numeric)
language plpgsql stable security definer set search_path = '' as $$
declare
    v_than public.document;
    v_lot  record;
begin
    if p_kind = 'grey' then
        select * into v_than from private.than_docs t where t.id = p_item::uuid and t.status = 'active';
        if not found then
            perform private.block('lines', 'choose a than');
        end if;
        no := v_than.doc_no;
        quality := (v_than.data ->> 'quality_id')::uuid;
        cost := (v_than.data ->> 'cost')::numeric / (v_than.data ->> 'meters')::numeric;
    elsif p_kind in ('printed', 'packed', 'fent') then
        select * into v_lot from private.processed_lot where id = p_item::uuid;
        if not found or v_lot.kind <> p_kind then
            perform private.block('lines', 'choose a ' || p_kind || ' lot');
        end if;
        no := v_lot.lot_no;
        quality := v_lot.quality_id;
        cost := nullif(v_lot.cost_per_unit::text, '')::numeric;
    elsif p_kind = 'waste' then
        no := replace(p_item, '_', ' ') || ' waste';
    else
        select y.lot_no, y.cost_per_lb::numeric into no, cost from private.yarn_lot y where y.id = p_item::uuid;
        if no is null then
            perform private.block('lines', 'choose a yarn lot');
        end if;
    end if;
end $$;

-- why a sale goes past the party's credit, or null (sales.credit_problem)
create function private.credit_problem(p_party uuid, p_total numeric, p_received numeric, p_on date) returns text
language plpgsql stable security definer set search_path = '' as $$
declare
    v_party public.party;
    v_new   numeric;
    v_days  integer;
    v_no    text;
begin
    if not private.feature_on('credit_limits') then
        return null;
    end if;
    select * into v_party from public.party where id = p_party;
    if coalesce(v_party.credit_limit, 0) = 0 then
        if p_received <> p_total then
            return 'the party buys for cash only: receive the whole total now';
        end if;
    else
        select coalesce(sum(debit - credit), 0) + p_total - p_received into v_new
          from public.ledger_line where party_id = p_party;
        if v_new > v_party.credit_limit then
            return format('the balance would be %s, over the credit limit of %s', private.txt(v_new),
                          private.txt(v_party.credit_limit));
        end if;
    end if;
    v_days := coalesce(v_party.overdue_block_days, private.setting('overdue_block_days')::integer);
    select b.bill_no into v_no from public.bill b
     where b.party_id = p_party and b.direction = 'receivable' and b.due_date < p_on - v_days
       and private.bill_balance(b.id) > 0 limit 1;
    if v_no is not null then
        return format('invoice %s is more than %s days overdue', v_no, v_days);
    end if;
    return null;
end $$;

create function private.doc_sale(ctx jsonb, d jsonb, p_type text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    v_party    public.party;
    v_line     jsonb;
    v_lines    jsonb := '[]';
    v_kind     text;
    v_item     text;
    v_info     record;
    v_stock    record;
    v_qty      numeric;
    v_rate     numeric;
    v_amount   numeric;
    v_sub      numeric := 0;
    v_cost     numeric := 0;
    v_costed   boolean := true;
    v_seen     text[] := '{}';
    v_uses     text[] := '{}';
    v_dispatch boolean := private.feature_on('dispatch_gatepass');
    v_disc     numeric := private.num(d, 'discount', 0, false);
    v_freight  numeric := private.num(d, 'freight', 0, false);
    v_other    numeric := private.num(d, 'other_charges', 0, false);
    v_recv     numeric := private.num(d, 'received_now', 0, false);
    v_pct      numeric;
    v_tax      numeric;
    v_total    numeric;
    v_days     numeric;
    v_due      date;
    v_account  uuid;
    v_problem  text;
    v_bill     uuid;
    v_left     numeric;
    v_part     numeric;
    v_g        record;
    n          integer := 0;
begin
    v_party := private.need_party(d ->> 'party_id', null);
    for v_line in select value from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        v_kind := split_part(v_line ->> 'item', '|', 1);
        v_item := split_part(v_line ->> 'item', '|', 2);
        if (p_type = 'sales_invoice' and v_kind not in ('grey', 'printed', 'packed', 'fent'))
           or (p_type = 'other_sale' and v_kind not in ('waste', 'tana', 'bana', 'fent')) then
            perform private.block('lines', v_kind || ' is not sold here');
        end if;
        if v_kind in ('printed', 'packed') and not private.feature_on('processing') then
            perform private.block('lines', 'Processing is switched off');
        end if;
        if (v_line ->> 'item') = any (v_seen) then
            perform private.block('lines', 'the same item twice');
        end if;
        v_seen := v_seen || (v_line ->> 'item');
        select * into v_info from private.sale_item(v_kind, v_item);
        select * into v_stock from private.sale_stock(v_kind, v_item);
        if v_stock.have <= 0 then
            perform private.block('lines', v_info.no || ' is not in stock');
        end if;
        v_qty := private.num(v_line, 'quantity', v_stock.have, true);
        if v_qty > v_stock.have then
            perform private.block('lines', format('only %s %s of %s are in stock', private.txt(v_stock.have),
                                                  v_stock.unit, v_info.no));
        end if;
        v_rate := private.num(v_line, 'rate', null, true);
        v_amount := round(v_qty * v_rate, 6);
        v_sub := v_sub + v_amount;
        if v_info.cost is null then
            v_costed := false;
        else
            v_cost := v_cost + round(v_info.cost * v_qty, 6);
        end if;
        v_lines := v_lines || jsonb_build_object('item', v_line ->> 'item', 'item_no', v_info.no,
            'sale_type', v_kind, 'quality_id', v_info.quality, 'quantity', private.txt(v_qty), 'unit', v_stock.unit,
            'rate', private.txt(v_rate), 'amount', private.txt(v_amount));
        if v_kind <> 'waste' then
            n := n + 1;
            perform private.movement(ctx, n, 'sale', v_stock.place, -v_qty, v_stock.unit,
                private.owner_of('own', null), v_stock.keys);
            v_uses := v_uses || (case v_kind when 'grey' then 'than' when 'printed' then 'plot'
                when 'packed' then 'klot' when 'fent' then 'flot' else 'lot' end || ':' || v_item);
        else
            v_left := v_qty;
            for v_g in select * from private.waste_groups(v_item) loop
                v_part := least(v_left, v_g.lbs);
                continue when v_part <= 0;
                n := n + 1;
                perform private.movement(ctx, n, 'sale', 'waste', -v_part, 'lbs', private.owner_of('own', null),
                    private.waste_keys(v_g.lot_id, v_g.beam_id, v_g.source));
                v_left := v_left - v_part;
            end loop;
        end if;
        if v_dispatch then
            n := n + 1;
            perform private.movement(ctx, n, 'sale', 'sold_awaiting_dispatch', v_qty, v_stock.unit,
                private.owner_of('own', null), v_stock.keys || jsonb_build_object('sale_id', ctx ->> 'source_id'));
        end if;
    end loop;
    if jsonb_array_length(v_lines) = 0 then
        perform private.block('lines', 'add at least one item');
    end if;
    if v_disc > v_sub then
        perform private.block('discount', 'more than the amount');
    end if;
    select coalesce(data ->> 'tax_pct', '0')::numeric into v_pct from public.document
     where id = (ctx ->> 'source_id')::uuid;
    v_pct := coalesce(v_pct, private.setting('sales_tax_pct')::numeric, 0);
    v_tax := round((v_sub - v_disc) * v_pct / 100, 6);
    v_total := round(v_sub - v_disc + v_freight + v_other + v_tax, 6);
    if v_recv > v_total then
        perform private.block('received_now', 'cannot be more than the sale');
    end if;
    if v_recv > 0 then
        select id into v_account from public.account where id = (d ->> 'received_into')::uuid and active;
        if v_account is null then
            perform private.block('received_into', 'choose an active account');
        end if;
    end if;
    v_days := private.num(d, 'credit_days', v_party.credit_days, false);
    v_due := v_on + v_days::integer;
    v_problem := private.credit_problem(v_party.id, v_total, v_recv, v_on);
    if v_problem is not null and v_party.over_limit_action = 'block' and private.has_flag('override_credit_limit')
       and btrim(coalesce(d ->> 'override_reason', '')) = '' then
        perform private.block('override_reason', v_problem || ': say why you allow it');
    end if;
    v_bill := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'sales_invoice', 'direction', 'receivable',
        'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_total));
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'sales_invoice', 'party_id', v_party.id,
        'debit', v_total, 'credit', 0));
    if v_recv > 0 then
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'receipt', 'account_id', v_account,
            'money_in', v_recv, 'money_out', 0, 'party_id', v_party.id));
        perform private.post_ledger(ctx, 2, jsonb_build_object('source_type', 'receipt', 'party_id', v_party.id,
            'debit', 0, 'credit', v_recv));
        perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'receipt', 'bill_id', v_bill,
            'amount', v_recv));
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id,
        'delivery_address', coalesce(d ->> 'delivery_address', ''), 'lines', v_lines,
        'subtotal', private.txt(v_sub), 'discount', private.txt(v_disc), 'freight', private.txt(v_freight),
        'other_charges', private.txt(v_other), 'tax_pct', case when v_pct <> 0 then private.txt(v_pct) end,
        'tax', case when v_tax <> 0 then private.txt(v_tax) end, 'total', private.txt(v_total),
        'received_now', private.txt(v_recv), 'received_into', v_account, 'credit_days', v_days::integer,
        'due_date', v_due, 'override_reason', coalesce(d ->> 'override_reason', ''),
        'cost_of_goods', case when v_costed then private.txt(v_cost) end,
        'gross_profit', case when v_costed then private.txt(round(v_sub - v_disc - v_cost, 6)) end,
        'dispatch', case when v_dispatch then 'gatepass' else 'at_save' end,
        'vehicle_no', case when v_dispatch then '' else coalesce(d ->> 'vehicle_no', '') end,
        'driver_name', case when v_dispatch then '' else coalesce(d ->> 'driver_name', '') end,
        'notes', coalesce(d ->> 'notes', '')),
        v_party.id, v_uses, array['sale:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_dispatch_gatepass(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_line  jsonb;
    v_lines jsonb := '[]';
    v_sale  public.document;
    v_move  public.stock_movement;
    v_key   uuid;
    v_text  text;
    v_col   text;
    v_have  numeric;
    v_qty   numeric;
    v_seen  text[] := '{}';
    v_uses  text[] := '{}';
    n       integer := 0;
begin
    if btrim(coalesce(d ->> 'vehicle_no', '')) = '' then
        perform private.block('vehicle_no', 'required');
    end if;
    for v_line in select value from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        v_key := split_part(v_line ->> 'item', '|', 1)::uuid;
        v_col := split_part(v_line ->> 'item', '|', 2);
        v_text := split_part(v_line ->> 'item', '|', 3);
        if (v_line ->> 'item') = any (v_seen) then
            perform private.block('lines', 'the same item twice');
        end if;
        v_seen := v_seen || (v_line ->> 'item');
        select * into v_move from public.stock_movement m
         where m.place = 'sold_awaiting_dispatch' and m.sale_id = v_key and to_jsonb(m) ->> v_col = v_text
           and m.quantity > 0 order by m.created_at, m.id limit 1;
        if not found then
            perform private.block('lines', 'nothing of that is waiting to leave');
        end if;
        select coalesce(sum(m.quantity), 0) into v_have from public.stock_movement m
         where m.place = 'sold_awaiting_dispatch' and m.sale_id = v_key and to_jsonb(m) ->> v_col = v_text;
        v_qty := private.num(v_line, 'quantity', v_have, true);
        if v_qty > v_have then
            perform private.block('lines', format('only %s %s are waiting', private.txt(v_have), v_move.unit));
        end if;
        select * into v_sale from public.document where id = v_key and status = 'active';
        if not found or v_sale.doc_date > (ctx ->> 'date')::date then
            perform private.block('date', 'is before the sale it carries');
        end if;
        n := n + 1;
        perform private.movement(ctx, n, 'dispatch', 'sold_awaiting_dispatch', -v_qty, v_move.unit,
            private.owner_of(v_move.owner, v_move.owner_party_id),
            jsonb_strip_nulls(jsonb_build_object('sale_id', v_key, 'quality_id', v_move.quality_id,
                'grade', v_move.grade)) || jsonb_build_object(v_col, v_text));
        v_lines := v_lines || jsonb_build_object('item', v_line ->> 'item', 'sale_id', v_key,
            'sale_no', v_sale.doc_no, 'party_id', v_sale.party_id, 'quantity', private.txt(v_qty),
            'unit', v_move.unit);
        if not ('sale:' || v_key) = any (v_uses) then
            v_uses := v_uses || ('sale:' || v_key);
        end if;
    end loop;
    if n = 0 then
        perform private.block('lines', 'add what goes on the vehicle');
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'vehicle_no', btrim(d ->> 'vehicle_no'),
        'lines', v_lines) || (select jsonb_object_agg(k, coalesce(d ->> k, '')) from unnest(array['driver_name',
            'driver_phone', 'driver_cnic', 'transporter', 'bilty_no', 'packages', 'loaded_by', 'checked_by',
            'notes']) k),
        null, v_uses, array['gp:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_gate_left(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_pass public.document;
begin
    select * into v_pass from public.document
     where id = nullif(d ->> 'gatepass_id', '')::uuid and doc_type = 'dispatch_gatepass' and status = 'active';
    if not found then
        perform private.block('gatepass_id', 'choose a gatepass');
    end if;
    if exists (select 1 from public.document where doc_type = 'gate_left' and status = 'active'
                  and data ->> 'gatepass_id' = v_pass.id::text and id <> (ctx ->> 'source_id')::uuid) then
        perform private.block('gatepass_id', 'has already left');
    end if;
    if (ctx ->> 'date')::date < v_pass.doc_date then
        perform private.block('date', 'is before the gatepass');
    end if;
    if btrim(coalesce(d ->> 'left_time', '')) = '' then
        perform private.block('left_time', 'required');
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'gatepass_id', v_pass.id,
        'left_time', btrim(d ->> 'left_time')), null, array['gp:' || v_pass.id], '{}');
end $$;

-- BR-75: only the Owner takes back a Left Gate tick
create function private.guard_gate_left() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    if private.current_app_role() is distinct from 'owner' then
        raise exception 'only the Owner cancels Left Gate' using errcode = '42501';
    end if;
    return new;
end $$;
create trigger document_gate_left_guard before update on public.document
    for each row when (old.doc_type = 'gate_left' and old.status = 'active' and new.status = 'cancelled')
    execute function private.guard_gate_left();

create function private.doc_sales_return(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on      date := (ctx ->> 'date')::date;
    v_reason  text := coalesce(nullif(d ->> 'return_reason', ''), 'Other');
    v_sale    public.document;
    v_sale_id uuid;
    v_line    jsonb;
    v_lines   jsonb := '[]';
    v_item    text;
    v_kind    text;
    v_key     text;
    v_col     text;
    v_sold    jsonb;
    v_keep    numeric;
    v_qty     numeric;
    v_most    numeric;
    v_grade   text;
    v_total   numeric := 0;
    v_seen    text[] := '{}';
    v_bill    uuid;
    v_against numeric := 0;
    v_settle  text := coalesce(nullif(d ->> 'settle', ''), 'advance');
    v_refund  numeric := 0;
    v_account uuid;
    v_charges jsonb := '{}';
    v_order   uuid[] := '{}';
    v_emp     record;
    v_share   numeric;
    n         integer := 0;
    w         integer := 0;
begin
    if v_reason not in ('Weaving fault', 'Print fault', 'Short length', 'Wrong item', 'Other') then
        perform private.block('return_reason', 'choose a reason');
    end if;
    if jsonb_array_length(coalesce(d -> 'lines', '[]')) = 0 then
        perform private.block('lines', 'add what came back');
    end if;
    v_sale_id := split_part(d -> 'lines' -> 0 ->> 'item', '|', 1)::uuid;
    select * into v_sale from public.document
     where id = v_sale_id and status = 'active' and doc_type in ('sales_invoice', 'other_sale');
    if not found then
        perform private.block('lines', 'choose an invoice item');
    end if;
    if v_on < v_sale.doc_date then
        perform private.block('date', 'is before the invoice');
    end if;
    v_keep := case when (v_sale.data ->> 'subtotal')::numeric = 0 then 1 else
        ((v_sale.data ->> 'subtotal')::numeric - coalesce((v_sale.data ->> 'discount')::numeric, 0))
        / (v_sale.data ->> 'subtotal')::numeric end * (1 + coalesce((v_sale.data ->> 'tax_pct')::numeric, 0) / 100);

    for v_line in select value from jsonb_array_elements(d -> 'lines') loop
        if split_part(v_line ->> 'item', '|', 1)::uuid <> v_sale_id then
            perform private.block('lines', 'one return is for one invoice');
        end if;
        v_kind := split_part(v_line ->> 'item', '|', 2);
        v_key := split_part(v_line ->> 'item', '|', 3);
        v_item := v_kind || '|' || v_key;
        select x.value into v_sold from jsonb_array_elements(v_sale.data -> 'lines') x
         where x.value ->> 'item' = v_item;
        if v_sold is null or v_item = any (v_seen) then
            perform private.block('lines', 'choose each invoice item once');
        end if;
        if v_kind = 'waste' then
            perform private.block('lines', 'waste is not returned; adjust the stock instead');
        end if;
        v_seen := v_seen || v_item;
        v_col := case v_kind when 'grey' then 'than_id' when 'printed' then 'printed_lot_id'
            when 'packed' then 'packed_lot_id' when 'fent' then 'fent_lot_id' else 'lot_id' end;
        v_most := (v_sold ->> 'quantity')::numeric
            - coalesce((select sum(m.quantity) from public.stock_movement m
                         where m.place = 'sold_awaiting_dispatch' and m.sale_id = v_sale_id
                           and to_jsonb(m) ->> v_col = v_key), 0)
            - coalesce((select sum((l.value ->> 'quantity')::numeric) from public.document r,
                               jsonb_array_elements(r.data -> 'lines') l
                         where r.doc_type = 'sales_return' and r.status = 'active'
                           and r.id <> (ctx ->> 'source_id')::uuid and l.value ->> 'sale_id' = v_sale_id::text
                           and l.value ->> 'sold_item' = v_item), 0);
        v_qty := private.num(v_line, 'quantity', v_most, true);
        if v_qty > v_most then
            perform private.block('lines', format('only %s %s of %s can return', private.txt(v_most),
                                                  v_sold ->> 'unit', v_sold ->> 'item_no'));
        end if;
        v_grade := btrim(coalesce(v_line ->> 'return_grade', ''));
        if v_grade = '' then
            select coalesce(m.grade, '') into v_grade from public.stock_movement m
             where m.source_id = v_sale_id and m.grade is not null and to_jsonb(m) ->> v_col = v_key limit 1;
            v_grade := coalesce(v_grade, '');
        end if;
        n := n + 1;
        perform private.movement(ctx, n, 'return',
            case v_kind when 'grey' then 'grey_cloth' when 'fent' then 'fents' when 'tana' then 'tana_store'
                        when 'bana' then 'bana_store' else v_kind end,
            v_qty, v_sold ->> 'unit', private.owner_of('own', null),
            jsonb_build_object(v_col, v_key) || jsonb_strip_nulls(jsonb_build_object(
                'quality_id', v_sold ->> 'quality_id', 'grade', nullif(v_grade, ''))));
        v_total := v_total + round(v_qty * (v_sold ->> 'rate')::numeric * v_keep, 6);
        v_lines := v_lines || jsonb_build_object('item', v_line ->> 'item', 'sale_id', v_sale_id,
            'sold_item', v_item, 'item_no', v_sold ->> 'item_no', 'quality_id', v_sold ->> 'quality_id',
            'quantity', private.txt(v_qty), 'unit', v_sold ->> 'unit', 'return_grade', v_grade,
            'amount', private.txt(round(v_qty * (v_sold ->> 'rate')::numeric * v_keep, 6)));
        if v_kind = 'grey' and v_reason = 'Weaving fault'
           and private.setting('return_charged_to_weaver') = 'true' then
            select v_qty / (t.data ->> 'meters')::numeric into v_share from private.than_docs t
             where t.id = v_key::uuid;
            for v_emp in select employee_id, sum(amount) as earned from public.worker_line
                          where source_id = v_key::uuid and kind in ('earned', 'adjustment')
                          group by employee_id order by employee_id::text collate "C"
            loop
                if not v_charges ? v_emp.employee_id::text then
                    v_order := v_order || v_emp.employee_id;
                end if;
                v_charges := v_charges || jsonb_build_object(v_emp.employee_id::text,
                    coalesce((v_charges ->> v_emp.employee_id::text)::numeric, 0)
                    + round(v_emp.earned * v_share, 6));
            end loop;
        end if;
    end loop;

    select b.id into v_bill from public.bill b where b.source_id = v_sale_id
       and not exists (select 1 from public.bill_void v where v.bill_id = b.id);
    if v_bill is not null then
        v_against := least(v_total, greatest(private.bill_balance(v_bill), 0));
    end if;
    if v_settle not in ('advance', 'refund') then
        perform private.block('settle', 'choose advance or refund');
    end if;
    if v_settle = 'refund' then
        v_refund := v_total - v_against;
    end if;
    if v_refund > 0 then
        select id into v_account from public.account where id = (d ->> 'account_id')::uuid and active;
        if v_account is null then
            perform private.block('account_id', 'choose an active account');
        end if;
    end if;
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'sales_return',
        'party_id', v_sale.party_id, 'debit', 0, 'credit', v_total));
    if v_against > 0 then
        perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'sales_return',
            'bill_id', v_bill, 'amount', v_against));
    end if;
    if v_refund > 0 then
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'payment', 'account_id', v_account,
            'money_in', 0, 'money_out', v_refund, 'party_id', v_sale.party_id));
        perform private.post_ledger(ctx, 2, jsonb_build_object('source_type', 'payment',
            'party_id', v_sale.party_id, 'debit', v_refund, 'credit', 0));
    end if;
    for v_emp in select x as employee_id from unnest(v_order) x loop
        continue when (v_charges ->> v_emp.employee_id::text)::numeric <= 0;
        w := w + 1;
        perform private.post_worker(ctx, w, jsonb_build_object('source_type', 'sales_return',
            'employee_id', v_emp.employee_id, 'kind', 'adjustment', 'entry_date', v_on,
            'amount', -(v_charges ->> v_emp.employee_id::text)::numeric));
    end loop;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'party_id', v_sale.party_id,
        'invoice_id', v_sale_id, 'invoice_no', v_sale.doc_no, 'return_reason', v_reason, 'lines', v_lines,
        'total', private.txt(v_total), 'settle', v_settle, 'account_id', v_account,
        'refund', private.txt(v_refund), 'notes', coalesce(d ->> 'notes', '')),
        v_sale.party_id, array['sale:' || v_sale_id], '{}');
end $$;

create or replace function private.doc_job_work_delivery(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order    public.document;
    v_party    public.party;
    v_quality  public.quality;
    v_rate     numeric;
    v_basis    text;
    v_line     jsonb;
    v_than     public.document;
    v_meters   numeric;
    v_total    numeric := 0;
    v_lines    jsonb := '[]';
    v_uses     text[];
    v_seen     uuid[] := '{}';
    v_picks    numeric;
    v_amount   numeric;
    v_days     numeric;
    v_due      date;
    n          integer := 0;
    v_waits    boolean := nullif(d ->> 'gatepass_no', '') is null;
    v_extra    numeric := private.num(d, 'processing_charges', 0, false);
begin
    select * into v_order from public.document
     where id = (d ->> 'order_id')::uuid and doc_type = 'job_order' and status = 'active';
    if not found then
        perform private.block('order_id', 'not found');
    end if;
    if coalesce((v_order.data ->> 'closed')::boolean, false) then
        perform private.block('order_id', 'is closed');
    end if;
    v_party := private.need_party(v_order.party_id::text, array['Job Work Client']);
    v_quality := private.need_quality(v_order.data ->> 'quality_id');
    v_rate := coalesce(nullif(v_order.data ->> 'rate', '')::numeric, 0);
    if v_rate <= 0 then
        perform private.block('order_id', 'has no conversion rate');
    end if;
    v_basis := coalesce(nullif(v_order.data ->> 'rate_basis', ''), 'pick_' || private.setting('pick_rate_unit'));
    v_uses := array['order:' || v_order.id::text];
    for v_line in select * from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        select * into v_than from public.document
         where id = (v_line ->> 'than_id')::uuid and doc_type = 'doffing' and status = 'active';
        if not found then
            perform private.block('lines', 'than not found');
        end if;
        if v_than.id = any (v_seen) then
            perform private.block('lines', 'the same than twice');
        end if;
        v_seen := v_seen || v_than.id;
        if v_than.data ->> 'owner' <> 'client' or (v_than.data ->> 'owner_party_id')::uuid <> v_party.id then
            perform private.block('lines', v_than.doc_no || ' is not this client''s cloth');
        end if;
        if (v_than.data ->> 'quality_id')::uuid <> v_quality.id then
            perform private.block('lines', v_than.doc_no || ' is a different quality from the order');
        end if;
        select coalesce(sum(quantity), 0) into v_meters from public.stock_movement
         where place = 'grey_cloth' and than_id = v_than.id and owner = 'client';
        if v_meters <= 0 then
            perform private.block('lines', v_than.doc_no || ' has no cloth in stock');
        end if;
        n := n + 1;
        v_total := v_total + v_meters;
        v_lines := v_lines || jsonb_build_object('than_id', v_than.id, 'meters', private.txt(v_meters));
        v_uses := v_uses || ('than:' || v_than.id::text);
        perform private.movement(ctx, n, 'delivery', 'grey_cloth', -v_meters, 'm',
                                 private.owner_of('client', v_party.id),
                                 jsonb_build_object('than_id', v_than.id, 'quality_id', v_quality.id,
                                                    'grade', v_than.data ->> 'grade'));
        if v_waits then
            n := n + 1;
            perform private.movement(ctx, n, 'delivery', 'sold_awaiting_dispatch', v_meters, 'm',
                private.owner_of('client', v_party.id), jsonb_build_object('sale_id', ctx ->> 'source_id',
                    'than_id', v_than.id, 'quality_id', v_quality.id, 'grade', v_than.data ->> 'grade'));
        end if;
    end loop;
    if n = 0 then
        perform private.block('lines', 'add at least one than');
    end if;
    if v_basis <> 'meter' then  -- PD-70: per meter is meters x rate
        v_picks := v_total * case v_basis when 'pick_yard' then 1.0936 else 1 end * v_quality.ppi;
    end if;
    v_amount := round(coalesce(v_picks, v_total) * v_rate, 6) + v_extra;
    v_days := private.num(d, 'credit_days', v_party.credit_days, false);
    v_due := (ctx ->> 'date')::date + v_days::integer;
    perform private.post_bill(ctx, 1, jsonb_build_object('source_type', 'job_work_delivery', 'direction', 'receivable',
        'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_amount));
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'conversion_bill', 'party_id', v_party.id,
        'debit', v_amount, 'credit', 0));
    if v_waits and not private.feature_on('dispatch_gatepass') then
        perform private.block('gatepass_no', 'the Dispatch Gatepass is switched off');
    end if;
    if not v_waits then
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'outward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'job_work_delivery', 'items', 'Grey cloth',
        'quantity', v_total, 'unit', 'm', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'returnable', false));
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'order_id', v_order.id, 'party_id', v_party.id,
            'quality_id', v_quality.id, 'lines', v_lines, 'meters', private.txt(v_total),
            'ppi', private.txt(v_quality.ppi), 'picks', private.txt(v_picks), 'rate', private.txt(v_rate),
            'rate_basis', v_basis,
            'amount', private.txt(v_amount), 'credit_days', v_days::integer, 'due_date', v_due,
            'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'notes', coalesce(d ->> 'notes', ''),
            'processing_charges', case when v_extra <> 0 then private.txt(v_extra) end,
            'gatepass_no', nullif(d ->> 'gatepass_no', '')),
        v_party.id, v_uses, array['sale:' || (ctx ->> 'source_id')]);
end $$;

create or replace function private.approval_kind(p_type text, d jsonb, p_party uuid) returns text
language sql stable set search_path = '' as $$
    select case
        when p_type = 'advance' then private.large_advance((d ->> 'amount')::numeric)
        when p_type = 'pay_worker' then private.large_advance((d ->> 'new_advance')::numeric)
        when p_type = 'process_receipt' then private.over_receipt((d ->> 'received_total')::numeric,
                                                                  (d ->> 'still_before')::numeric)
        when p_type in ('sales_invoice', 'other_sale') then private.request_if('credit_override',
            coalesce((select over_limit_action = 'block' from public.party where id = p_party), false)
            and private.credit_problem(p_party, (d ->> 'total')::numeric,
                    coalesce((d ->> 'received_now')::numeric, 0), (d ->> 'date')::date) is not null)
    end
$$;

revoke all on function private.sale_stock(text, text), private.sale_item(text, text),
    private.credit_problem(uuid, numeric, numeric, date), private.doc_sale(jsonb, jsonb, text),
    private.doc_dispatch_gatepass(jsonb, jsonb), private.doc_gate_left(jsonb, jsonb), private.guard_gate_left(),
    private.doc_sales_return(jsonb, jsonb) from public, anon, authenticated;

-- INV-R12: every meter or piece sold is still waiting or on exactly one gatepass (reconciliation.sold_dispatch)
create function private.check_sold_dispatch() returns jsonb
language sql stable set search_path = '' as $$
    with s as (
        select m.sale_id, sum(m.quantity) as waiting,
               sum(m.quantity) filter (where m.source_type <> 'dispatch') as sold
          from public.stock_movement m where m.place = 'sold_awaiting_dispatch' group by m.sale_id
    ), g as (
        select (l.value ->> 'sale_id')::uuid as sale_id, sum((l.value ->> 'quantity')::numeric) as carried
          from public.document d, jsonb_array_elements(d.data -> 'lines') l
         where d.doc_type = 'dispatch_gatepass' and d.status = 'active' group by 1
    ), bad as (
        select s.sale_id, d.doc_no, coalesce(s.sold, 0) - coalesce(g.carried, 0) - s.waiting as gap, s.waiting
          from s left join g on g.sale_id = s.sale_id join public.document d on d.id = s.sale_id
    )
    select coalesce(jsonb_agg(private.finding('INV-R12', doc_no || ': sold and dispatched do not agree',
               private.records('document', sale_id::text, doc_no), private.txt(gap), gap)), '[]')
      from bad where gap <> 0 or waiting < 0
$$;
revoke all on function private.check_sold_dispatch() from public, anon, authenticated;

insert into private.integrity_check (position, key, title, fields, fn)
select 19, 'sold_dispatch', 'Sold against dispatched', fields, 'check_sold_dispatch'
  from private.integrity_check where key = 'stock_never_negative';

do $do$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'sales_invoice' then 'sales.invoice'
        when 'other_sale' then 'sales.other_sales'
        when 'dispatch_gatepass' then 'sales.dispatch_gatepass'
        when 'gate_left' then 'sales.dispatch_gatepass'
        when 'sales_return' then 'sales.return'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'sales_invoice' then return private.doc_sale(ctx, d, 'sales_invoice');
        when 'other_sale' then return private.doc_sale(ctx, d, 'other_sale');
        when 'dispatch_gatepass' then return private.doc_dispatch_gatepass(ctx, d);
        when 'gate_left' then return private.doc_gate_left(ctx, d);
        when 'sales_return' then return private.doc_sales_return(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$),
        ('private.doc_feature(text)', $a$case p_type$a$,
         $b$case p_type
        when 'dispatch_gatepass' then 'dispatch_gatepass'
        when 'gate_left' then 'dispatch_gatepass'$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
    v_src := pg_get_functiondef('private.check_stock_sources()'::regprocedure);
    v_src := regexp_replace(v_src, $r$('INV-R1',\s*array\[[^]]*\],\s*array\[)$r$, $t$\1'sale', 'return', $t$, 'g');
    v_src := regexp_replace(v_src, $r$('INV-R5',\s*array\[[^]]*\],\s*array\[)$r$,
                            $t$\1'sale', 'return', 'delivery', 'dispatch', $t$, 'g');
    execute regexp_replace(v_src, $r$('INV-R6',\s*array\[[^]]*\],\s*array\[)$r$, $t$\1'sale', $t$, 'g');
end $do$;
