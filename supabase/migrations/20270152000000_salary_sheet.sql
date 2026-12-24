-- PY-14, PY-15, PY-17 (PRD v3 Part 11 §7.6; FIN-40, FIN-41, F-30, F-31, PD-72, PERM-09): the Salary Sheet as a
-- document. It travels by sf_save_document and sf_pull_documents; unposting is its cancel. Keep in step with
-- services/ops/salary_sheet.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('salary_sheet.doc_no', false, false, null, true),
    ('salary_sheet.date', false, false, null, true),
    ('salary_sheet.status', false, false, null, true),
    ('salary_sheet.created_by', false, false, null, true),
    ('salary_sheet.month', false, false, null, false),
    ('salary_sheet.employee_id', true, false, null, false),
    ('salary_sheet.monthly_salary', false, false, 'view_salaries', false),
    ('salary_sheet.working_days', false, false, null, false),
    ('salary_sheet.days_present', false, false, null, false),
    ('salary_sheet.earned_salary', false, false, 'view_salaries', false),
    ('salary_sheet.ot_hours', false, false, null, false),
    ('salary_sheet.ot_factor', false, false, null, false),
    ('salary_sheet.ot_amount', false, false, 'view_salaries', false),
    ('salary_sheet.bonus', false, false, 'view_salaries', false),
    ('salary_sheet.gross', false, false, 'view_salaries', false),
    ('salary_sheet.advance_outstanding', false, false, 'view_salaries', false),
    ('salary_sheet.advance_deduction', false, false, 'view_salaries', false),
    ('salary_sheet.other_deduction', false, false, 'view_salaries', false),
    ('salary_sheet.deduction_reason', false, false, null, false),
    ('salary_sheet.net', false, false, 'view_salaries', false),
    ('salary_sheet.total_gross', false, false, 'view_salaries', false),
    ('salary_sheet.total_net', false, false, 'view_salaries', false);

-- the sheet and row tables: posted sheets only
create view private.salary_sheet as
select id, doc_no, doc_date, data ->> 'month' as month, (data ->> 'total_gross')::numeric as total_gross,
       (data ->> 'total_net')::numeric as total_net
  from public.document where doc_type = 'salary_sheet' and status = 'active';

create view private.salary_sheet_row as
select d.id as sheet_id, d.doc_no, d.data ->> 'month' as month, (l.value ->> 'employee_id')::uuid as employee_id,
       (l.value ->> 'monthly_salary')::numeric as monthly_salary,
       (l.value ->> 'days_present')::numeric as days_present,
       (l.value ->> 'earned_salary')::numeric as earned_salary, (l.value ->> 'ot_amount')::numeric as ot_amount,
       (l.value ->> 'bonus')::numeric as bonus, (l.value ->> 'gross')::numeric as gross,
       (l.value ->> 'advance_deduction')::numeric as advance_deduction,
       (l.value ->> 'other_deduction')::numeric as other_deduction, (l.value ->> 'net')::numeric as net
  from public.document d, jsonb_array_elements(d.data -> 'lines') l
 where d.doc_type = 'salary_sheet' and d.status = 'active';

-- monthly salary (average over the salaried days, null if one has none), salaried days, days in the month
create function private.salary_terms(p_emp uuid, p_month date, out salary numeric, out days integer,
                                     out month_days integer)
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
        continue when v_day < v_emp.joining_date or v_day > v_emp.leaving_date;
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

create function private.doc_salary_sheet(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_self     uuid := (ctx ->> 'source_id')::uuid;
    v_on       date := (ctx ->> 'date')::date;
    v_month    text := to_char((ctx ->> 'date')::date, 'YYYY-MM');
    v_given    jsonb := d -> 'lines';
    v_line     jsonb;
    v_lines    jsonb := '[]';
    v_taken    jsonb := '[]';
    v_uses     text[] := '{}';
    v_seen     text[] := '{}';
    v_emp      public.employee;
    v_pay      record;
    v_terms    record;
    v_adv      record;
    v_other_no text;
    v_working  numeric;
    v_factor   numeric;
    v_marked   integer;
    v_days_m   numeric;
    v_hours_m  numeric;
    v_days     numeric;
    v_hours    numeric;
    v_bonus    numeric;
    v_other    numeric;
    v_reason   text;
    v_earned   numeric;
    v_ot       numeric;
    v_gross    numeric;
    v_owed     numeric;
    v_planned  numeric;
    v_deduct   numeric;
    v_left     numeric;
    v_part     numeric;
    v_total    numeric := 0;
    v_net      numeric := 0;
    n          integer := 0;
begin
    if not private.has_flag('view_salaries') then
        perform private.block('PERM', 'your role does not see salaries');
    end if;
    if exists (select 1 from public.document where id = v_self and data ->> 'month' <> v_month) then
        perform private.block('date', 'the month cannot change: unpost this sheet and make another');
    end if;
    if exists (select 1 from public.month_lock where locked and month = date_trunc('month', v_on)::date) then
        perform private.block('date', 'the month is locked');
    end if;
    if v_given is null then
        select coalesce(jsonb_agg(jsonb_build_object('employee_id', e.id) order by e.name, e.employee_code), '[]')
          into v_given from public.employee e
         where e.active and (private.salary_terms(e.id, v_on)).days > 0
           and not exists (select 1 from private.salary_sheet_row r
                            where r.month = v_month and r.employee_id = e.id and r.sheet_id <> v_self);
    end if;
    for v_line in select value from jsonb_array_elements(v_given) loop
        if coalesce(v_line ->> 'employee_id', '') = '' then
            perform private.block('employee_id', 'required');
        end if;
        perform private.need_employee(v_line ->> 'employee_id', 'employee_id');
        select * into v_emp from public.employee where id = (v_line ->> 'employee_id')::uuid;
        if v_emp.id::text = any (v_seen) then
            perform private.block('employee_id', 'a worker is listed twice');
        end if;
        v_seen := v_seen || v_emp.id::text;
        select * into v_terms from private.salary_terms(v_emp.id, v_on);
        if v_terms.days = 0 then
            perform private.block('employee_id', v_emp.name || ' is not on salary in this month');
        end if;
        if v_terms.salary is null then
            perform private.block('employee_id', v_emp.name || ' has no salary on record');
        end if;
        select doc_no into v_other_no from private.salary_sheet_row
         where month = v_month and employee_id = v_emp.id and sheet_id <> v_self limit 1;
        if found then
            perform private.block('employee_id', v_emp.name || ' is already on ' || v_other_no);
        end if;
        select working_days, ot_factor into v_pay from public.employee_pay where id = v_emp.id;
        v_working := coalesce(v_pay.working_days, private.setting('working_days_per_month')::numeric);
        v_factor := coalesce(v_pay.ot_factor, private.setting('overtime_rate_factor')::numeric);

        v_marked := 0;
        if private.feature_on('attendance_register') then
            select count(*),
                   coalesce(sum((private.setting('attendance_day_values')::jsonb
                                 ->> (l.value ->> 'attendance_status'))::numeric), 0),
                   coalesce(sum(nullif(l.value ->> 'ot_hours', '')::numeric), 0)
              into v_marked, v_days_m, v_hours_m
              from public.document a, jsonb_array_elements(a.data -> 'lines') l
             where a.doc_type = 'attendance' and a.status = 'active' and to_char(a.doc_date, 'YYYY-MM') = v_month
               and l.value ->> 'employee_id' = v_emp.id::text;
        end if;
        v_days := private.num(v_line, 'days_present', case when v_marked > 0 then v_days_m
                              else round(v_working * v_terms.days / v_terms.month_days, 6) end, false);
        if v_days > v_terms.month_days then
            perform private.block('days_present', v_emp.name || ': more days than the month has');
        end if;
        v_hours := private.num(v_line, 'ot_hours', case when v_marked > 0 then v_hours_m else 0 end, false);
        v_bonus := private.num(v_line, 'bonus', 0, false);
        v_other := private.num(v_line, 'other_deduction', 0, false);
        v_reason := btrim(coalesce(v_line ->> 'deduction_reason', ''));
        if v_other > 0 and v_reason = '' then
            perform private.block('deduction_reason', v_emp.name || ': say why it is deducted');
        end if;
        v_earned := round(v_terms.salary * v_days / v_working, 6);
        v_ot := round(v_hours * v_terms.salary * v_factor / (v_working * 8), 6);
        v_gross := v_earned + v_ot + v_bonus;
        if v_other > v_gross then
            perform private.block('other_deduction', v_emp.name || ': not above the gross');
        end if;

        -- this sheet's own recoveries are already out: the old version was set aside before building
        select coalesce(sum(o.left_over), 0),
               coalesce(sum(case o.plan when 'full' then o.left_over
                                        when 'instalment' then least(o.instalment, o.left_over) else 0 end), 0)
          into v_owed, v_planned
          from (select private.advance_outstanding(a.id) as left_over, a.data ->> 'recovery_plan' as plan,
                       (a.data ->> 'instalment')::numeric as instalment
                  from public.document a
                 where a.doc_type = 'advance' and a.status = 'active'
                   and a.data ->> 'employee_id' = v_emp.id::text) o
         where o.left_over > 0;
        v_deduct := private.num(v_line, 'advance_deduction', least(v_planned, v_gross - v_other), false);
        if v_deduct > least(v_owed, v_gross - v_other) then
            perform private.block('advance_deduction', v_emp.name || ': more than is owed or earned');
        end if;
        v_left := v_deduct;
        for v_adv in select a.id, private.advance_outstanding(a.id) as left_over from public.document a
                      where a.doc_type = 'advance' and a.status = 'active'
                        and a.data ->> 'employee_id' = v_emp.id::text
                      order by a.doc_date, a.created_at, a.doc_no loop
            continue when v_adv.left_over <= 0;
            v_part := least(v_left, v_adv.left_over);
            exit when v_part <= 0;
            v_taken := v_taken || jsonb_build_object('advance_id', v_adv.id, 'amount', private.txt(v_part));
            v_uses := v_uses || ('advance:' || v_adv.id::text);
            v_left := v_left - v_part;
        end loop;

        v_lines := v_lines || jsonb_build_object('employee_id', v_emp.id, 'monthly_salary', private.txt(v_terms.salary),
            'working_days', private.txt(v_working), 'days_present', private.txt(v_days),
            'earned_salary', private.txt(v_earned), 'ot_hours', private.txt(v_hours),
            'ot_factor', private.txt(v_factor), 'ot_amount', private.txt(v_ot), 'bonus', private.txt(v_bonus),
            'gross', private.txt(v_gross), 'advance_outstanding', private.txt(v_owed),
            'advance_deduction', private.txt(v_deduct), 'other_deduction', private.txt(v_other),
            'deduction_reason', v_reason, 'net', private.txt(v_gross - v_deduct - v_other));
        v_total := v_total + v_gross;
        v_net := v_net + v_gross - v_deduct - v_other;
        if v_gross > 0 then
            n := n + 1;
            perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp.id,
                'source_type', 'salary_sheet', 'kind', 'earned', 'amount', v_gross));
        end if;
        if v_other > 0 then
            n := n + 1;
            perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp.id,
                'source_type', 'salary_sheet', 'kind', 'deduction', 'amount', -v_other));
        end if;
    end loop;
    if v_total <= 0 then
        perform private.block('lines', 'no salary to post');
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'month', v_month, 'lines', v_lines,
        'recoveries', v_taken, 'total_gross', private.txt(v_total), 'total_net', private.txt(v_net)), null,
        array(select distinct u from unnest(v_uses) u), array['salary_sheet:' || v_self::text]);
end $$;

-- no sheet reaches a role without view_salaries, whatever the page grant says (PERM-09)
create policy document_salary on public.document as restrictive for select to authenticated
    using (doc_type <> 'salary_sheet' or (select private.has_flag('view_salaries')));

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'salary_sheet' then 'payroll.salary_sheet'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'attendance' then return private.doc_attendance(ctx, d);$a$,
         $b$when 'salary_sheet' then return private.doc_salary_sheet(ctx, d);
        when 'attendance' then return private.doc_attendance(ctx, d);$b$),
        ('public.sf_pull_documents(bigint,integer)',
         $a$private.has_perm(private.doc_menu(t.doc_type), 'view')$a$,
         $b$private.has_perm(private.doc_menu(t.doc_type), 'view')
                   and (t.doc_type <> 'salary_sheet' or private.has_flag('view_salaries'))$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;

revoke all on function private.salary_terms(uuid, date), private.doc_salary_sheet(jsonb, jsonb)
    from public, anon, authenticated;
