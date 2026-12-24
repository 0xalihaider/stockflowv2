-- PY-05 to PY-08 (PRD v3 Part 6 §2.8, Part 11 §7.4; FIN-62 to FIN-64, F-38 to F-40, PD-46; CC-13, CC-15, CC-17,
-- CC-20, CC-54, CC-55): contract earnings at Doffing, Beam Loading and per day, and Earning Adjustments. The server
-- works them out itself: a Manager's PC has no pay type and no Rate Card.
-- Keep in step with services/ops/earnings.py.

alter table public.worker_line
    add column quantity numeric check (quantity >= 0 and quantity < 'Infinity'),
    add column rate numeric check (rate >= 0 and rate < 'Infinity');

create or replace function public.sf_pull_worker_lines(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('amount', t.amount::text, 'quantity', t.quantity::text,
        'rate', t.rate::text) from public.worker_line t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;

insert into public.field_def (key, required, has_default, flag, system) values
    ('doffing.split_method', false, false, null, false),
    ('doffing.shares', false, false, null, false),
    ('doffing.split_text', false, false, null, false),
    ('doffing.split_reason', false, false, null, false),
    ('doffing.employee_id', false, false, null, false),
    ('doffing.pct', false, false, null, false),
    ('earning_adjustment.doc_no', false, false, null, true),
    ('earning_adjustment.date', false, false, null, true),
    ('earning_adjustment.status', false, false, null, true),
    ('earning_adjustment.created_by', false, false, null, true),
    ('earning_adjustment.employee_id', true, false, null, false),
    ('earning_adjustment.amount', true, false, null, false),
    ('earning_adjustment.adjust_reason', true, false, null, false),
    ('earning_adjustment.linked_id', false, false, null, false),
    ('earning_adjustment.notes', false, false, null, false),
    ('worker_earning.entry_date', false, false, null, false),
    ('worker_earning.employee_id', false, false, null, false),
    ('worker_earning.source', false, false, null, false),
    ('worker_earning.quality_id', false, false, null, false),
    ('worker_earning.grade', false, false, null, false),
    ('worker_earning.quantity', false, false, 'view_salaries', false),
    ('worker_earning.rate', false, false, 'view_salaries', false),
    ('worker_earning.amount', false, false, 'view_salaries', false);

-- working out -----------------------------------------------------------------------------------------------------
-- no row for a salary worker
create function private.contract_worker(p_id uuid, p_on date, out name text, out job text, out basis text)
returns setof record language sql stable security definer set search_path = '' as $$
    select e.name, e.job, coalesce(p.contract_basis, case when t.pay_type = 'Daily' then 'day' end)
      from public.employee e
      left join public.employee_pay p on p.id = e.id
     cross join lateral (select coalesce(
            (select h.value ->> 'pay_type'
               from jsonb_array_elements(coalesce(p.pay_history, '[]')) with ordinality h(value, n)
              where coalesce(h.value ->> 'from', '') = '' or (h.value ->> 'from')::date <= p_on
              order by h.n desc limit 1), e.pay_type) as pay_type) t
     where e.id = p_id and t.pay_type not in ('Salary', 'Monthly salary')
$$;

-- the Personal Rate Override, else the most specific Rate Card row valid on the date (FIN-65, CC-54)
create function private.worker_rate(p_id uuid, p_job text, p_basis text, p_on date, p_quality uuid, p_grade text,
                                    p_loom_type text) returns numeric
language sql stable security definer set search_path = '' as $$
    select coalesce(
        (select p.rate_override from public.employee_pay p
          where p.id = p_id and coalesce(p.contract_basis, p_basis) = p_basis),
        (select r.rate from public.rate_card r
          where r.active and r.job = p_job and r.basis = p_basis and r.effective_from <= p_on
            and coalesce(r.effective_to, p_on) >= p_on
            and (r.quality_id is null or r.quality_id = p_quality)
            and (r.grade is null or r.grade = p_grade)
            and (r.loom_type is null or r.loom_type = p_loom_type)
          order by (r.quality_id is not null)::int * 4 + (r.grade is not null)::int * 2
                   + (r.loom_type is not null)::int desc, r.effective_from desc limit 1))
$$;

create function private.no_rate(p_field text, p_name text, p_job text, p_on date, p_quality uuid, p_grade text)
returns void language plpgsql security definer set search_path = '' as $$
begin
    perform private.block(p_field, 'no rate for ' || p_name || ' (' || p_job || ')'
        || coalesce(', ' || (select quality_name from public.quality where id = p_quality), '')
        || coalesce(', grade ' || p_grade, '') || ' on ' || to_char(p_on, 'DD-MM-YYYY')
        || ': add a rate in Contract Rate Card'
        || case when p_field = 'shares' then ' or give the worker a 0 share with a reason' else '' end);
end $$;

-- one day's pay for a day-rate worker, once however many entries name them that day
create function private.day_earnings(p_worker uuid, p_on date, p_entry uuid, p_quality uuid, p_loom_type text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    v_who  record;
    v_rate numeric;
begin
    select * into v_who from private.contract_worker(p_worker, p_on);
    if not found or v_who.basis is distinct from 'day' or exists (
        select 1 from public.worker_line w
         where w.employee_id = p_worker and w.entry_date = p_on and w.source_type = 'production'
           and w.source_id <> p_entry group by w.source_id having sum(w.amount) <> 0) then
        return '[]';
    end if;
    v_rate := private.worker_rate(p_worker, v_who.job, 'day', p_on, p_quality, null, p_loom_type);
    if v_rate is null then
        perform private.no_rate('weaver_id', v_who.name, v_who.job, p_on, p_quality, null);
    end if;
    return jsonb_build_array(jsonb_build_object('employee_id', p_worker, 'amount', v_rate, 'quantity', 1,
        'rate', v_rate));
end $$;

-- writing ---------------------------------------------------------------------------------------------------------
-- make the entry's earnings come to p_wanted; returns the last line number used (earnings.settle)
create function private.settle_earnings(ctx jsonb, p_number integer, p_type text, p_source uuid, p_no text,
                                        p_wanted jsonb) returns integer
language plpgsql security definer set search_path = '' as $$
declare
    v_day date := (ctx ->> 'date')::date;
    v_n   integer := p_number;
    r     record;
begin
    for r in
        with posted as (
            select employee_id, entry_date, sum(amount) as amount from public.worker_line
             where source_id = p_source and source_type in ('doffing', 'beam_loading', 'production')
             group by employee_id, entry_date
        ), wanted as (
            select (x.value ->> 'employee_id')::uuid as employee_id, v_day as entry_date,
                   (x.value ->> 'amount')::numeric as amount, (x.value ->> 'quantity')::numeric as quantity,
                   (x.value ->> 'rate')::numeric as rate
              from jsonb_array_elements(p_wanted) x
        )
        select employee_id, entry_date, coalesce(w.amount, 0) - coalesce(p.amount, 0) as delta, w.quantity, w.rate,
               employee_id in (select q.employee_id from posted q) as earned
          from posted p
          full join wanted w using (employee_id, entry_date)
         order by employee_id::text collate "C", entry_date
    loop
        continue when r.delta = 0;
        v_n := v_n + 1;
        insert into public.worker_line
        select * from jsonb_populate_record(null::public.worker_line,
            private.line_row(ctx, 'worker_line', v_n) || jsonb_build_object(
                'source_id', p_source, 'source_no', p_no, 'source_type', p_type, 'entry_date', r.entry_date,
                'employee_id', r.employee_id,
                'kind', case when not r.earned and r.delta > 0 then 'earned' else 'adjustment' end,
                'amount', r.delta,
                'quantity', case when not r.earned and r.delta > 0 then r.quantity end,
                'rate', case when not r.earned and r.delta > 0 then r.rate end));
    end loop;
    return v_n;
end $$;

-- the entry that carried a day's pay is gone: another entry of that worker and date earns it instead
create function private.cover_day(ctx jsonb, p_number integer, p_worker uuid, p_on date, p_skip uuid)
returns integer language plpgsql security definer set search_path = '' as $$
declare
    v_row public.document;
begin
    if p_worker is null then
        return p_number;
    end if;
    select * into v_row from public.document
     where doc_type = 'production' and status = 'active' and id <> p_skip and doc_date = p_on
       and data ->> 'weaver_id' = p_worker::text order by id limit 1;
    if not found then
        return p_number;
    end if;
    return private.settle_earnings(ctx || jsonb_build_object('date', p_on), p_number, 'production', v_row.id,
        v_row.doc_no, private.day_earnings(p_worker, p_on, v_row.id, (v_row.data ->> 'quality_id')::uuid,
            (select loom_type from public.loom where id = (v_row.data ->> 'loom_id')::uuid)));
end $$;

-- after the books are reversed: take back what the cancelled entry earned
create function private.cancel_earnings(ctx jsonb, p_type text, p_old jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_id uuid := (ctx ->> 'source_id')::uuid;
    v_n  integer;
begin
    if p_type not in ('doffing', 'beam_loading', 'production') then
        return;
    end if;
    v_n := private.settle_earnings(ctx, 0, p_type, v_id, ctx ->> 'source_no', '[]');
    if p_type = 'production' and private.feature_on('contract_pay') then
        perform private.cover_day(ctx, v_n, (p_old ->> 'weaver_id')::uuid, (ctx ->> 'date')::date, v_id);
    end if;
end $$;

-- the three entries that earn --------------------------------------------------------------------------------------
alter function private.doc_beam_loading(jsonb, jsonb) rename to doc_beam_loading_base;
create function private.doc_beam_loading(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_out     jsonb := private.doc_beam_loading_base(ctx, d);
    v_on      date := (ctx ->> 'date')::date;
    v_fitter  uuid := nullif(d ->> 'fitter_id', '')::uuid;
    v_quality uuid;
    v_loom    text;
    v_who     record;
    v_rate    numeric;
    v_wanted  jsonb := '[]';
begin
    if not private.feature_on('contract_pay') then
        return v_out;
    end if;
    select quality_id into v_quality from private.beam where id = (d ->> 'beam_id')::uuid;
    select loom_type into v_loom from public.loom where id = (d ->> 'loom_id')::uuid;
    select * into v_who from private.contract_worker(v_fitter, v_on);
    if found and coalesce(v_who.basis, 'beam') = 'beam' then
        v_rate := private.worker_rate(v_fitter, v_who.job, 'beam', v_on, v_quality, null, v_loom);
        if v_rate is null and v_who.basis = 'beam' then
            perform private.no_rate('fitter_id', v_who.name, v_who.job, v_on, v_quality, null);
        end if;
        if v_rate is not null then
            v_wanted := jsonb_build_array(jsonb_build_object('employee_id', v_fitter, 'amount', v_rate,
                'quantity', 1, 'rate', v_rate));
        end if;
    end if;
    perform private.settle_earnings(ctx, 0, 'beam_loading', (ctx ->> 'source_id')::uuid, ctx ->> 'source_no',
                                    v_wanted);
    return v_out;
end $$;

alter function private.doc_production(jsonb, jsonb) rename to doc_production_base;
create function private.doc_production(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_out    jsonb := private.doc_production_base(ctx, d);
    v_data   jsonb := v_out -> 'data';
    v_on     date := (ctx ->> 'date')::date;
    v_self   uuid := (ctx ->> 'source_id')::uuid;
    v_weaver uuid := nullif(v_out -> 'data' ->> 'weaver_id', '')::uuid;
    v_old    jsonb;
    v_n      integer;
begin
    if not private.feature_on('contract_pay') then
        return v_out;
    end if;
    select data into v_old from public.document where id = v_self;  -- the version being replaced
    v_n := private.settle_earnings(ctx, 0, 'production', v_self, ctx ->> 'source_no',
        private.day_earnings(v_weaver, v_on, v_self, (v_data ->> 'quality_id')::uuid,
            (select loom_type from public.loom where id = (v_data ->> 'loom_id')::uuid)));
    if v_old is not null
       and ((v_old ->> 'weaver_id')::uuid, (v_old ->> 'date')::date) is distinct from (v_weaver, v_on) then
        perform private.cover_day(ctx, v_n, (v_old ->> 'weaver_id')::uuid, (v_old ->> 'date')::date, v_self);
    end if;
    return v_out;
end $$;

alter function private.doc_doffing(jsonb, jsonb) rename to doc_doffing_base;
create function private.doc_doffing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_out     jsonb := private.doc_doffing_base(ctx, d);
    v_data    jsonb := v_out -> 'data';
    v_on      date := (ctx ->> 'date')::date;
    v_self    uuid := (ctx ->> 'source_id')::uuid;
    v_loads   text[] := array_remove(array[v_out -> 'data' ->> 'load_id', v_out -> 'data' ->> 'prev_load_id'], null);
    v_method  text := coalesce(nullif(d ->> 'split_method', ''), private.setting('earning_split_method'));
    v_loom    public.loom;
    v_by      jsonb;
    v_load    text;
    v_defaults text[] := '{}';
    v_woven   jsonb := '{}';
    v_weights jsonb := '{}';
    v_used    text[] := '{}';
    v_taken   text[];
    v_same    text[];
    v_last    date;
    v_row     record;
    v_line    jsonb;
    v_total   numeric;
    v_pct     numeric;
    v_left    numeric := 100;
    v_shares  jsonb := '[]';
    v_text    text;
    v_reason  text := '';
    v_who     record;
    v_rate    numeric;
    v_meters  numeric := (v_out -> 'data' ->> 'meters')::numeric;
    v_quality uuid := (v_out -> 'data' ->> 'quality_id')::uuid;
    v_grade   text := v_out -> 'data' ->> 'grade';
    v_wanted  jsonb := '[]';
begin
    if v_method not in ('shift_meters', 'equal', 'manual') then
        perform private.block('split_method', 'must be one of shift_meters, equal, manual');
    end if;
    select * into v_loom from public.loom where id = (v_data ->> 'loom_id')::uuid;
    foreach v_load in array v_loads loop
        select data -> 'weavers' into v_by from public.document where id = v_load::uuid;
        if jsonb_typeof(v_by) is distinct from 'object' or v_by = '{}' then
            v_by := coalesce(v_loom.weavers, case when v_loom.default_weaver_id is not null
                then jsonb_build_object('', jsonb_build_array(v_loom.default_weaver_id)) else '{}' end);
        end if;
        v_defaults := v_defaults || array(select w.value from jsonb_each(v_by) s,
                                                 jsonb_array_elements_text(s.value) w);
    end loop;
    v_defaults := array(select distinct x from unnest(v_defaults) x);

    if private.feature_on('daily_production') then
        -- since the last doff; thans cut at the same stop share the same rows
        select max(doc_date) into v_last from public.document
         where doc_type = 'doffing' and status = 'active' and id <> v_self and doc_date <= v_on
           and (data ->> 'load_id' = any (v_loads) or data ->> 'prev_load_id' = any (v_loads));
        v_taken := array(select r.value from public.document t,
                jsonb_array_elements_text(coalesce(t.data -> 'split_rows', '[]')) r
            where t.doc_type = 'doffing' and t.status = 'active' and t.id <> v_self and t.doc_date <= v_on
              and (t.data ->> 'load_id' = any (v_loads) or t.data ->> 'prev_load_id' = any (v_loads)));
        v_used := array(select id::text from public.document
            where doc_type = 'production' and status = 'active' and data ->> 'load_id' = any (v_loads)
              and doc_date >= coalesce(v_last, '-infinity') and doc_date <= v_on
              and not (id::text = any (v_taken)) order by id);
        if v_used = '{}' and v_last = v_on then
            select array(select jsonb_array_elements_text(coalesce(t.data -> 'split_rows', '[]'))) into v_same
              from public.document t
             where t.doc_type = 'doffing' and t.status = 'active' and t.id <> v_self and t.doc_date = v_on
               and (t.data ->> 'load_id' = any (v_loads) or t.data ->> 'prev_load_id' = any (v_loads))
             order by t.id desc limit 1;
            v_used := array(select id::text from public.document
                where doc_type = 'production' and status = 'active' and data ->> 'load_id' = any (v_loads)
                  and doc_date = v_on and id::text = any (v_same) order by id);
        end if;
        for v_row in select data ->> 'weaver_id' as weaver, sum((data ->> 'meters')::numeric) as meters
                       from public.document where id::text = any (v_used) and data ->> 'weaver_id' is not null
                      group by 1 having sum((data ->> 'meters')::numeric) > 0 loop
            v_woven := v_woven || jsonb_build_object(v_row.weaver, v_row.meters);
        end loop;
    end if;

    if v_method = 'manual' then
        for v_line in select value from jsonb_array_elements(coalesce(d -> 'shares', '[]')) loop
            if coalesce(v_line ->> 'employee_id', '') = '' then
                perform private.block('shares', 'required');
            end if;
            perform private.need_employee(v_line ->> 'employee_id', 'shares');
            if v_weights ? (v_line ->> 'employee_id') then
                perform private.block('shares', 'a worker is listed twice');
            end if;
            v_pct := round(coalesce(nullif(v_line ->> 'pct', '')::numeric, 0), 6);
            if not (v_pct >= 0 and v_pct <= 100) then
                perform private.block('shares', 'a share is from 0 to 100');
            end if;
            v_weights := v_weights || jsonb_build_object(v_line ->> 'employee_id', v_pct);
        end loop;
        select coalesce(sum(value::numeric), 0) into v_total from jsonb_each_text(v_weights);
        if v_total <> 100 then
            perform private.block('shares', 'the shares add up to ' || private.txt(v_total) || '%, not 100%');
        end if;
        v_reason := btrim(coalesce(d ->> 'split_reason', ''));
        if v_reason = '' and exists (select 1 from jsonb_each_text(v_weights) where value::numeric = 0) then
            perform private.block('split_reason', 'say why a worker''s share is 0');
        end if;
    else
        if v_method = 'shift_meters' and v_woven <> '{}' then
            v_weights := v_woven;
        else
            select coalesce(jsonb_object_agg(x, 1), '{}') into v_weights from unnest(
                case when v_woven <> '{}' then array(select jsonb_object_keys(v_woven)) else v_defaults end) x;
        end if;
        select coalesce(sum(value::numeric), 0) into v_total from jsonb_each_text(v_weights);
    end if;

    for v_row in select key, value::numeric as w, row_number() over (order by key collate "C") as n,
                        count(*) over () as total from jsonb_each_text(v_weights) order by key collate "C" loop
        v_pct := case when v_row.n = v_row.total then v_left else round(v_row.w * 100 / v_total, 6) end;
        v_left := v_left - v_pct;
        v_shares := v_shares || jsonb_build_object('employee_id', v_row.key, 'pct', private.txt(v_pct));
    end loop;
    select coalesce(string_agg(coalesce(e.name, '?') || ' ' || trim_scale(round((s.value ->> 'pct')::numeric, 2))
               || '%', ' · ' order by s.n), '') into v_text
      from jsonb_array_elements(v_shares) with ordinality s(value, n)
      left join public.employee e on e.id = (s.value ->> 'employee_id')::uuid;

    if private.feature_on('contract_pay') then
        for v_row in select key, value::numeric as w from jsonb_each_text(v_weights) order by key collate "C" loop
            select * into v_who from private.contract_worker(v_row.key::uuid, v_on);
            continue when not found or coalesce(v_who.basis, 'meter') <> 'meter' or v_row.w = 0;
            v_rate := private.worker_rate(v_row.key::uuid, v_who.job, 'meter', v_on, v_quality, v_grade,
                                          v_loom.loom_type);
            if v_rate is null then
                perform private.no_rate('shares', v_who.name, v_who.job, v_on, v_quality, v_grade);
            end if;
            v_wanted := v_wanted || jsonb_build_object('employee_id', v_row.key,
                'amount', round(v_meters * v_row.w * v_rate / v_total, 6),
                'quantity', round(v_meters * v_row.w / v_total, 6), 'rate', v_rate);
        end loop;
        perform private.settle_earnings(ctx, 0, 'doffing', v_self, ctx ->> 'source_no', v_wanted);
    end if;

    return jsonb_set(v_out, '{data}', v_data || jsonb_build_object('split_method', v_method, 'shares', v_shares,
        'split_text', v_text, 'split_reason', v_reason, 'split_rows', to_jsonb(v_used)));
end $$;

-- Earning Adjustment (FIN-64, PERM-19) ----------------------------------------------------------------------------
create function private.doc_earning_adjustment(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_amount numeric;
    v_reason text := btrim(coalesce(d ->> 'adjust_reason', ''));
    v_linked uuid := nullif(d ->> 'linked_id', '')::uuid;
begin
    if private.current_app_role() not in ('owner', 'accountant') then
        perform private.block('PERM', 'only the Owner or an Accountant adjusts earnings');
    end if;
    if coalesce(d ->> 'employee_id', '') = '' then
        perform private.block('employee_id', 'required');
    end if;
    perform private.need_employee(d ->> 'employee_id', 'employee_id');
    if coalesce(d ->> 'amount', '') = '' then
        perform private.block('amount', 'required');
    end if;
    v_amount := round((d ->> 'amount')::numeric, 6);
    if v_amount = 0 then
        perform private.block('amount', 'not nothing: + pays the worker more, − takes back');
    end if;
    if v_reason = '' then
        perform private.block('adjust_reason', 'required');
    end if;
    if v_linked is not null and not exists (select 1 from public.document where id = v_linked) then
        perform private.block('linked_id', 'not found');
    end if;
    perform private.post_worker(ctx, 1, jsonb_build_object('employee_id', d ->> 'employee_id',
        'source_type', 'earning_adjustment', 'kind', 'adjustment', 'amount', v_amount));
    return private.result(d || jsonb_build_object('amount', private.txt(v_amount), 'adjust_reason', v_reason,
        'linked_id', v_linked), null, '{}', '{}');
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
    end
$$;

-- four small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'earning_adjustment' then 'payroll.earnings'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'bora_entry' then return private.doc_bora_entry(ctx, d);$a$,
         $b$when 'earning_adjustment' then return private.doc_earning_adjustment(ctx, d);
        when 'bora_entry' then return private.doc_bora_entry(ctx, d);$b$),
        -- earnings are never reversed: an adjustment takes them back (FIN-64)
        ('private.reverse_source(jsonb,text,boolean)',
         $a$where r.reverses_id = t.id) order by t.change_id for update$a$,
         $b$where r.reverses_id = t.id) and not (to_jsonb(t) ? ''employee_id'' and to_jsonb(t) ->> ''source_type'' in (''doffing'', ''beam_loading'', ''production'')) order by t.change_id for update$b$),
        ('public.sf_save_document(jsonb)',
         $a$        if v_action = 'save' then
            v_built := private.post_document($a$,
         $b$        if v_action = 'cancel' then
            perform private.cancel_earnings(v_ctx, v_type, v_old.data);
        end if;
        if v_action = 'save' then
            v_built := private.post_document($b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;

revoke all on function private.contract_worker(uuid, date),
    private.worker_rate(uuid, text, text, date, uuid, text, text),
    private.no_rate(text, text, text, date, uuid, text), private.day_earnings(uuid, date, uuid, uuid, text),
    private.settle_earnings(jsonb, integer, text, uuid, text, jsonb),
    private.cover_day(jsonb, integer, uuid, date, uuid), private.cancel_earnings(jsonb, text, jsonb),
    private.doc_beam_loading(jsonb, jsonb), private.doc_production(jsonb, jsonb), private.doc_doffing(jsonb, jsonb),
    private.doc_earning_adjustment(jsonb, jsonb) from public, anon, authenticated;
