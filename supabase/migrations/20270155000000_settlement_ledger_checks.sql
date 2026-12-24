-- PY-25 to PY-29 (PRD v3 Part 11 §7.8, §7.9; Part 14 §10.8; Part 18; FIN-42, FIN-60, FIN-62, FIN-69, PERM-09,
-- CC-57, CC-58): Final Settlement, the Worker Ledger fields, pay privacy, the payroll Integrity Checks and the
-- contract earning event. Keep in step with services/ops/final_settlement.py, ops/earnings.py and
-- services/reconciliation.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('final_settlement.doc_no', false, false, null, true),
    ('final_settlement.date', false, false, null, true),
    ('final_settlement.status', false, false, null, true),
    ('final_settlement.created_by', false, false, null, true),
    ('final_settlement.employee_id', true, false, null, false),
    ('final_settlement.paid_from', false, false, null, false),
    ('final_settlement.notes', false, false, null, false),
    ('final_settlement.month', false, false, null, false),
    ('final_settlement.working_days', false, false, null, false),
    ('final_settlement.days_present', false, false, null, false),
    ('final_settlement.ot_hours', false, false, null, false),
    ('final_settlement.deduction_reason', false, false, null, false),
    ('final_settlement.write_off', false, false, null, false),
    ('final_settlement.write_off_reason', false, false, null, false),
    ('final_settlement.monthly_salary', false, false, 'view_salaries', false),
    ('final_settlement.earned_salary', false, false, 'view_salaries', false),
    ('final_settlement.ot_amount', false, false, 'view_salaries', false),
    ('final_settlement.bonus', false, false, 'view_salaries', false),
    ('final_settlement.gross', false, false, 'view_salaries', false),
    ('final_settlement.other_deduction', false, false, 'view_salaries', false),
    ('final_settlement.balance_before', false, false, 'view_salaries', false),
    ('final_settlement.advance_outstanding', false, false, 'view_salaries', false),
    ('final_settlement.amount', false, false, 'view_salaries', false),
    ('final_settlement.received', false, false, 'view_salaries', false),
    ('final_settlement.written_off_amount', false, false, 'view_salaries', false),
    ('final_settlement.expense_head', false, false, 'view_salaries', false),
    ('final_settlement.balance_after', false, false, 'view_salaries', false),
    ('worker_ledger.date', false, false, null, false),
    ('worker_ledger.type', false, false, null, false),
    ('worker_ledger.reference', false, false, null, false),
    ('worker_ledger.description', false, false, null, false),
    ('worker_ledger.earned', false, false, 'view_salaries', false),
    ('worker_ledger.paid', false, false, 'view_salaries', false),
    ('worker_ledger.balance', false, false, 'view_salaries', false),
    ('worker_ledger.dr_cr', false, false, 'view_salaries', false);

-- the salary a settlement pays counts as salary of its month: no sheet takes that worker and month again
create or replace view private.salary_sheet as
select id, doc_no, doc_date, data ->> 'month' as month, (data ->> 'total_gross')::numeric as total_gross,
       (data ->> 'total_net')::numeric as total_net
  from public.document where doc_type = 'salary_sheet' and status = 'active'
union all
select id, doc_no, doc_date, data ->> 'month', (data ->> 'gross')::numeric, (data ->> 'gross')::numeric
  from public.document
 where doc_type = 'final_settlement' and status = 'active' and data ->> 'earned_salary' is not null;

create or replace view private.salary_sheet_row as
select d.id as sheet_id, d.doc_no, d.data ->> 'month' as month, (l.value ->> 'employee_id')::uuid as employee_id,
       (l.value ->> 'monthly_salary')::numeric as monthly_salary,
       (l.value ->> 'days_present')::numeric as days_present,
       (l.value ->> 'earned_salary')::numeric as earned_salary, (l.value ->> 'ot_amount')::numeric as ot_amount,
       (l.value ->> 'bonus')::numeric as bonus, (l.value ->> 'gross')::numeric as gross,
       (l.value ->> 'advance_deduction')::numeric as advance_deduction,
       (l.value ->> 'other_deduction')::numeric as other_deduction, (l.value ->> 'net')::numeric as net
  from public.document d, jsonb_array_elements(d.data -> 'lines') l
 where d.doc_type = 'salary_sheet' and d.status = 'active'
union all
select id, doc_no, data ->> 'month', (data ->> 'employee_id')::uuid, (data ->> 'monthly_salary')::numeric,
       (data ->> 'days_present')::numeric, (data ->> 'earned_salary')::numeric, (data ->> 'ot_amount')::numeric,
       (data ->> 'bonus')::numeric, (data ->> 'gross')::numeric, 0, (data ->> 'other_deduction')::numeric,
       (data ->> 'gross')::numeric
  from public.document
 where doc_type = 'final_settlement' and status = 'active' and data ->> 'earned_salary' is not null;

drop function private.salary_terms(uuid, date);
create function private.salary_terms(p_emp uuid, p_month date, p_until date default null,
                                     out salary numeric, out days integer, out month_days integer)
language plpgsql stable security definer set search_path = '' as $$
declare
    v_emp     public.employee;
    v_history jsonb;
    v_rate    numeric;
    v_entry   jsonb;
    v_day     date;
    v_first   date := date_trunc('month', p_month)::date;
    v_total   numeric := 0;
    v_value   numeric;
    v_missing boolean := false;
begin
    days := 0;
    month_days := extract(day from v_first + interval '1 month' - interval '1 day')::integer;
    select * into v_emp from public.employee where id = p_emp;
    if not found then
        return;
    end if;
    select rate, coalesce(pay_history, '[]') into v_rate, v_history from public.employee_pay where id = p_emp;
    v_history := coalesce(v_history, '[]');
    for v_day in select v_first + n from generate_series(0, month_days - 1) n loop
        continue when v_day < v_emp.joining_date or v_day > v_emp.leaving_date or v_day > p_until;
        select h.value into v_entry from jsonb_array_elements(v_history) with ordinality h(value, n)
         where nullif(h.value ->> 'from', '') is null or (h.value ->> 'from')::date <= v_day
         order by h.n desc limit 1;
        if v_entry is null and v_emp.joining_date is null then
            v_entry := v_history -> 0;
        end if;
        continue when coalesce(v_entry ->> 'pay_type', v_emp.pay_type) not in ('Salary', 'Monthly salary');
        days := days + 1;
        v_value := coalesce(nullif(v_entry ->> 'rate', '')::numeric, v_rate);
        if v_value is null then
            v_missing := true;
        else
            v_total := v_total + v_value;
        end if;
    end loop;
    if days > 0 and not v_missing then
        salary := round(v_total / days, 6);
    end if;
end $$;

create or replace function private.advance_outstanding(p_id uuid) returns numeric
language sql stable security definer set search_path = '' as $$
    select a.amount
         - coalesce((select sum((r.value ->> 'amount')::numeric) from public.document d,
                            jsonb_array_elements(coalesce(d.data -> 'recoveries', '[]')) r
                      where d.status = 'active' and r.value ->> 'advance_id' = p_id::text), 0)
         - coalesce((select sum((w.data ->> 'amount')::numeric) from public.document w
                      where w.status = 'active' and w.doc_type = 'advance_write_off'
                        and w.data ->> 'advance_id' = p_id::text), 0)
         - coalesce((select sum((x.value ->> 'amount')::numeric) from public.document s,
                            jsonb_array_elements(coalesce(s.data -> 'written_off', '[]')) x
                      where s.status = 'active' and s.doc_type = 'final_settlement'
                        and x.value ->> 'advance_id' = p_id::text), 0)
      from (select (data ->> 'amount')::numeric as amount from public.document where id = p_id) a
$$;

create function private.doc_final_settlement(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_self        uuid := (ctx ->> 'source_id')::uuid;
    v_on          date := (ctx ->> 'date')::date;
    v_month       text := to_char((ctx ->> 'date')::date, 'YYYY-MM');
    v_emp         text := d ->> 'employee_id';
    v_name        text;
    v_account     public.account;
    v_terms       record;
    v_pay         record;
    v_row         record;
    v_head        record;
    v_marked      integer := 0;
    v_days_m      numeric;
    v_hours_m     numeric;
    v_working     numeric;
    v_factor      numeric;
    v_days        numeric;
    v_hours       numeric;
    v_bonus       numeric;
    v_earned      numeric;
    v_ot          numeric;
    v_gross       numeric := 0;
    v_salary      jsonb;
    v_other       numeric;
    v_reason      text := btrim(coalesce(d ->> 'deduction_reason', ''));
    v_before      numeric;
    v_owed_adv    numeric;
    v_net         numeric;
    v_paid        numeric;
    v_owed        numeric;
    v_received    numeric;
    v_written     numeric := 0;
    v_why         text := btrim(coalesce(d ->> 'write_off_reason', ''));
    v_taken       numeric;
    v_gone        numeric;
    v_used        numeric;
    v_forgiven    numeric;
    v_recoveries  jsonb := '[]';
    v_written_off jsonb := '[]';
    v_payments    jsonb := '[]';
    v_uses        text[] := '{}';
    n             integer := 0;
begin
    if not private.has_flag('view_salaries') then
        perform private.block('PERM', 'your role does not see salaries');
    end if;
    -- never edited
    if exists (select 1 from public.document where id = v_self and status <> 'pending') then
        perform private.block('entry', 'is never edited: cancel it with a reason and enter it again');
    end if;
    if coalesce(v_emp, '') = '' then
        perform private.block('employee_id', 'required');
    end if;
    perform private.need_employee(v_emp, 'employee_id');
    select name into v_name from public.employee where id = v_emp::uuid;

    v_salary := jsonb_build_object('monthly_salary', null, 'working_days', null, 'days_present', null,
        'earned_salary', null, 'ot_hours', null, 'ot_amount', null, 'bonus', null);
    select * into v_terms from private.salary_terms(v_emp::uuid, v_on, v_on);
    if v_terms.days > 0 and not exists (select 1 from private.salary_sheet_row r
            where r.month = v_month and r.employee_id = v_emp::uuid and r.sheet_id <> v_self) then
        if v_terms.salary is null then
            perform private.block('employee_id', v_name || ' has no salary on record');
        end if;
        if exists (select 1 from public.month_lock where locked and month = date_trunc('month', v_on)::date) then
            perform private.block('date', 'the month is locked');
        end if;
        select working_days, ot_factor into v_pay from public.employee_pay where id = v_emp::uuid;
        v_working := coalesce(v_pay.working_days, private.setting('working_days_per_month')::numeric);
        v_factor := coalesce(v_pay.ot_factor, private.setting('overtime_rate_factor')::numeric);
        if private.feature_on('attendance_register') then
            select count(*),
                   coalesce(sum((private.setting('attendance_day_values')::jsonb
                                 ->> (l.value ->> 'attendance_status'))::numeric), 0),
                   coalesce(sum(nullif(l.value ->> 'ot_hours', '')::numeric), 0)
              into v_marked, v_days_m, v_hours_m
              from public.document a, jsonb_array_elements(a.data -> 'lines') l
             where a.doc_type = 'attendance' and a.status = 'active' and to_char(a.doc_date, 'YYYY-MM') = v_month
               and l.value ->> 'employee_id' = v_emp;
        end if;
        v_days := private.num(d, 'days_present', case when v_marked > 0 then v_days_m
                              else round(v_working * v_terms.days / v_terms.month_days, 6) end, false);
        if v_days > v_terms.month_days then
            perform private.block('days_present', v_name || ': more days than the month has');
        end if;
        v_hours := private.num(d, 'ot_hours', case when v_marked > 0 then v_hours_m else 0 end, false);
        v_bonus := private.num(d, 'bonus', 0, false);
        v_earned := round(v_terms.salary * v_days / v_working, 6);
        v_ot := round(v_hours * v_terms.salary * v_factor / (v_working * 8), 6);
        v_gross := v_earned + v_ot + v_bonus;
        v_salary := jsonb_build_object('monthly_salary', private.txt(v_terms.salary),
            'working_days', private.txt(v_working), 'days_present', private.txt(v_days),
            'earned_salary', private.txt(v_earned), 'ot_hours', private.txt(v_hours),
            'ot_amount', private.txt(v_ot), 'bonus', private.txt(v_bonus));
    end if;

    v_other := private.num(d, 'other_deduction', 0, false);
    if v_other > 0 and v_reason = '' then
        perform private.block('deduction_reason', 'say why it is deducted');
    end if;
    select coalesce(sum(amount), 0) into v_before from public.worker_line where employee_id = v_emp::uuid;
    select coalesce(sum(o.left_over), 0) into v_owed_adv
      from (select private.advance_outstanding(a.id) as left_over from public.document a
             where a.doc_type = 'advance' and a.status = 'active' and a.data ->> 'employee_id' = v_emp) o
     where o.left_over > 0;
    if v_other > greatest(0, v_before + v_owed_adv + v_gross) then
        perform private.block('other_deduction', 'not above what is unpaid');
    end if;
    v_net := v_before + v_gross - v_other;
    v_paid := greatest(0, v_net);
    v_owed := greatest(0, -v_net);
    -- the money was handed over as the PC worked it out: a different balance here must be looked at first
    if v_paid <> coalesce(nullif(d ->> 'amount', '')::numeric, v_paid) then
        perform private.block('amount', 'the balance on the server differs: the worker may already have been paid');
    end if;
    v_received := private.num(d, 'received', 0, false);
    if v_received > v_owed then
        perform private.block('received', 'more than the worker owes');
    end if;
    if coalesce((d ->> 'write_off')::boolean, false) then
        v_written := v_owed - v_received;
    end if;
    if v_written > 0 then
        if private.current_app_role() <> 'owner' then
            perform private.block('PERM', 'only the Owner writes off what a worker owes');
        end if;
        if v_why = '' then
            perform private.block('write_off_reason', 'required');
        end if;
        if v_written > coalesce(nullif(d ->> 'written_off_amount', '')::numeric, v_written) then
            perform private.block('written_off_amount', 'the worker owes more on the server: look again');
        end if;
        select id, name into v_head from public.expense_head
         where id = '5f000009-0000-4000-8000-000000000002' or name = 'Bad debts – workers'
         order by id <> '5f000009-0000-4000-8000-000000000002' limit 1;
        if not found then
            perform private.block('expense_head', 'the expense head Bad debts – workers is missing');
        end if;
    end if;
    if v_gross = 0 and v_other = 0 and v_before = 0 and v_owed_adv = 0 then
        perform private.block('employee_id', 'there is nothing to settle for ' || v_name);
    end if;
    if v_paid > 0 or v_received > 0 then
        select * into v_account from public.account where id = nullif(d ->> 'paid_from', '')::uuid;
        if not found or not v_account.active then
            perform private.block('paid_from', 'choose an active account');
        end if;
    end if;

    for v_row in select * from private.sheet_due where employee_id = v_emp::uuid and due > 0
                  order by doc_date, doc_no collate "C" loop
        v_payments := v_payments || jsonb_build_object('sheet_id', v_row.sheet_id, 'employee_id', v_emp,
                                                       'amount', private.txt(v_row.due));
        v_uses := v_uses || (v_row.doc_type || ':' || v_row.sheet_id::text);
    end loop;

    -- advances, oldest first (PD-72): netted against what was earned, then received in cash, then written off
    v_taken := greatest(0, v_owed_adv - v_owed);
    v_taken := v_taken + least(v_owed_adv - v_taken, v_received);
    v_gone := least(v_owed_adv - v_taken, v_written);
    for v_row in select a.id, private.advance_outstanding(a.id) as left_over from public.document a
                  where a.doc_type = 'advance' and a.status = 'active' and a.data ->> 'employee_id' = v_emp
                  order by a.doc_date, a.created_at, a.doc_no loop
        continue when v_row.left_over <= 0;
        v_used := least(v_row.left_over, v_taken);
        v_taken := v_taken - v_used;
        if v_used > 0 then
            v_recoveries := v_recoveries || jsonb_build_object('advance_id', v_row.id, 'amount', private.txt(v_used));
        end if;
        v_forgiven := least(v_row.left_over - v_used, v_gone);
        v_gone := v_gone - v_forgiven;
        if v_forgiven > 0 then
            v_written_off := v_written_off
                || jsonb_build_object('advance_id', v_row.id, 'amount', private.txt(v_forgiven));
        end if;
        if v_used > 0 or v_forgiven > 0 then
            v_uses := v_uses || ('advance:' || v_row.id::text);
        end if;
    end loop;

    if v_gross > 0 then
        n := n + 1;
        perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp,
            'source_type', 'final_settlement', 'kind', 'earned', 'amount', v_gross));
    end if;
    if v_other > 0 then
        n := n + 1;
        perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp,
            'source_type', 'final_settlement', 'kind', 'deduction', 'amount', -v_other));
    end if;
    if v_received > 0 then
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'wages',
            'account_id', v_account.id, 'money_in', v_received, 'money_out', 0));
        n := n + 1;
        perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp,
            'source_type', 'final_settlement', 'kind', 'adjustment', 'amount', v_received));
    end if;
    if v_paid > 0 then
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'wages',
            'account_id', v_account.id, 'money_in', 0, 'money_out', v_paid));
        n := n + 1;
        perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp,
            'source_type', 'final_settlement', 'kind', 'paid', 'amount', -v_paid));
    end if;
    if v_written > 0 then
        n := n + 1;
        perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp,
            'source_type', 'final_settlement', 'kind', 'write_off', 'amount', v_written));
    end if;

    return private.result(v_salary || jsonb_build_object('date', ctx ->> 'date', 'month', v_month,
        'employee_id', v_emp, 'paid_from', v_account.id, 'notes', btrim(coalesce(d ->> 'notes', '')),
        'gross', private.txt(v_gross), 'other_deduction', private.txt(v_other), 'deduction_reason', v_reason,
        'balance_before', private.txt(v_before), 'advance_outstanding', private.txt(v_owed_adv),
        'amount', private.txt(v_paid), 'received', private.txt(v_received), 'write_off', v_written > 0,
        'write_off_reason', case when v_written > 0 then v_why else '' end,
        'written_off_amount', private.txt(v_written),
        'expense_head_id', case when v_written > 0 then v_head.id end,
        'expense_head', case when v_written > 0 then v_head.name end,
        'balance_after', private.txt(v_written + v_received - v_owed), 'recoveries', v_recoveries,
        'written_off', v_written_off, 'sheet_payments', v_payments), null,
        array(select distinct u from unnest(v_uses) u), array['final_settlement:' || v_self::text]);
end $$;

-- pay privacy (FIN-42, PERM-09): entries that are nothing but pay, and their money, need view_salaries
create policy document_pay on public.document as restrictive for select to authenticated
    using (doc_type not in ('salary_sheet', 'contract_sheet', 'pay_worker', 'advance', 'advance_write_off', 'earning_adjustment', 'final_settlement') or (select private.has_flag('view_salaries')));
create policy cash_line_pay on public.cash_line as restrictive for select to authenticated
    using (source_type not in ('advance', 'wages', 'salary') or (select private.has_flag('view_salaries')));

-- contract earning event (Part 14 §10.8, OQ-11): cloth is paid once ------------------------------------------------
create function private.meter_earnings(p_worker uuid, p_on date, p_meters numeric, p_quality uuid, p_loom_type text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    v_who  record;
    v_rate numeric;
begin
    select * into v_who from private.contract_worker(p_worker, p_on);
    if not found or coalesce(v_who.basis, 'meter') <> 'meter' or coalesce(p_meters, 0) = 0 then
        return '[]';
    end if;
    v_rate := private.worker_rate(p_worker, v_who.job, 'meter', p_on, p_quality, null, p_loom_type);
    if v_rate is null then
        perform private.no_rate('weaver_id', v_who.name, v_who.job, p_on, p_quality, null);
    end if;
    return jsonb_build_array(jsonb_build_object('employee_id', p_worker, 'amount', round(p_meters * v_rate, 6),
        'quantity', p_meters, 'rate', v_rate));
end $$;

create or replace function private.doc_production(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_out    jsonb := private.doc_production_base(ctx, d);
    v_data   jsonb := v_out -> 'data';
    v_on     date := (ctx ->> 'date')::date;
    v_self   uuid := (ctx ->> 'source_id')::uuid;
    v_weaver uuid := nullif(v_out -> 'data' ->> 'weaver_id', '')::uuid;
    v_old    jsonb;
    v_event  text;
    v_loom   text;
    v_wanted jsonb;
    v_n      integer;
begin
    select data into v_old from public.document where id = v_self;  -- the version being replaced
    -- a saved entry keeps the event it was made under
    v_event := case when v_old is not null then v_old ->> 'pay_event'
                    when private.feature_on('contract_pay') and private.setting('earning_event') = 'production'
                    then 'production' end;
    if v_event is not null then
        v_data := v_data || jsonb_build_object('pay_event', v_event);
        v_out := jsonb_set(v_out, '{data}', v_data);
    end if;
    if not private.feature_on('contract_pay') then
        return v_out;
    end if;
    select loom_type into v_loom from public.loom where id = (v_data ->> 'loom_id')::uuid;
    v_wanted := private.day_earnings(v_weaver, v_on, v_self, (v_data ->> 'quality_id')::uuid, v_loom);
    if v_event = 'production' then
        v_wanted := v_wanted || private.meter_earnings(v_weaver, v_on, (v_data ->> 'meters')::numeric,
            (v_data ->> 'quality_id')::uuid, v_loom);
    end if;
    v_n := private.settle_earnings(ctx, 0, 'production', v_self, ctx ->> 'source_no', v_wanted);
    if v_old is not null
       and ((v_old ->> 'weaver_id')::uuid, (v_old ->> 'date')::date) is distinct from (v_weaver, v_on) then
        perform private.cover_day(ctx, v_n, (v_old ->> 'weaver_id')::uuid, (v_old ->> 'date')::date, v_self);
    end if;
    return v_out;
end $$;

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_doffing(jsonb,jsonb)', $a$    v_wanted  jsonb := '[]';
begin$a$, $b$    v_wanted  jsonb := '[]';
    v_event   text;
    v_old     jsonb;
    v_pay     numeric;
    v_woven_m numeric;
    v_paid_m  numeric;
    v_extra   jsonb := '{}';
begin$b$),
        ('private.doc_doffing(jsonb,jsonb)',
         $a$    if private.feature_on('contract_pay') then
        for v_row in$a$,
         $b$    select data into v_old from public.document where id = v_self;
    v_event := case when v_old is not null then v_old ->> 'pay_event'
                    when private.setting('earning_event') = 'production' then 'production' end;
    v_pay := v_meters;
    if private.feature_on('contract_pay') then
        -- the part of the than that Daily Production already paid is not paid again
        select coalesce(sum((data ->> 'meters')::numeric), 0),
               coalesce(sum((data ->> 'meters')::numeric) filter (where data ->> 'pay_event' = 'production'), 0)
          into v_woven_m, v_paid_m from public.document where id::text = any (v_used);
        if v_woven_m > 0 then
            v_pay := round(v_meters * (v_woven_m - v_paid_m) / v_woven_m, 6);
        elsif v_event = 'production' and private.feature_on('daily_production') then
            v_pay := 0;
        end if;
    end if;
    if v_event is not null then
        v_extra := v_extra || jsonb_build_object('pay_event', v_event);
    end if;
    if v_pay <> v_meters then
        v_extra := v_extra || jsonb_build_object('pay_meters', private.txt(v_pay));
    end if;

    if private.feature_on('contract_pay') then
        for v_row in$b$),
        ('private.doc_doffing(jsonb,jsonb)',
         $a$coalesce(v_who.basis, 'meter') <> 'meter' or v_row.w = 0;$a$,
         $b$coalesce(v_who.basis, 'meter') <> 'meter' or v_row.w = 0 or v_pay = 0;$b$),
        ('private.doc_doffing(jsonb,jsonb)',
         $a$'amount', round(v_meters * v_row.w * v_rate / v_total, 6),
                'quantity', round(v_meters * v_row.w / v_total, 6)$a$,
         $b$'amount', round(v_pay * v_row.w * v_rate / v_total, 6),
                'quantity', round(v_pay * v_row.w / v_total, 6)$b$),
        ('private.doc_doffing(jsonb,jsonb)', $a$'split_rows', to_jsonb(v_used)));$a$,
         $b$'split_rows', to_jsonb(v_used)) || v_extra);$b$),
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'final_settlement' then 'payroll.pay_worker'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'attendance' then return private.doc_attendance(ctx, d);$a$,
         $b$when 'final_settlement' then return private.doc_final_settlement(ctx, d);
        when 'attendance' then return private.doc_attendance(ctx, d);$b$),
        ('public.sf_save_document(jsonb)',
         $a$        if v_action = 'cancel' then
            perform private.cancel_earnings($a$,
         $b$        if v_type in ('salary_sheet', 'contract_sheet', 'pay_worker', 'advance', 'advance_write_off', 'earning_adjustment', 'final_settlement') and not private.has_flag('view_salaries') then
            perform private.block('PERM', 'your role does not see salaries');
        end if;
        if v_action = 'cancel' then
            perform private.cancel_earnings($b$),
        ('public.sf_pull_documents(bigint,integer)',
         $a$private.has_perm(private.doc_menu(t.doc_type), 'view')$a$,
         $b$private.has_perm(private.doc_menu(t.doc_type), 'view')
                   and (t.doc_type not in ('salary_sheet', 'contract_sheet', 'pay_worker', 'advance', 'advance_write_off', 'earning_adjustment', 'final_settlement') or private.has_flag('view_salaries'))$b$),
        ('public.sf_pull_cash_lines(bigint,integer)',
         $a$not private.source_blind(t.source_id, v_blind)$a$,
         $b$not private.source_blind(t.source_id, v_blind)
          and (t.source_type not in ('advance', 'wages', 'salary') or private.has_flag('view_salaries'))$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;

-- Integrity Check (Part 18), the twins of services/reconciliation.py -----------------------------------------------
create function private.check_worker_balance() returns jsonb
language sql stable set search_path = '' as $$
    with docs as (
        select id, doc_no, doc_type, data, status from public.document
         where status = 'cancelled' or (status = 'active' and doc_type in ('salary_sheet', 'contract_sheet', 'pay_worker', 'advance', 'advance_write_off', 'earning_adjustment', 'final_settlement'))),
    entry(source_id, worker, amount) as (
        select d.id, (l.value ->> 'employee_id')::uuid,
               case d.doc_type when 'salary_sheet' then coalesce((l.value ->> 'gross')::numeric, 0) else 0 end
               - coalesce((l.value ->> 'other_deduction')::numeric, 0)
          from docs d, jsonb_array_elements(d.data -> 'lines') l
         where d.status = 'active' and d.doc_type in ('salary_sheet', 'contract_sheet')
        union all
        select id, (data ->> 'employee_id')::uuid, case doc_type
                   when 'advance' then -(data ->> 'amount')::numeric
                   when 'advance_write_off' then (data ->> 'amount')::numeric
                   when 'earning_adjustment' then (data ->> 'amount')::numeric
                   when 'pay_worker' then -((data ->> 'amount')::numeric
                        - coalesce((data ->> 'new_advance')::numeric, 0))
                        - coalesce((data ->> 'other_deduction')::numeric, 0)
                   else coalesce((data ->> 'gross')::numeric, 0) + coalesce((data ->> 'received')::numeric, 0)
                        + coalesce((data ->> 'written_off_amount')::numeric, 0)
                        - coalesce((data ->> 'other_deduction')::numeric, 0)
                        - coalesce((data ->> 'amount')::numeric, 0) end
          from docs
         where status = 'active' and doc_type not in ('salary_sheet', 'contract_sheet')),
    both_sides as (
        select source_id, employee_id as worker, amount as ledger, 0::numeric as entry from public.worker_line
        union all
        select source_id, worker, 0, amount from entry),
    differs as (
        select d.id, d.doc_no, b.worker, sum(b.ledger) as ledger, sum(b.entry) as entry
          from both_sides b join docs d on d.id = b.source_id
         group by d.id, d.doc_no, b.worker
        having abs(sum(b.ledger) - sum(b.entry)) > 0.000001),
    found as (
        select private.finding('FIN-60', format('%s: the ledger of %s differs from the entry', x.doc_no,
                   coalesce(e.name, x.worker::text)), private.records('document', x.id::text, x.doc_no),
                   format('ledger %s, entry %s', x.ledger, x.entry), x.ledger - x.entry) as f
          from differs x left join public.employee e on e.id = x.worker
        union all
        select private.finding('FIN-60', format('%s: a %s line has the wrong sign', source_no, kind),
                   private.records('document', source_id::text, source_no), amount::text, amount)
          from public.worker_line
         where kind not in ('opening', 'adjustment')
           and (amount > 0) <> ((kind in ('earned', 'write_off')) = (reverses_id is null))
        union all
        select private.finding('FIN-69', format('%s is inactive with a balance', e.name),
                   private.records('employee', e.id::text, e.name), w.balance::text, w.balance)
          from public.employee e join public.worker_balance w on w.employee_id = e.id
         where not e.active and w.balance <> 0
        union all
        select private.finding('FIN-60', format('%s: more was recovered than was advanced', d.doc_no),
                   private.records('document', d.id::text, d.doc_no),
                   (-private.advance_outstanding(d.id))::text, private.advance_outstanding(d.id))
          from public.document d
         where d.doc_type = 'advance' and d.status = 'active' and private.advance_outstanding(d.id) < 0)
    select coalesce(jsonb_agg(f), '[]') from found
$$;

create function private.check_earnings_doffing() returns jsonb
language sql stable set search_path = '' as $$
    with thans as (
        select id, doc_no, data, coalesce(nullif(data ->> 'pay_meters', '')::numeric,
                                          (data ->> 'meters')::numeric) as meters
          from public.document where doc_type = 'doffing' and status = 'active'),
    shares as (
        select t.id, t.doc_no, (x.value ->> 'employee_id')::uuid as worker, (x.value ->> 'pct')::numeric as pct
          from thans t, jsonb_array_elements(coalesce(t.data -> 'shares', '[]')) x),
    earned as (
        select w.source_id as id, w.employee_id as worker, sum(w.amount) as amount, max(w.rate) as rate,
               count(*) as n
          from public.worker_line w
         where w.source_type in ('doffing', 'beam_loading', 'production')
           and w.source_id in (select id from thans)
         group by w.source_id, w.employee_id),
    judged as (
        select t.id, t.doc_no, e.worker, e.amount,
               case when coalesce(t.meters * s.pct / 100, 0) <> 0 and e.n = 1 and e.rate is not null
                    then round(t.meters * s.pct / 100 * e.rate, 6) else 0 end as wanted,
               case when coalesce(t.meters * s.pct / 100, 0) = 0 then e.amount <> 0
                    when e.n = 1 and e.rate is not null
                    then abs(e.amount - t.meters * s.pct / 100 * e.rate) > 0.01
                    else e.amount < 0 end as wrong
          from earned e join thans t on t.id = e.id
          left join shares s on s.id = e.id and s.worker = e.worker),
    found as (
        select private.finding('Part 18', format('%s: the shares do not total 100%%', doc_no),
                   private.records('document', id::text, doc_no), format('%s%%', sum(pct)), sum(pct) - 100) as f
          from shares group by id, doc_no having sum(pct) <> 100
        union all
        select private.finding('Part 18', format('%s: the earning of %s is not meters × share × rate', j.doc_no,
                   coalesce(e.name, j.worker::text)), private.records('document', j.id::text, j.doc_no),
                   format('earned %s, expected %s', j.amount, j.wanted), j.amount - j.wanted)
          from judged j left join public.employee e on e.id = j.worker where j.wrong)
    select coalesce(jsonb_agg(f), '[]') from found
$$;

insert into private.integrity_check (position, key, title, fields, fn) values
    (10, 'worker_balance', 'Worker balances agree with their entries',
     array['worker_ledger.paid', 'worker_ledger.balance', 'worker_earning.amount'], 'check_worker_balance'),
    (11, 'earnings_doffing', 'Earnings agree with doffing',
     array['worker_ledger.paid', 'worker_ledger.balance', 'worker_earning.amount'], 'check_earnings_doffing');

revoke all on function private.salary_terms(uuid, date, date), private.doc_final_settlement(jsonb, jsonb),
    private.meter_earnings(uuid, date, numeric, uuid, text), private.check_worker_balance(),
    private.check_earnings_doffing() from public, anon, authenticated;
