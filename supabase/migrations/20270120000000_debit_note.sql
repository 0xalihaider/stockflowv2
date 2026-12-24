-- P6R-10 (PRD v3 Part 6 §2.1, Part 10 §6.1, §6.5; FIN-19, FIN-04, FIN-18, PD-76): the debit note.
alter table public.ledger_line
    drop constraint ledger_line_source_type_check,
    add constraint ledger_line_source_type_check check (source_type in ('bora', 'sizing_bill', 'purchase_bill',
        'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return',
        'cheque_bounce', 'manual', 'opening', 'debit_note'));
alter table public.bill_allocation
    drop constraint bill_allocation_source_type_check,
    add constraint bill_allocation_source_type_check check (source_type in ('payment', 'receipt', 'sales_return',
        'advance', 'debit_note'));

create or replace function private.doc_menu(p_type text) returns text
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
        when 'waste_sale' then 'inventory.waste'
        when 'stock_adjustment' then 'inventory.stock_adjustment'
        when 'job_work_delivery' then 'sales.job_work_delivery'
        when 'debit_note' then 'operations.bora_entry'
    end
$$;

-- FIN-07, PD-76: an unused payment or debit note goes to the next bill; p_keep stays open for a claim
drop function private.apply_advances(jsonb, uuid, uuid);
create function private.apply_advances(ctx jsonb, p_party uuid, p_bill uuid, p_keep numeric default 0)
returns integer
language plpgsql security definer set search_path = '' as $$
declare
    v_pay  record;
    v_take numeric;
    n      integer := 0;
begin
    for v_pay in select id, doc_no, (data ->> 'amount')::numeric as amount from public.document
                 where doc_type in ('payment', 'debit_note') and status = 'active' and party_id = p_party
                 order by doc_date, doc_no collate "C", id
    loop
        v_take := least(v_pay.amount - coalesce((select sum(amount) from public.bill_allocation
                                                 where source_id = v_pay.id), 0), private.bill_balance(p_bill) - p_keep);
        if v_take > 0 then
            n := n + 1;
            perform private.post_allocation(ctx, n, jsonb_build_object('source_type', 'advance', 'bill_id', p_bill,
                'amount', v_take, 'source_id', v_pay.id, 'source_no', v_pay.doc_no));
        end if;
    end loop;
    return n;
end $$;
revoke all on function private.apply_advances(jsonb, uuid, uuid, numeric) from public, anon, authenticated;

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
    v_claimed boolean := coalesce((d ->> 'claim_supplier')::boolean, false);
    v_claim  numeric := 0;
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
        if v_lbs < v_bill_lbs then
            v_claim := v_claim + round((v_bill_lbs - v_lbs) * v_rate / 10, 6);
        end if;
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
    if v_claimed and v_claim = 0 then
        perform private.block('claim_supplier', 'there is no short weight of our own yarn to claim');
    elsif not v_claimed then
        v_claim := 0;
    end if;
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
            perform private.apply_advances(ctx, v_party.id, v_bill_id, v_claim);
        end if;
    end if;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'inward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'bora_entry', 'items', array_to_string(v_items, '; '),
        'quantity', v_total, 'unit', 'lbs', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'returnable', false));

    select array_agg('lot:' || (value ->> 'id')) into v_uses from jsonb_array_elements(v_lines);
    return private.result(d || jsonb_build_object('owner', v_owner, 'owner_party_id', v_who -> 'owner_party_id',
            'lines', v_lines, 'credit_days', v_days::integer, 'due_date', v_due, 'bill_total', private.txt(v_bill),
            'claim_supplier', v_claimed, 'claim_amount', private.txt(v_claim),
            'total_lbs', private.txt(v_total), 'short_excess_lbs', private.txt(v_short),
            'total_bags', private.txt(v_total_bags), 'paid_now', private.txt(v_paid)),
        v_party.id, array['order:' || (d ->> 'order_id')], v_uses);
end $$;

-- A claim against a supplier or processor (FIN-19). Only sf_save_document makes one, for the entry that found the
-- fault: it is not in apply_document, so a client cannot send one. What the bill cannot take stays an advance (PD-76).
create function private.doc_debit_note(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party  uuid := (d ->> 'party_id')::uuid;
    v_amount numeric := private.num(d, 'amount', null, true);
    v_take   numeric;
begin
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'debit_note', 'party_id', v_party,
        'debit', v_amount, 'credit', 0));
    v_take := least(v_amount, private.bill_balance((d ->> 'bill_id')::uuid));
    if v_take > 0 then
        perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'debit_note',
            'bill_id', d ->> 'bill_id', 'amount', v_take));
    end if;
    return private.result(d || jsonb_build_object('date', ctx ->> 'date', 'amount', private.txt(v_amount)),
        v_party, '{}', '{}');
end $$;
revoke all on function private.doc_debit_note(jsonb, jsonb) from public, anon, authenticated;

create or replace function public.sf_save_document(payload jsonb) returns jsonb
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
    v_take    numeric;
    v_pay_id  uuid;
    v_result  jsonb;
    v_claimed jsonb;
    v_note    jsonb;
    v_note_id uuid;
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
            select b.id into v_bill from public.bill b where b.source_id = v_id
               and not exists (select 1 from public.bill_void x where x.bill_id = b.id);
            -- first: the claim comes off its own bill (FIN-19, PD-76)
            if coalesce((v_built -> 'data' ->> 'claim_amount')::numeric, 0) > 0 then
                v_note_id := (v_built -> 'data' ->> 'debit_note_id')::uuid;
                v_child_ctx := v_ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 2),
                    'source_id', v_note_id, 'source_no', v_built -> 'data' ->> 'debit_note_no');
                v_note := private.doc_debit_note(v_child_ctx, jsonb_build_object('party_id', v_built ->> 'party_id',
                    'amount', v_built -> 'data' ->> 'claim_amount', 'bill_id', v_bill,
                    'notes', 'Claim with ' || (v_ctx ->> 'source_no')));
                perform private.store_document(v_note_id, 'debit_note', v_child_ctx, v_note, v_version,
                                               coalesce(v_old.created_by, v_uid), v_id);
            end if;
            if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then  -- FIN-11
                v_pay_id := (v_built -> 'data' ->> 'payment_id')::uuid;
                v_take := least((v_built -> 'data' ->> 'paid_now')::numeric, private.bill_balance(v_bill));
                v_child_ctx := v_ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 1),
                    'source_id', v_pay_id, 'source_no', v_built -> 'data' ->> 'payment_no');
                v_pay := private.doc_payment(v_child_ctx, jsonb_build_object('date', v_ctx ->> 'date',
                    'party_id', v_built ->> 'party_id', 'amount', v_built -> 'data' ->> 'paid_now',
                    'account_id', v_built -> 'data' ->> 'paid_from',
                    'notes', 'Paid now with ' || (v_ctx ->> 'source_no'),
                    'allocations', case when v_take > 0 then jsonb_build_array(jsonb_build_object('bill_id', v_bill,
                        'amount', private.txt(v_take))) else '[]'::jsonb end));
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

-- PERM-E3: the claim is money
update public.app_setting set value = value || '["claim_amount"]'::jsonb
 where key = 'cost_fields' and not value ? 'claim_amount';
