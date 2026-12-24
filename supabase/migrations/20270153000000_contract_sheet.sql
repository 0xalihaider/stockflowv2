-- PY-18, PY-19 (PRD v3 Part 11 §7.7; FIN-68, FIN-70, FIN-72, PD-72, CC-59, CC-60, PERM-09): the Contract Pay
-- Sheet as a document. It travels by sf_save_document and sf_pull_documents; unposting is its cancel. Keep in step
-- with services/ops/contract_sheet.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('contract_sheet.doc_no', false, false, null, true),
    ('contract_sheet.date', false, false, null, true),
    ('contract_sheet.status', false, false, null, true),
    ('contract_sheet.created_by', false, false, null, true),
    ('contract_sheet.period_from', true, false, null, false),
    ('contract_sheet.period_to', true, false, null, false),
    ('contract_sheet.employee_id', true, false, null, false),
    ('contract_sheet.detail', false, false, null, false),
    ('contract_sheet.deduction_reason', false, false, null, false),
    ('contract_sheet.earnings', false, false, 'view_salaries', false),
    ('contract_sheet.adjustments', false, false, 'view_salaries', false),
    ('contract_sheet.earlier', false, false, 'view_salaries', false),
    ('contract_sheet.advance_outstanding', false, false, 'view_salaries', false),
    ('contract_sheet.advance_deduction', false, false, 'view_salaries', false),
    ('contract_sheet.other_deduction', false, false, 'view_salaries', false),
    ('contract_sheet.net', false, false, 'view_salaries', false),
    ('contract_sheet.pay_now', false, false, 'view_salaries', false),
    ('contract_sheet.carry', false, false, 'view_salaries', false),
    ('contract_sheet.total_earnings', false, false, 'view_salaries', false),
    ('contract_sheet.total_net', false, false, 'view_salaries', false),
    ('contract_sheet.total_pay_now', false, false, 'view_salaries', false);

-- the sheet and row tables: posted sheets only
create view private.contract_sheet as
select id, doc_no, doc_date, (data ->> 'period_from')::date as period_from, (data ->> 'period_to')::date as period_to,
       (data ->> 'total_earnings')::numeric as total_earnings, (data ->> 'total_net')::numeric as total_net,
       (data ->> 'total_pay_now')::numeric as total_pay_now
  from public.document where doc_type = 'contract_sheet' and status = 'active';

create view private.contract_sheet_row as
select d.id as sheet_id, d.doc_no, (d.data ->> 'period_from')::date as period_from,
       (d.data ->> 'period_to')::date as period_to, (l.value ->> 'employee_id')::uuid as employee_id,
       l.value ->> 'detail' as detail, (l.value ->> 'earnings')::numeric as earnings,
       (l.value ->> 'adjustments')::numeric as adjustments, (l.value ->> 'earlier')::numeric as earlier,
       (l.value ->> 'advance_outstanding')::numeric as advance_outstanding,
       (l.value ->> 'advance_deduction')::numeric as advance_deduction,
       (l.value ->> 'other_deduction')::numeric as other_deduction, (l.value ->> 'net')::numeric as net,
       (l.value ->> 'pay_now')::numeric as pay_now, (l.value ->> 'carry')::numeric as carry
  from public.document d, jsonb_array_elements(d.data -> 'lines') l
 where d.doc_type = 'contract_sheet' and d.status = 'active';

-- earnings and adjustments of the period, and everything unpaid up to its end before any advance is taken off
create function private.contract_unpaid(p_emp uuid, p_from date, p_to date, out earned numeric, out adjusted numeric,
                                        out unpaid numeric)
language sql stable security definer set search_path = '' as $$
    select coalesce(sum(w.amount) filter (where w.kind = 'earned' and w.entry_date between p_from and p_to), 0),
           coalesce(sum(w.amount) filter (where w.kind = 'adjustment' and w.entry_date between p_from and p_to), 0),
           coalesce(sum(w.amount) filter (where w.entry_date <= p_to or w.kind not in ('earned', 'adjustment')), 0)
         + coalesce((select sum(o.left_over)
                       from (select private.advance_outstanding(a.id) as left_over from public.document a
                              where a.doc_type = 'advance' and a.status = 'active'
                                and a.data ->> 'employee_id' = p_emp::text) o
                      where o.left_over > 0), 0)
      from public.worker_line w where w.employee_id = p_emp
$$;

create function private.on_contract(p_emp uuid, p_from date, p_to date) returns boolean
language sql stable security definer set search_path = '' as $$
    select exists (select 1 from private.contract_worker(p_emp, p_to))
        or exists (select 1 from public.worker_line where employee_id = p_emp
                      and source_type in ('doffing', 'beam_loading', 'production')
                      and entry_date between p_from and p_to)
$$;

-- meters by quality and grade, beams fitted and days worked in the period
create function private.contract_detail(p_emp uuid, p_from date, p_to date) returns text
language sql stable security definer set search_path = '' as $$
    with paying as (
        select source_type, source_id from public.worker_line where employee_id = p_emp
         group by source_type, source_id having sum(amount) <> 0
    ), entries as (
        select d.id, d.doc_type, d.doc_date, d.data from public.document d
          join paying p on p.source_id = d.id and p.source_type = d.doc_type
         where d.status = 'active' and d.doc_date between p_from and p_to
    ), woven as (
        select coalesce(q.quality_name, '') as quality, coalesce(e.data ->> 'grade', '') as grade,
               sum(round((e.data ->> 'meters')::numeric * (x.value ->> 'pct')::numeric / 100, 6)) as meters
          from entries e
         cross join lateral jsonb_array_elements(coalesce(e.data -> 'shares', '[]')) x
          left join public.quality q on q.id = nullif(e.data ->> 'quality_id', '')::uuid
         where e.doc_type = 'doffing' and x.value ->> 'employee_id' = p_emp::text
         group by 1, 2
    )
    select concat_ws(' · ',
        (select string_agg(concat_ws(' ', nullif(quality, ''), nullif(grade, ''), private.txt(meters) || ' m'), ' · '
                           order by quality collate "C", grade collate "C") from woven),
        (select 'beams: ' || count(*) from entries where doc_type = 'beam_loading' having count(*) > 0),
        (select 'days: ' || count(distinct doc_date) from entries where doc_type = 'production' having count(*) > 0))
$$;

create function private.doc_contract_sheet(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_self     uuid := (ctx ->> 'source_id')::uuid;
    v_on       date := (ctx ->> 'date')::date;
    v_from     date := coalesce(nullif(d ->> 'period_from', ''), ctx ->> 'date')::date;
    v_to       date := coalesce(nullif(d ->> 'period_to', ''), ctx ->> 'date')::date;
    v_given    jsonb := d -> 'lines';
    v_line     jsonb;
    v_lines    jsonb := '[]';
    v_taken    jsonb := '[]';
    v_uses     text[] := '{}';
    v_seen     text[] := '{}';
    v_emp      public.employee;
    v_sum      record;
    v_adv      record;
    v_other_no text;
    v_other    numeric;
    v_reason   text;
    v_owed     numeric;
    v_planned  numeric;
    v_deduct   numeric;
    v_left     numeric;
    v_part     numeric;
    v_net      numeric;
    v_pay      numeric;
    v_earnings numeric := 0;
    v_nets     numeric := 0;
    v_pays     numeric := 0;
    n          integer := 0;
begin
    if not private.has_flag('view_salaries') then
        perform private.block('PERM', 'your role does not see salaries');
    end if;
    if v_from > v_to then
        perform private.block('period_from', 'is after the period end');
    end if;
    if v_to > v_on then
        perform private.block('period_to', 'cannot be after the sheet date');
    end if;
    if exists (select 1 from public.month_lock where locked and month = date_trunc('month', v_on)::date) then
        perform private.block('date', 'the month is locked');
    end if;
    if v_given is null then
        select coalesce(jsonb_agg(jsonb_build_object('employee_id', e.id) order by e.name, e.employee_code), '[]')
          into v_given from public.employee e
         where e.active and private.on_contract(e.id, v_from, v_to)
           and (private.contract_unpaid(e.id, v_from, v_to)).unpaid > 0
           and not exists (select 1 from private.contract_sheet_row r
                            where r.employee_id = e.id and r.sheet_id <> v_self
                              and r.period_from <= v_to and r.period_to >= v_from);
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
        if not private.on_contract(v_emp.id, v_from, v_to) then
            perform private.block('employee_id', v_emp.name || ' is not on contract in this period');
        end if;
        select doc_no into v_other_no from private.contract_sheet_row
         where employee_id = v_emp.id and sheet_id <> v_self and period_from <= v_to and period_to >= v_from
         order by doc_no limit 1;
        if found then
            perform private.block('employee_id',
                                  v_emp.name || ' is already on ' || v_other_no || ' for some of these days');
        end if;
        select * into v_sum from private.contract_unpaid(v_emp.id, v_from, v_to);
        if v_sum.unpaid <= 0 then
            perform private.block('employee_id', v_emp.name || ' has nothing unpaid');
        end if;
        v_other := private.num(v_line, 'other_deduction', 0, false);
        v_reason := btrim(coalesce(v_line ->> 'deduction_reason', ''));
        if v_other > 0 and v_reason = '' then
            perform private.block('deduction_reason', v_emp.name || ': say why it is deducted');
        end if;
        if v_other > v_sum.unpaid then
            perform private.block('other_deduction', v_emp.name || ': not above what is unpaid');
        end if;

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
        v_deduct := private.num(v_line, 'advance_deduction', least(v_planned, v_sum.unpaid - v_other), false);
        if v_deduct > least(v_owed, v_sum.unpaid - v_other) then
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

        v_net := v_sum.unpaid - v_deduct - v_other;
        v_pay := private.num(v_line, 'pay_now', v_net, false);
        if v_pay > v_net then
            perform private.block('pay_now', v_emp.name || ': not above the net payable');
        end if;
        -- the minimum wage check is a warning only: the app gives it

        v_lines := v_lines || jsonb_build_object('employee_id', v_emp.id,
            'detail', private.contract_detail(v_emp.id, v_from, v_to), 'earnings', private.txt(v_sum.earned),
            'adjustments', private.txt(v_sum.adjusted),
            'earlier', private.txt(v_sum.unpaid - v_sum.earned - v_sum.adjusted),
            'advance_outstanding', private.txt(v_owed), 'advance_deduction', private.txt(v_deduct),
            'other_deduction', private.txt(v_other), 'deduction_reason', v_reason, 'net', private.txt(v_net),
            'pay_now', private.txt(v_pay), 'carry', private.txt(v_net - v_pay));
        v_earnings := v_earnings + v_sum.earned;
        v_nets := v_nets + v_net;
        v_pays := v_pays + v_pay;
        if v_other > 0 then
            n := n + 1;
            perform private.post_worker(ctx, n, jsonb_build_object('employee_id', v_emp.id,
                'source_type', 'contract_sheet', 'kind', 'deduction', 'amount', -v_other));
        end if;
    end loop;
    if v_lines = '[]'::jsonb then
        perform private.block('lines', 'no contract worker has anything unpaid');
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'period_from', v_from::text,
        'period_to', v_to::text, 'lines', v_lines, 'recoveries', v_taken,
        'total_earnings', private.txt(v_earnings), 'total_net', private.txt(v_nets),
        'total_pay_now', private.txt(v_pays)), null,
        array(select distinct u from unnest(v_uses) u), array['contract_sheet:' || v_self::text]);
end $$;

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
        when 'contract_sheet' then 'contract_pay'
    end
$$;

-- no sheet reaches a role without view_salaries, whatever the page grant says (PERM-09)
create policy document_contract_sheet on public.document as restrictive for select to authenticated
    using (doc_type <> 'contract_sheet' or (select private.has_flag('view_salaries')));

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'contract_sheet' then 'payroll.contract_sheet'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'attendance' then return private.doc_attendance(ctx, d);$a$,
         $b$when 'contract_sheet' then return private.doc_contract_sheet(ctx, d);
        when 'attendance' then return private.doc_attendance(ctx, d);$b$),
        ('public.sf_pull_documents(bigint,integer)',
         $a$private.has_perm(private.doc_menu(t.doc_type), 'view')$a$,
         $b$private.has_perm(private.doc_menu(t.doc_type), 'view')
                   and (t.doc_type <> 'contract_sheet' or private.has_flag('view_salaries'))$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;

revoke all on function private.contract_unpaid(uuid, date, date), private.on_contract(uuid, date, date),
    private.contract_detail(uuid, date, date), private.doc_contract_sheet(jsonb, jsonb)
    from public, anon, authenticated;
