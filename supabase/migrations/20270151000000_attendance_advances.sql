-- PY-09 to PY-13 (PRD v3 Part 11 §7.3, §7.5; FIN-44, FIN-66, FIN-71, PERM-17, F-43, PD-72, PD-73, PD-80): Attendance,
-- Advances and Loans, and their write-off, as documents. They travel by sf_save_document and sf_pull_documents, under
-- the same RLS as every entry. Keep in step with services/ops/attendance.py and services/ops/worker_advances.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('attendance.doc_no', false, false, null, true),
    ('attendance.date', false, false, null, true),
    ('attendance.status', false, false, null, true),
    ('attendance.created_by', false, false, null, true),
    ('attendance.employee_id', true, false, null, false),
    ('attendance.attendance_status', true, true, null, false),
    ('attendance.in_time', false, false, null, false),
    ('attendance.out_time', false, false, null, false),
    ('attendance.ot_hours', false, false, null, false),
    ('advance.doc_no', false, false, null, true),
    ('advance.date', false, false, null, true),
    ('advance.status', false, false, null, true),
    ('advance.created_by', false, false, null, true),
    ('advance.employee_id', true, false, null, false),
    ('advance.advance_type', true, true, null, false),
    ('advance.amount', true, false, null, false),
    ('advance.paid_from', true, false, null, false),
    ('advance.recovery_plan', true, true, null, false),
    ('advance.instalment', false, false, null, false),
    ('advance.notes', false, false, null, false),
    ('advance.recovered', false, false, null, false),
    ('advance.outstanding', false, false, null, false),
    ('advance_write_off.doc_no', false, false, null, true),
    ('advance_write_off.date', false, false, null, true),
    ('advance_write_off.status', false, false, null, true),
    ('advance_write_off.created_by', false, false, null, true),
    ('advance_write_off.advance_id', true, false, null, false),
    ('advance_write_off.write_off_reason', true, false, null, false),
    ('advance_write_off.advance_no', false, false, null, false),
    ('advance_write_off.employee_id', false, false, null, false),
    ('advance_write_off.amount', false, false, null, false),
    ('advance_write_off.expense_head', false, false, null, false);

insert into public.app_setting (key, value) values
    ('attendance_day_values', '{"Present": "1", "Absent": "0", "Leave": "0", "Half day": "0.5", "Holiday": "1"}');

alter function private.setting_ok(text, jsonb) rename to setting_ok_py09;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'attendance_day_values' then
        if v is null or jsonb_typeof(v) <> 'object' then
            return false;
        end if;
        return v ?& array['Present', 'Absent', 'Leave', 'Half day', 'Holiday']
           and (select count(*) = 5 and bool_and(private.setting_number_ok(x.value, 1, false)) from jsonb_each(v) x);
    end if;
    return private.setting_ok_py09(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

-- Attendance ------------------------------------------------------------------------------------------------------
create function private.doc_attendance(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_self  uuid := (ctx ->> 'source_id')::uuid;
    v_on    date := (ctx ->> 'date')::date;
    v_line  jsonb;
    v_lines jsonb := '[]';
    v_seen  text[] := '{}';
    v_hours numeric;
    v_time  text;
    v_row   jsonb;
    v_other text;
begin
    if exists (select 1 from public.document where id = v_self and doc_date <> v_on) then
        perform private.block('date', 'cannot change: cancel this day and enter the other');
    end if;
    select doc_no into v_other from public.document
     where doc_type = 'attendance' and status = 'active' and doc_date = v_on and id <> v_self;
    if found then
        perform private.block('date', 'this day is already entered as ' || v_other || ': edit that one');
    end if;
    for v_line in select value from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        if coalesce(v_line ->> 'employee_id', '') = '' then
            perform private.block('employee_id', 'required');
        end if;
        perform private.need_employee(v_line ->> 'employee_id', 'employee_id');
        if (v_line ->> 'employee_id') = any (v_seen) then
            perform private.block('employee_id', 'a worker is listed twice');
        end if;
        v_seen := v_seen || (v_line ->> 'employee_id');
        v_hours := private.num(v_line, 'ot_hours', 0, false);
        if v_hours > 24 then
            perform private.block('ot_hours', 'a day has 24 hours');
        end if;
        v_row := jsonb_build_object('employee_id', v_line ->> 'employee_id', 'attendance_status',
            private.one_of(v_line, 'attendance_status',
                           array['Present', 'Absent', 'Leave', 'Half day', 'Holiday'], 'Present'),
            'ot_hours', private.txt(v_hours));
        foreach v_time in array array['in_time', 'out_time'] loop
            if btrim(coalesce(v_line ->> v_time, '')) = '' then
                v_row := v_row || jsonb_build_object(v_time, '');
            elsif btrim(v_line ->> v_time) !~ '^([01]?[0-9]|2[0-3]):[0-5][0-9]$' then
                perform private.block(v_time, 'enter a time as HH:MM');
            else
                v_row := v_row || jsonb_build_object(v_time, lpad(btrim(v_line ->> v_time), 5, '0'));
            end if;
        end loop;
        v_lines := v_lines || v_row;
    end loop;
    if v_lines = '[]' then
        perform private.block('lines', 'mark at least one worker');
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'lines', v_lines), null, '{}', '{}');
end $$;

-- Advances and Loans ----------------------------------------------------------------------------------------------
-- F-43: advance less what payments recovered (data.recoveries, PD-72) and what was written off
create function private.advance_outstanding(p_id uuid) returns numeric
language sql stable security definer set search_path = '' as $$
    select a.amount
         - coalesce((select sum((r.value ->> 'amount')::numeric) from public.document d,
                            jsonb_array_elements(coalesce(d.data -> 'recoveries', '[]')) r
                      where d.status = 'active' and r.value ->> 'advance_id' = p_id::text), 0)
         - coalesce((select sum((w.data ->> 'amount')::numeric) from public.document w
                      where w.status = 'active' and w.doc_type = 'advance_write_off'
                        and w.data ->> 'advance_id' = p_id::text), 0)
      from (select (data ->> 'amount')::numeric as amount from public.document where id = p_id) a
$$;

create function private.doc_advance(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_type       text;
    v_plan       text;
    v_amount     numeric;
    v_instalment numeric;
    v_account    public.account;
begin
    if coalesce(d ->> 'employee_id', '') = '' then
        perform private.block('employee_id', 'required');
    end if;
    perform private.need_employee(d ->> 'employee_id', 'employee_id');
    v_type := private.one_of(d, 'advance_type', array['Advance', 'Loan'], 'Advance');
    v_amount := private.num(d, 'amount', null, true);
    select * into v_account from public.account where id = nullif(d ->> 'paid_from', '')::uuid;
    if not found or not v_account.active then
        perform private.block('paid_from', 'choose an active account');
    end if;
    v_plan := private.one_of(d, 'recovery_plan', array['full', 'instalment', 'manual'],
                             case v_type when 'Advance' then 'full' else 'instalment' end);
    if v_plan = 'instalment' then
        v_instalment := private.num(d, 'instalment', null, true);
    end if;
    perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'advance', 'account_id', v_account.id,
        'money_in', 0, 'money_out', v_amount));
    perform private.post_worker(ctx, 1, jsonb_build_object('employee_id', d ->> 'employee_id',
        'source_type', 'advance', 'kind', lower(v_type), 'amount', -v_amount));
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'employee_id', d ->> 'employee_id',
        'advance_type', v_type, 'amount', private.txt(v_amount), 'paid_from', v_account.id, 'recovery_plan', v_plan,
        'instalment', case when v_instalment is not null then private.txt(v_instalment) end,
        'notes', btrim(coalesce(d ->> 'notes', ''))), null, '{}', array['advance:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_advance_write_off(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_advance public.document;
    v_reason  text := btrim(coalesce(d ->> 'write_off_reason', ''));
    v_left    numeric;
    v_head    record;
begin
    if private.current_app_role() <> 'owner' then
        perform private.block('PERM', 'only the Owner writes off an advance');
    end if;
    select * into v_advance from public.document where id = nullif(d ->> 'advance_id', '')::uuid;
    if not found or v_advance.doc_type <> 'advance' or v_advance.status <> 'active' then
        perform private.block('advance_id', 'choose a posted advance');
    end if;
    if exists (select 1 from public.document where id = (ctx ->> 'source_id')::uuid
               and data ->> 'advance_id' <> v_advance.id::text) then
        perform private.block('advance_id', 'cannot change: cancel this write-off and make another');
    end if;
    if (ctx ->> 'date')::date < v_advance.doc_date then
        perform private.block('date', 'cannot be before the advance');
    end if;
    v_left := private.advance_outstanding(v_advance.id);
    if v_left <= 0 then
        perform private.block('advance_id', 'nothing is outstanding on this advance');
    end if;
    if v_reason = '' then
        perform private.block('write_off_reason', 'required');
    end if;
    select id, name into v_head from public.expense_head
     where id = '5f000009-0000-4000-8000-000000000002' or name = 'Bad debts – workers'
     order by id <> '5f000009-0000-4000-8000-000000000002' limit 1;
    if not found then
        perform private.block('expense_head', 'the expense head Bad debts – workers is missing');
    end if;
    perform private.post_worker(ctx, 1, jsonb_build_object('employee_id', v_advance.data ->> 'employee_id',
        'source_type', 'advance_write_off', 'kind', 'write_off', 'amount', v_left));
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'advance_id', v_advance.id,
        'advance_no', v_advance.doc_no, 'employee_id', v_advance.data ->> 'employee_id',
        'amount', private.txt(v_left), 'write_off_reason', v_reason, 'expense_head_id', v_head.id,
        'expense_head', v_head.name), null, array['advance:' || v_advance.id::text], '{}');
end $$;

-- Owner approval above the Settings amount (PERM-17, PD-73)
create or replace function private.approval_kind(p_type text, d jsonb, p_party uuid) returns text
language sql stable set search_path = '' as $$
    select case p_type when 'advance' then private.large_advance((d ->> 'amount')::numeric) end
$$;

create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_beams' then 'job_work'
        when 'waste_sale' then 'legacy_waste_sale'
        when 'earning_adjustment' then 'contract_pay'
        when 'attendance' then 'attendance_register'
    end
$$;

-- two small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'attendance' then 'payroll.attendance'
        when 'advance' then 'payroll.advances'
        when 'advance_write_off' then 'payroll.advances'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'bora_entry' then return private.doc_bora_entry(ctx, d);$a$,
         $b$when 'attendance' then return private.doc_attendance(ctx, d);
        when 'advance' then return private.doc_advance(ctx, d);
        when 'advance_write_off' then return private.doc_advance_write_off(ctx, d);
        when 'bora_entry' then return private.doc_bora_entry(ctx, d);$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;

revoke all on function private.doc_attendance(jsonb, jsonb), private.advance_outstanding(uuid),
    private.doc_advance(jsonb, jsonb), private.doc_advance_write_off(jsonb, jsonb)
    from public, anon, authenticated;
