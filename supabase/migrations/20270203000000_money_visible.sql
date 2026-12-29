-- Temporary policy (owner, 29 December 2026; PD-91): no Field Visibility rule hides money from Manager or
-- Accountant. A hidden amount kept bill, ledger and cash lines off their PCs, so balances, credit checks and bill
-- allocation used partial data. Stored rules and records are not changed; they are ignored for these two roles.
-- To end the policy, a later migration makes private.money_visible_role return false.
-- App twin: domain/fields.py MONEY_VISIBLE_ROLES and MONEY_NAMES (a test keeps the names identical).
create function private.money_visible_role(p_role text) returns boolean
language sql immutable set search_path = '' as $$ select coalesce(p_role in ('manager', 'accountant'), false) $$;

create function private.money_key(p_key text) returns boolean
language sql immutable set search_path = '' as $$
    select split_part(p_key, '.', 2) = any (array[
        'advance', 'advance_deduction', 'advance_outstanding', 'advance_recovered', 'advances_out', 'amount',
        'balance', 'balance_after', 'balance_before', 'bank_balance', 'beam_cost', 'bill', 'bill_total', 'bonus',
        'bounce_charge', 'carry', 'cash_in_hand', 'charge', 'claim_amount', 'claim_expected', 'cloth_cost',
        'contract_rate', 'conversion_rate', 'cost', 'cost_of_goods', 'cost_per_lb', 'cost_per_m', 'cost_per_meter',
        'cost_per_unit', 'cost_sent', 'credit', 'credit_days', 'credit_limit', 'current_balance', 'debit',
        'default_rate', 'discount', 'due_date', 'due_this_week', 'earned', 'earned_salary', 'earnings',
        'expected_bill', 'expected_low', 'expenses_month', 'freight', 'gross', 'gross_profit', 'instalment',
        'issue_cost_per_meter', 'issue_cost_per_unit', 'latest_cost', 'limit_used', 'material_cost',
        'material_cost_per_piece', 'money_in', 'money_out', 'monthly_salary', 'net', 'net_payable', 'new_advance',
        'opening_balance', 'ot_amount', 'other_charges', 'other_deduction', 'outstanding', 'over_limit',
        'over_limit_action', 'overdue_block_days', 'overdue_buyers', 'owed_workers', 'paid', 'paid_now',
        'pay_history', 'pay_now', 'per_meter', 'processing_charges', 'rate', 'rate_conversion_pick', 'rate_grey_m',
        'rate_override', 'rate_packed', 'rate_packed_m', 'rate_packing_pc', 'rate_per_10', 'rate_per_bag',
        'rate_per_lb', 'rate_printed', 'rate_printed_m', 'rate_printing_m', 'received', 'received_now', 'recovered',
        'refund', 'sale_rate', 'sale_rate_pct', 'sales_month', 'share', 'shares', 'standard_rate', 'subtotal',
        'tax', 'they_owe', 'total', 'total_earnings', 'total_gross', 'total_net', 'total_pay_now', 'unpaid',
        'value', 'we_owe', 'write_off', 'written_off_amount'
    ]) and p_key not in ('waste_stock.balance', 'yarn_stock.balance', 'yarn_stock.received')
$$;
revoke all on function private.money_visible_role(text), private.money_key(text) from public, anon, authenticated;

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
                    else split_part(v_next, '.', 2) = any (v_costs) and not v_see end) then
                v_revealed := true;
            end if;
            v_todo := v_todo || array(select d.key from public.field_def d where v_next = any (d.reveals));
        end loop;
    end if;
    level := case
        when v_revealed then 'hidden'
        when v_def.key is null or v_def.system then 'editable'
        when v_def.flag is not null then case when private.has_flag(v_def.flag) then 'editable' else 'hidden' end
        when split_part(p_key, '.', 2) = any (v_costs) and not v_see then 'hidden'
        else 'editable' end;
end $$;
