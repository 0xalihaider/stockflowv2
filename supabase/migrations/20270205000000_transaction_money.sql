-- PD-91 (owner, 29 December 2026): Manager and Accountant see the amounts and rates of the entries they make and
-- check. The shipped cost default no longer hides these keys from those roles. Cost, profit, stock value and pay
-- figures, saved rules and Viewer are unchanged. Twin of fields.TRANSACTION_MONEY.
create function private.transaction_key(p_key text) returns boolean
language sql immutable set search_path = '' as $$
    select p_key = any (array[
        'bora_entry.rate_per_10', 'bora_entry.rate_per_bag', 'bora_entry.rate_per_lb',
        'bora_entry.amount', 'bora_entry.bill_total', 'bora_entry.paid_now',
        'bora_entry.claim_amount', 'yarn_return.rate_per_lb', 'yarn_return.amount',
        'direct_beam.rate', 'direct_beam.amount', 'sizing_input.rate',
        'sizing_input.expected_bill', 'sizing_output.claim_amount', 'sizing_output.claim_expected',
        'sizing_output.bill', 'sizing_output.expected_bill', 'process_issue.rate',
        'process_issue.expected_low', 'process_issue.expected_bill', 'process_receipt.claim_amount',
        'process_receipt.bill', 'process_receipt.expected_bill', 'process_receipt.charge',
        'job_order.rate', 'job_work_delivery.rate', 'job_work_delivery.amount',
        'sales_invoice.rate', 'sales_invoice.amount', 'sales_invoice.received_now',
        'other_sale.rate', 'other_sale.amount', 'other_sale.received_now',
        'sales_return.amount', 'debit_note.amount', 'waste_disposal.rate',
        'waste_sale.rate', 'waste_sale.amount', 'waste_sale.received_now',
        'expense.amount'])
$$;
revoke all on function private.transaction_key(text) from public, anon, authenticated;

create or replace function private.field_state(p_key text, out level text, out ruled boolean)
language plpgsql stable security definer set search_path = '' as $$
declare
    v_uid      uuid := (select auth.uid());
    v_role     text := private.current_app_role();
    v_money    boolean := private.money_visible_role(private.current_app_role());
    v_costs    text[] := private.cost_keys();
    v_see      boolean := private.has_flag('view_costs_profit');
    v_def      public.field_def;
    v_src      public.field_def;
    v_level    text;
    v_seen     text[] := array[p_key];
    v_todo     text[];
    v_next     text;
    v_revealed boolean := false;
begin
    select f.level into level from public.field_rule f
     where f.field_key = p_key and f.level is not null and (f.user_id = v_uid or f.role = v_role)
       and not (v_money and f.level = 'hidden' and private.money_key(f.field_key))
     order by f.user_id nulls last limit 1;
    ruled := level is not null;
    if ruled then
        return;
    end if;
    select * into v_def from public.field_def d where d.key = p_key;
    if v_def.key is not null and not v_def.system then
        v_todo := array(select d.key from public.field_def d where p_key = any (d.reveals));
        while cardinality(v_todo) > 0 loop
            v_next := v_todo[1];
            v_todo := v_todo[2:];
            continue when v_next = any (v_seen);
            v_seen := v_seen || v_next;
            v_level := null;
            select f.level into v_level from public.field_rule f
             where f.field_key = v_next and f.level is not null and (f.user_id = v_uid or f.role = v_role)
               and not (v_money and f.level = 'hidden' and private.money_key(f.field_key))
             order by f.user_id nulls last limit 1;
            if v_level = 'hidden' then
                level := 'hidden';
                ruled := true;
                return;
            end if;
            continue when v_level is not null;
            select * into v_src from public.field_def d where d.key = v_next;
            if not v_src.system and (case when v_src.flag is not null then not private.has_flag(v_src.flag)
                    else split_part(v_next, '.', 2) = any (v_costs) and not v_see
                    and not (v_money and private.transaction_key(v_next)) end) then
                v_revealed := true;
            end if;
            v_todo := v_todo || array(select d.key from public.field_def d where v_next = any (d.reveals));
        end loop;
    end if;
    level := case
        when v_revealed then 'hidden'
        when v_def.key is null or v_def.system then 'editable'
        when v_def.flag is not null then case when private.has_flag(v_def.flag) then 'editable' else 'hidden' end
        when split_part(p_key, '.', 2) = any (v_costs) and not v_see
             and not (v_money and private.transaction_key(p_key)) then 'hidden'
        else 'editable' end;
end $$;
