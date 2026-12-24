-- Phase 8 (PRD v3 Part 10; FIN-03 to FIN-19, FIN-50 to FIN-58, FIN-E2, FIN-E7): Purchase Bill, Receive Payment,
-- cheque status, manual ledger entry, Account Transfer, Daily Cash Closing, Daily Expenses, Lock Month.
-- Keep in step with services/ops/finance.py. Never run yet.

insert into public.field_def (key, required, has_default, flag, system) values
    ('purchase_bill.doc_no', false, false, null, true),
    ('purchase_bill.date', false, false, null, true),
    ('purchase_bill.status', false, false, null, true),
    ('purchase_bill.created_by', false, false, null, true),
    ('purchase_bill.party_id', true, false, null, false),
    ('purchase_bill.for_month', false, false, null, false),
    ('purchase_bill.supplier_invoice_no', false, false, null, false),
    ('purchase_bill.head_id', true, false, null, false),
    ('purchase_bill.description', false, false, null, false),
    ('purchase_bill.amount', true, false, null, false),
    ('purchase_bill.credit_days', true, true, null, false),
    ('purchase_bill.due_date', false, false, null, false),
    ('receipt.doc_no', false, false, null, true),
    ('receipt.date', false, false, null, true),
    ('receipt.status', false, false, null, true),
    ('receipt.created_by', false, false, null, true),
    ('receipt.party_id', true, false, null, false),
    ('receipt.amount', true, false, null, false),
    ('receipt.account_id', true, false, null, false),
    ('receipt.mode', true, true, null, false),
    ('receipt.cheque_no', false, false, null, false),
    ('receipt.cheque_date', false, false, null, false),
    ('receipt.cheque_bank', false, false, null, false),
    ('receipt.reference', false, false, null, false),
    ('receipt.notes', false, false, null, false),
    ('receipt.allocated', false, false, null, false),
    ('receipt.advance', false, false, null, false),
    ('receipt.bill_no', false, false, null, false),
    ('receipt.bill_date', false, false, null, false),
    ('receipt.balance', false, false, null, false),
    ('cheque_status.doc_no', false, false, null, true),
    ('cheque_status.date', false, false, null, true),
    ('cheque_status.status', false, false, null, true),
    ('cheque_status.created_by', false, false, null, true),
    ('cheque_status.cheque_id', true, false, null, false),
    ('cheque_status.status', true, false, null, false),
    ('cheque_status.account_id', false, false, null, false),
    ('cheque_status.bounce_charge', false, false, null, false),
    ('cheque_status.notes', false, false, null, false),
    ('cheque_status.cheque_no', false, false, null, false),
    ('cheque_status.amount', false, false, null, false),
    ('cheque_status.party_id', false, false, null, false),
    ('ledger_entry.doc_no', false, false, null, true),
    ('ledger_entry.date', false, false, null, true),
    ('ledger_entry.status', false, false, null, true),
    ('ledger_entry.created_by', false, false, null, true),
    ('ledger_entry.party_id', true, false, null, false),
    ('ledger_entry.side', true, false, null, false),
    ('ledger_entry.amount', true, false, null, false),
    ('ledger_entry.entry_reason', true, false, null, false),
    ('account_transfer.doc_no', false, false, null, true),
    ('account_transfer.date', false, false, null, true),
    ('account_transfer.status', false, false, null, true),
    ('account_transfer.created_by', false, false, null, true),
    ('account_transfer.account_id', true, false, null, false),
    ('account_transfer.to_account_id', true, false, null, false),
    ('account_transfer.amount', true, false, null, false),
    ('account_transfer.notes', false, false, null, false),
    ('cash_closing.doc_no', false, false, null, true),
    ('cash_closing.date', false, false, null, true),
    ('cash_closing.status', false, false, null, true),
    ('cash_closing.created_by', false, false, null, true),
    ('cash_closing.account_id', true, false, null, false),
    ('cash_closing.counted', true, false, null, false),
    ('cash_closing.notes', false, false, null, false),
    ('cash_closing.expected', false, false, null, false),
    ('cash_closing.difference', false, false, null, false),
    ('expense.doc_no', false, false, null, true),
    ('expense.date', false, false, null, true),
    ('expense.status', false, false, null, true),
    ('expense.created_by', false, false, null, true),
    ('expense.head_id', true, false, null, false),
    ('expense.for_month', false, false, null, false),
    ('expense.description', false, false, null, false),
    ('expense.paid_to', false, false, null, false),
    ('expense.amount', true, false, null, false),
    ('expense.paid_from', false, false, null, false),
    ('expense.party_id', false, false, null, false),
    ('expense.credit_days', true, true, null, false),
    ('expense.due_date', false, false, null, false),
    ('expense.loom_id', false, false, null, false),
    ('month_lock.doc_no', false, false, null, true),
    ('month_lock.date', false, false, null, true),
    ('month_lock.status', false, false, null, true),
    ('month_lock.created_by', false, false, null, true),
    ('month_lock.month', true, false, null, false),
    ('month_lock.locked', false, false, null, false),
    ('month_lock.cost_per_meter', false, false, 'view_costs_profit', false),
    ('month_lock.notes', false, false, null, false),
    ('receivables.bill_no', false, false, null, false),
    ('receivables.party_name', false, false, null, false),
    ('receivables.bill_date', false, false, null, false),
    ('receivables.due_date', false, false, null, false),
    ('receivables.total', false, false, null, false),
    ('receivables.received', false, false, null, false),
    ('receivables.balance', false, false, null, false),
    ('receivables.days_overdue', false, false, null, false),
    ('receivables.status', false, false, null, false),
    ('receivables.credit_limit', false, false, null, false),
    ('receivables.limit_used', false, false, null, false),
    ('party_ledger.date', false, false, null, false),
    ('party_ledger.type', false, false, null, false),
    ('party_ledger.reference', false, false, null, false),
    ('party_ledger.description', false, false, null, false),
    ('party_ledger.debit', false, false, null, false),
    ('party_ledger.credit', false, false, null, false),
    ('party_ledger.balance', false, false, null, false),
    ('party_ledger.dr_cr', false, false, null, false),
    ('cash_book.date', false, false, null, false),
    ('cash_book.source', false, false, null, false),
    ('cash_book.reference', false, false, null, false),
    ('cash_book.party_head', false, false, null, false),
    ('cash_book.money_in', false, false, null, false),
    ('cash_book.money_out', false, false, null, false),
    ('cash_book.balance', false, false, null, false),
    ('cheque_register.cheque_no', false, false, null, false),
    ('cheque_register.direction', false, false, null, false),
    ('cheque_register.party_name', false, false, null, false),
    ('cheque_register.bank', false, false, null, false),
    ('cheque_register.amount', false, false, null, false),
    ('cheque_register.cheque_date', false, false, null, false),
    ('cheque_register.status', false, false, null, false),
    ('cheque_register.status_date', false, false, null, false),
    ('cheque_register.deposited_to', false, false, null, false),
    ('cheque_register.days_left', false, false, null, false),
    ('cost_sheet.line', false, false, null, false),
    ('cost_sheet.amount', false, false, null, false),
    ('cost_sheet.per_meter', false, false, null, false),
    ('cost_sheet.share', false, false, null, false)
on conflict (key) do nothing;

alter function private.setting_ok(text, jsonb) rename to setting_ok_p8;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'large_expense_action' then
        return v in ('"approve"', '"warn"');
    elsif k = 'cost_include_beam_day' then
        return v is not null and jsonb_typeof(v) = 'boolean';
    end if;
    return private.setting_ok_p8(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

insert into public.app_setting (key, value) values
    ('large_expense_action', '"approve"'), ('cost_include_beam_day', 'true')
on conflict (key) do nothing;
update public.app_setting set value = value || '{"cheque_status": "CS-", "ledger_entry": "LE-", "month_lock": "ML-"}'
 where key = 'number_prefixes';

insert into public.role_permission as p (role, sub_menu, can_view, can_add, can_edit, can_cancel)
select r.role, m.sub_menu, true, true, m.full_rights, m.full_rights
  from (values ('owner'), ('accountant')) r(role),
       (values ('finance.payables', true), ('finance.cash_bank_book', true)) m(sub_menu, full_rights)
on conflict (role, sub_menu) do update
    set can_view = true, can_add = true, can_edit = excluded.can_edit, can_cancel = excluded.can_cancel;
insert into public.role_permission as p (role, sub_menu, can_view, can_add, can_edit, can_cancel)
values ('owner', 'finance.cost_sheet', true, true, false, false)
on conflict (role, sub_menu) do update set can_view = true, can_add = true;

-- money received or paid and not yet set against a bill is used on the next one (services/ops/advances.py)
drop function private.apply_advances(jsonb, uuid, uuid, numeric);
create function private.apply_advances(ctx jsonb, p_party uuid, p_bill uuid, p_keep numeric default 0,
                                       p_from integer default 0)
returns integer
language plpgsql security definer set search_path = '' as $$
declare
    v_pay   record;
    v_take  numeric;
    v_types text[];
    n       integer := p_from;
begin
    v_types := case (select direction from public.bill where id = p_bill)
        when 'receivable' then array['receipt'] else array['payment', 'debit_note', 'yarn_return'] end;
    for v_pay in select d.id, d.doc_no, (d.data ->> 'amount')::numeric as amount from public.document d
                  where d.doc_type = any (v_types) and d.status = 'active' and d.party_id = p_party
                    and not exists (select 1 from public.document c where c.doc_type = 'cheque_status'
                                     and c.status = 'active' and c.data ->> 'cheque_id' = d.id::text
                                     and c.data ->> 'status' in ('Bounced', 'Cancelled'))
                  order by d.doc_date, d.doc_no collate "C", d.id
    loop
        v_take := least(v_pay.amount - coalesce((select sum(amount) from public.bill_allocation
                                                 where source_id = v_pay.id), 0), private.bill_balance(p_bill) - p_keep);
        if v_take > 0 then
            n := n + 1;
            perform private.post_allocation(ctx, n, jsonb_build_object('source_type', 'advance', 'bill_id', p_bill,
                'amount', v_take, 'source_id', v_pay.id, 'source_no', v_pay.doc_no));
        end if;
    end loop;
    return n - p_from;
end $$;
revoke all on function private.apply_advances(jsonb, uuid, uuid, numeric, integer) from public, anon, authenticated;

create function private.need_account(p_id text, p_field text) returns public.account
language plpgsql stable set search_path = '' as $$
declare
    v public.account;
begin
    select * into v from public.account where id = nullif(p_id, '')::uuid;
    if not found or not v.active then
        perform private.block(p_field, 'choose an active account');
    end if;
    return v;
end $$;

create function private.need_head(p_id text) returns uuid
language plpgsql stable set search_path = '' as $$
declare
    v uuid;
begin
    select id into v from public.expense_head where id = nullif(p_id, '')::uuid and active;
    if not found then
        perform private.block('head_id', 'choose an expense head');
    end if;
    return v;
end $$;

create function private.month_of(p_value text, p_date date) returns text
language sql immutable set search_path = '' as $$
    select to_char(coalesce((left(nullif(p_value, ''), 7) || '-01')::date, p_date), 'YYYY-MM')
$$;

-- the account's book balance at the end of a day (finance.expected_cash)
create function private.cash_balance(p_account uuid, p_on date) returns numeric
language sql stable set search_path = '' as $$
    select (select opening_balance from public.account where id = p_account)
         + coalesce((select sum(money_in - money_out) from public.cash_line
                      where account_id = p_account and entry_date <= p_on), 0)
$$;

create function private.doc_purchase_bill(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party  public.party := private.need_party(d ->> 'party_id', array['Supplier']);
    v_head   uuid := private.need_head(d ->> 'head_id');
    v_amount numeric := private.num(d, 'amount', null, true);
    v_days   numeric := private.num(d, 'credit_days', coalesce(v_party.credit_days, 0), false);
    v_due    date := (ctx ->> 'date')::date + trunc(v_days)::integer;
    v_bill   uuid;
begin
    v_bill := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'purchase', 'direction', 'payable',
        'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_amount));
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'purchase_bill', 'party_id', v_party.id,
        'debit', 0, 'credit', v_amount));
    perform private.apply_advances(ctx, v_party.id, v_bill);
    return private.result(jsonb_build_object('date', ctx ->> 'date',
            'for_month', private.month_of(d ->> 'for_month', (ctx ->> 'date')::date), 'party_id', v_party.id,
            'supplier_invoice_no', coalesce(d ->> 'supplier_invoice_no', ''), 'head_id', v_head,
            'description', coalesce(d ->> 'description', ''), 'amount', private.txt(v_amount),
            'credit_days', private.txt(v_days), 'due_date', v_due),
        v_party.id, '{}', '{}');
end $$;

create function private.doc_receipt(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party := private.need_party(d ->> 'party_id', null);
    v_amount  numeric := private.num(d, 'amount', null, true);
    v_account public.account := private.need_account(d ->> 'account_id', 'account_id');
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
    v_mode := private.one_of(d, 'mode', array['Cash', 'Bank transfer', 'Cheque', 'Online'],
                             case v_account.type when 'Cash' then 'Cash' else 'Bank transfer' end);
    if v_mode = 'Cheque' then
        if not private.feature_on('cheques') then
            perform private.block('mode', 'Cheques are switched off in Feature Control');
        end if;
        if btrim(coalesce(d ->> 'cheque_no', '')) = '' then
            perform private.block('cheque_no', 'required');
        end if;
    end if;
    if jsonb_typeof(v_given) is distinct from 'array' then
        v_left := v_amount;
        for v_bill in select id from public.bill where direction = 'receivable' and party_id = v_party.id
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
                select 1 from public.bill where id = (v_row ->> 'bill_id')::uuid and direction = 'receivable'
                and party_id = v_party.id)
               or v_value > private.bill_balance((v_row ->> 'bill_id')::uuid) then
                perform private.block('allocations', 'more than the invoice still has to be paid');
            end if;
            v_seen := v_seen || (v_row ->> 'bill_id');
            v_alloc := v_alloc || jsonb_build_object('bill_id', v_row ->> 'bill_id', 'amount', private.txt(v_value));
            v_total := v_total + v_value;
        end loop;
        if v_total > v_amount then
            perform private.block('allocations', 'allocated is more than the amount');
        end if;
    end if;
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'receipt', 'party_id', v_party.id,
        'debit', 0, 'credit', v_amount));
    if v_mode <> 'Cheque' then  -- a cheque goes in when it is Cleared (FIN-10)
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'receipt', 'account_id', v_account.id,
            'money_in', v_amount, 'money_out', 0, 'party_id', v_party.id));
    end if;
    for v_row in select value from jsonb_array_elements(v_alloc) loop
        n := n + 1;
        perform private.post_allocation(ctx, n, v_row || jsonb_build_object('source_type', 'receipt'));
    end loop;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id,
            'amount', private.txt(v_amount), 'account_id', v_account.id, 'mode', v_mode,
            'cheque_no', coalesce(d ->> 'cheque_no', ''),
            'cheque_date', case when v_mode = 'Cheque'
                then coalesce(nullif(d ->> 'cheque_date', ''), ctx ->> 'date') end,
            'cheque_bank', case when v_mode = 'Cheque' then coalesce(d ->> 'cheque_bank', '') else '' end,
            'reference', coalesce(d ->> 'reference', ''), 'notes', coalesce(d ->> 'notes', ''),
            'allocations', v_alloc, 'allocated', private.txt(v_total), 'advance', private.txt(v_amount - v_total)),
        v_party.id, '{}',
        case when v_mode = 'Cheque' then array['cheque:' || (ctx ->> 'source_id')] else '{}'::text[] end);
end $$;

create function private.doc_cheque_status(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_entry    public.document;
    v_last     public.document;
    v_status   text := private.one_of(d, 'status', array['Deposited', 'Cleared', 'Bounced', 'Cancelled']);
    v_now      text;
    v_received boolean;
    v_amount   numeric;
    v_account  text;
    v_charge   numeric := private.num(d, 'bounce_charge', 0, false);
    v_into     uuid;
    v_uses     text[];
    v_alloc    record;
    n          integer := 0;
    k          integer := 1;
begin
    select * into v_entry from public.document where id = (d ->> 'cheque_id')::uuid
       and doc_type in ('payment', 'receipt') and status = 'active' and data ->> 'mode' = 'Cheque';
    if not found then
        perform private.block('cheque_id', 'choose a cheque');
    end if;
    select * into v_last from public.document
     where doc_type = 'cheque_status' and status = 'active' and data ->> 'cheque_id' = v_entry.id::text
       and id <> (ctx ->> 'source_id')::uuid
     order by doc_date desc, created_at desc, doc_no desc limit 1;
    v_now := coalesce(v_last.data ->> 'status', 'Pending');
    if not (v_now = 'Pending' or (v_now = 'Deposited' and v_status in ('Cleared', 'Bounced', 'Cancelled'))
            or (v_now = 'Cleared' and v_status = 'Bounced')) then
        perform private.block('status', 'a ' || v_now || ' cheque cannot become ' || v_status);
    end if;
    if (ctx ->> 'date')::date < coalesce(v_last.doc_date, v_entry.doc_date) then
        perform private.block('date', 'cannot be before the cheque''s last status');
    end if;
    v_received := v_entry.doc_type = 'receipt';
    v_amount := (v_entry.data ->> 'amount')::numeric;
    v_account := v_entry.data ->> 'account_id';
    if v_received and v_status = 'Cleared' then
        v_account := (private.need_account(coalesce(nullif(d ->> 'account_id', ''), v_account), 'account_id')).id::text;
    end if;
    if v_charge > 0 and (v_status <> 'Bounced' or not v_received) then
        perform private.block('bounce_charge', 'is only for a received cheque that bounced');
    end if;
    if v_now = 'Cleared' then
        v_into := (v_last.data ->> 'account_id')::uuid;
    end if;
    if v_status = 'Cleared' then
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'cheque_cleared', 'account_id', v_account,
            'money_in', case when v_received then v_amount else 0 end,
            'money_out', case when v_received then 0 else v_amount end, 'party_id', v_entry.party_id));
    elsif v_status in ('Bounced', 'Cancelled') then
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'cheque_bounce',
            'party_id', v_entry.party_id, 'debit', case when v_received then v_amount else 0 end,
            'credit', case when v_received then 0 else v_amount end));
        if v_into is not null then
            perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'cheque_cleared', 'account_id', v_into,
                'money_in', case when v_received then 0 else v_amount end,
                'money_out', case when v_received then v_amount else 0 end, 'party_id', v_entry.party_id));
        end if;
        for v_alloc in select bill_id, sum(amount) as total from public.bill_allocation
                        where source_id = v_entry.id group by bill_id having sum(amount) <> 0 order by bill_id loop
            n := n + 1;
            perform private.post_allocation(ctx, n, jsonb_build_object('source_type', v_entry.doc_type,
                'bill_id', v_alloc.bill_id, 'amount', -v_alloc.total));
        end loop;
        if v_charge > 0 then
            perform private.post_ledger(ctx, 2, jsonb_build_object('source_type', 'cheque_bounce',
                'party_id', v_entry.party_id, 'debit', v_charge, 'credit', 0));
        end if;
    end if;
    v_uses := array['cheque:' || v_entry.id::text];
    if v_last.id is not null then
        v_uses := v_uses || ('cheque_status:' || v_last.id::text);
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'cheque_id', v_entry.id,
            'cheque_no', v_entry.data ->> 'cheque_no', 'status', v_status, 'account_id', v_account,
            'bounce_charge', private.txt(v_charge), 'amount', private.txt(v_amount), 'party_id', v_entry.party_id,
            'notes', coalesce(d ->> 'notes', '')),
        v_entry.party_id, v_uses, array['cheque_status:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_ledger_entry(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party  public.party := private.need_party(d ->> 'party_id', null);
    v_side   text := private.one_of(d, 'side', array['debit', 'credit']);
    v_amount numeric := private.num(d, 'amount', null, true);
    v_reason text := btrim(coalesce(d ->> 'entry_reason', ''));
begin
    if v_reason = '' then
        perform private.block('entry_reason', 'required');
    end if;
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'manual', 'party_id', v_party.id,
        'debit', case v_side when 'debit' then v_amount else 0 end,
        'credit', case v_side when 'credit' then v_amount else 0 end));
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id, 'side', v_side,
        'amount', private.txt(v_amount), 'entry_reason', v_reason), v_party.id, '{}', '{}');
end $$;

create function private.doc_account_transfer(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_from   public.account := private.need_account(d ->> 'account_id', 'account_id');
    v_to     public.account := private.need_account(d ->> 'to_account_id', 'to_account_id');
    v_amount numeric := private.num(d, 'amount', null, true);
begin
    if v_from.id = v_to.id then
        perform private.block('to_account_id', 'choose a different account');
    end if;
    perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'transfer', 'account_id', v_from.id,
        'money_in', 0, 'money_out', v_amount));
    perform private.post_cash(ctx, 2, jsonb_build_object('source_type', 'transfer', 'account_id', v_to.id,
        'money_in', v_amount, 'money_out', 0));
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'account_id', v_from.id,
        'to_account_id', v_to.id, 'amount', private.txt(v_amount), 'notes', coalesce(d ->> 'notes', '')),
        null, '{}', '{}');
end $$;

create function private.doc_cash_closing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_account  public.account := private.need_account(d ->> 'account_id', 'account_id');
    v_counted  numeric := private.num(d, 'counted', null, false);
    v_expected numeric;
    v_other    text;
begin
    select doc_no into v_other from public.document
     where doc_type = 'cash_closing' and status = 'active' and doc_date = (ctx ->> 'date')::date
       and data ->> 'account_id' = v_account.id::text and id <> (ctx ->> 'source_id')::uuid limit 1;
    if v_other is not null then
        perform private.block('date', 'already closed by ' || v_other);
    end if;
    -- the difference is what this server sees; a PC with unsent cash lines may have shown another
    v_expected := round(private.cash_balance(v_account.id, (ctx ->> 'date')::date), 6);
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'account_id', v_account.id,
        'counted', private.txt(v_counted), 'expected', private.txt(v_expected),
        'difference', private.txt(v_counted - v_expected), 'notes', coalesce(d ->> 'notes', '')),
        null, '{}', '{}');
end $$;

create function private.doc_expense(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_head   uuid := private.need_head(d ->> 'head_id');
    v_amount numeric := private.num(d, 'amount', null, true);
    v_paid   uuid;
    v_party  public.party;
    v_due    date;
    v_loom   uuid := nullif(d ->> 'loom_id', '')::uuid;
    v_bill   uuid;
begin
    if nullif(d ->> 'paid_from', '') is not null then
        v_paid := (private.need_account(d ->> 'paid_from', 'paid_from')).id;
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'expense', 'account_id', v_paid,
            'money_in', 0, 'money_out', v_amount));
    else
        v_party := private.need_party(d ->> 'party_id', null);
        v_due := (ctx ->> 'date')::date
                 + trunc(private.num(d, 'credit_days', coalesce(v_party.credit_days, 0), false))::integer;
        v_bill := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'expense', 'direction', 'payable',
            'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_amount));
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'expense', 'party_id', v_party.id,
            'debit', 0, 'credit', v_amount));
        perform private.apply_advances(ctx, v_party.id, v_bill);
    end if;
    if v_loom is not null then
        perform private.need_loom(v_loom::text);
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date',
            'for_month', private.month_of(d ->> 'for_month', (ctx ->> 'date')::date), 'head_id', v_head,
            'description', coalesce(d ->> 'description', ''), 'paid_to', coalesce(d ->> 'paid_to', ''),
            'amount', private.txt(v_amount), 'paid_from', v_paid, 'party_id', v_party.id, 'due_date', v_due,
            'loom_id', v_loom),
        v_party.id, '{}', '{}');
end $$;

create function private.doc_month_lock(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_month  text := private.month_of(d ->> 'month', (ctx ->> 'date')::date);
    v_first  date;
    v_locked boolean := coalesce((d ->> 'locked')::boolean, false);
    v_cost   numeric;
begin
    if private.current_app_role() <> 'owner' then
        perform private.block('PERM', 'only the Owner locks and unlocks a month');
    end if;
    v_first := (v_month || '-01')::date;
    if v_first >= date_trunc('month', (now() at time zone 'Asia/Karachi'))::date then
        perform private.block('month', 'only a month that has ended can be locked');
    end if;
    if v_locked = coalesce((select locked from public.month_lock where month = v_first), false) then
        perform private.block('month', 'is already ' || case when v_locked then 'locked' else 'open' end);
    end if;
    if v_locked and nullif(d ->> 'cost_per_meter', '') is not null then
        v_cost := private.num(d, 'cost_per_meter', null, false);
    end if;
    insert into public.month_lock (month, locked, locked_by)
    values (v_first, v_locked, (ctx ->> 'user_id')::uuid)
    on conflict (month) do update set locked = excluded.locked, locked_by = excluded.locked_by, locked_at = now();
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'month', v_month, 'locked', v_locked,
        'cost_per_meter', private.txt(v_cost), 'notes', coalesce(d ->> 'notes', '')), null, '{}', '{}');
end $$;

create function private.guard_month_lock() returns trigger
language plpgsql set search_path = '' as $$
begin
    raise exception 'entry: is never cancelled: lock or unlock the month again';
end $$;
create trigger document_month_lock before update on public.document for each row
    when (old.doc_type = 'month_lock' and new.status = 'cancelled') execute function private.guard_month_lock();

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
        when p_type = 'expense' and private.setting('large_expense_action') <> 'warn'
            then private.large_expense((d ->> 'amount')::numeric)
    end
$$;

revoke all on function private.need_account(text, text), private.need_head(text), private.month_of(text, date),
    private.cash_balance(uuid, date), private.doc_purchase_bill(jsonb, jsonb), private.doc_receipt(jsonb, jsonb),
    private.doc_cheque_status(jsonb, jsonb), private.doc_ledger_entry(jsonb, jsonb),
    private.doc_account_transfer(jsonb, jsonb), private.doc_cash_closing(jsonb, jsonb),
    private.doc_expense(jsonb, jsonb), private.doc_month_lock(jsonb, jsonb), private.guard_month_lock()
    from public, anon, authenticated;

-- the final grey cost per meter of a locked month (finance.locked_cost)
create function private.locked_cost(p_on date) returns numeric
language sql stable security definer set search_path = '' as $$
    select (d.data ->> 'cost_per_meter')::numeric from public.document d
     where d.doc_type = 'month_lock' and d.status = 'active' and d.data ->> 'month' = to_char(p_on, 'YYYY-MM')
       and (d.data ->> 'locked')::boolean
       and exists (select 1 from public.month_lock l where l.locked and l.month = date_trunc('month', p_on)::date)
     order by d.created_at desc limit 1
$$;
revoke all on function private.locked_cost(date) from public, anon, authenticated;

-- P8-64: what a payment or receipt has been set against is never more than its money (FIN-E4)
create function private.check_money_allocated() returns jsonb
language sql stable set search_path = '' as $$
    select coalesce(jsonb_agg(private.finding('FIN-E4', d.doc_no || ': set against bills is more than the money',
               private.records('document', d.id::text, d.doc_no), private.txt(a.used - (d.data ->> 'amount')::numeric),
               a.used - (d.data ->> 'amount')::numeric)), '[]')
      from public.document d
      join lateral (select coalesce(sum(amount), 0) as used from public.bill_allocation
                     where source_id = d.id) a on true
     where d.doc_type in ('payment', 'receipt') and d.status = 'active' and a.used > (d.data ->> 'amount')::numeric
$$;
create function private.check_transfers() returns jsonb
language sql stable set search_path = '' as $$
    select coalesce(jsonb_agg(private.finding('BR-93', source_no || ': the transfer does not balance',
               private.records('document', source_id::text, source_no), private.txt(gap), gap)), '[]')
      from (select source_id, min(source_no) as source_no, sum(money_in - money_out) as gap
              from public.cash_line where source_type = 'transfer' group by source_id) t
     where gap <> 0
$$;
revoke all on function private.check_money_allocated(), private.check_transfers() from public, anon, authenticated;

insert into private.integrity_check (position, key, title, fields, fn)
select x.position, x.key, x.title, c.fields, x.fn
  from private.integrity_check c,
       (values (20, 'money_allocated', 'Payments against bills', 'check_money_allocated'),
               (21, 'transfers', 'Account transfers', 'check_transfers')) x(position, key, title, fn)
 where c.key = 'stock_never_negative';

do $do$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'purchase_bill' then 'finance.payables'
        when 'receipt' then 'finance.receive_payment'
        when 'cheque_status' then 'finance.cheque_register'
        when 'ledger_entry' then 'finance.manual_ledger'
        when 'account_transfer' then 'finance.cash_bank_book'
        when 'cash_closing' then 'finance.cash_bank_book'
        when 'expense' then 'finance.daily_expenses'
        when 'month_lock' then 'finance.cost_sheet'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'purchase_bill' then return private.doc_purchase_bill(ctx, d);
        when 'receipt' then return private.doc_receipt(ctx, d);
        when 'cheque_status' then return private.doc_cheque_status(ctx, d);
        when 'ledger_entry' then return private.doc_ledger_entry(ctx, d);
        when 'account_transfer' then return private.doc_account_transfer(ctx, d);
        when 'cash_closing' then return private.doc_cash_closing(ctx, d);
        when 'expense' then return private.doc_expense(ctx, d);
        when 'month_lock' then return private.doc_month_lock(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$),
        ('private.doc_feature(text)', $a$case p_type$a$,
         $b$case p_type
        when 'cheque_status' then 'cheques'
        when 'month_lock' then 'month_lock'$b$),
        ('private.doc_payment(jsonb,jsonb)',
         $a$if v_mode = 'Cheque' and btrim(coalesce(d ->> 'cheque_no', '')) = '' then$a$,
         $b$if v_mode = 'Cheque' and not private.feature_on('cheques') then
        perform private.block('mode', 'Cheques are switched off in Feature Control');
    end if;
    if v_mode = 'Cheque' and btrim(coalesce(d ->> 'cheque_no', '')) = '' then$b$),
        ('private.doc_payment(jsonb,jsonb)', $a$v_party.id, '{}', '{}');$a$,
         $b$v_party.id, '{}',
        case when v_mode = 'Cheque' then array['cheque:' || (ctx ->> 'source_id')] else '{}'::text[] end);$b$),
        ('private.doc_sale(jsonb,jsonb,text)', $a$'amount', v_recv));
    end if;$a$,
         $b$'amount', v_recv));
    end if;
    perform private.apply_advances(ctx, v_party.id, v_bill, 0, case when v_recv > 0 then 1 else 0 end);$b$),
        ('private.doc_job_work_delivery(jsonb,jsonb)', $a$'debit', v_amount, 'credit', 0));$a$,
         $b$'debit', v_amount, 'credit', 0));
    perform private.apply_advances(ctx, v_party.id, private.line_id((ctx ->> 'post_id')::uuid, 'bill', '1'));$b$),
        ('private.off_blockers(text)', $a$and w.balance <> 0$a$,
         $b$and w.balance <> 0
        union all
        select d.doc_no || ' cheque ' || (d.data ->> 'cheque_no') from public.document d
         where p_key = 'cheques' and d.doc_type in ('payment', 'receipt') and d.status = 'active'
           and d.data ->> 'mode' = 'Cheque'
           and coalesce((select c.data ->> 'status' from public.document c where c.doc_type = 'cheque_status'
                          and c.status = 'active' and c.data ->> 'cheque_id' = d.id::text
                          order by c.doc_date desc, c.created_at desc limit 1), 'Pending')
               in ('Pending', 'Deposited')$b$)
        , ('private.sale_item(text,text)',
         $a$cost := (v_than.data ->> 'cost')::numeric / (v_than.data ->> 'meters')::numeric;$a$,
         $b$cost := coalesce(private.locked_cost(v_than.doc_date),
                         (v_than.data ->> 'cost')::numeric / (v_than.data ->> 'meters')::numeric);$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $do$;
