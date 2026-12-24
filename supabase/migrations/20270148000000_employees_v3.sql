-- PY-01, PY-02 (PRD v3 Part 11 §7.1, BR-85, FIN-61, PERM-09): Employees v3. Pay Type is Salary or Contract; v2
-- values stay. Everything about pay is in employee_pay, sent only to roles that may see salaries. The opening
-- balance posts one worker line. No row is dropped.

alter table public.employee
    drop constraint employee_job_check,  -- the job now comes from the Lists master (private.employee_before)
    drop constraint employee_pay_type_check,
    add constraint employee_pay_type_check check (pay_type in ('Salary', 'Contract', 'Monthly salary', 'Per pick',
                                                               'Per meter', 'Daily'));

alter table public.employee_pay
    alter column rate drop not null,
    add column working_days integer check (working_days between 1 and 31),
    add column ot_factor numeric check (ot_factor > 0 and ot_factor < 'Infinity'),
    add column contract_basis text check (contract_basis in ('meter', 'piece', 'beam', 'day')),
    add column rate_override numeric check (rate_override >= 0 and rate_override < 'Infinity'),
    add column pay_cycle text check (pay_cycle in ('Weekly', 'Fortnightly', 'Monthly', 'On demand')),
    add column opening_balance numeric check (opening_balance > '-Infinity' and opening_balance < 'Infinity'),
    add column opening_date date,
    add column pay_history jsonb not null default '[]';

insert into public.list_item (id, kind, code, name, sort_no)
select v.id::uuid, 'job', v.name, v.name, v.sort_no
from (values ('5f000007-0000-4000-8000-000000000010', 'Packer', 10),
             ('5f000007-0000-4000-8000-000000000011', 'Driver', 11)) v(id, name, sort_no)
where not exists (select 1 from public.list_item i where i.kind = 'job'
                  and (lower(i.name) = lower(v.name) or lower(i.code) = lower(v.name)));

insert into public.field_def (key, required, has_default, flag, system) values
    ('employee.default_looms', false, false, null, false),
    ('employee.working_days', false, false, 'view_salaries', false),
    ('employee.ot_factor', false, false, 'view_salaries', false),
    ('employee.contract_basis', false, false, 'view_salaries', false),
    ('employee.rate_override', false, false, 'view_salaries', false),
    ('employee.pay_cycle', false, false, 'view_salaries', false),
    ('employee.effective_date', false, false, 'view_salaries', false),
    ('employee.opening_balance', false, false, 'view_salaries', false),
    ('employee.opening_date', false, false, 'view_salaries', false),
    ('employee.opening_reason', false, false, 'view_salaries', false),
    ('employee.current_balance', false, false, 'view_salaries', false),
    ('employee.pay_history', false, false, 'view_salaries', false);

-- a Manager sees name, job and loom only (PERM-09); a Field Visibility rule may widen it (PD-53)
update public.field_def set flag = 'view_salaries' where key in ('employee.pay_type', 'employee.father_name',
    'employee.cnic', 'employee.phone', 'employee.address', 'employee.joining_date', 'employee.leaving_date',
    'employee.linked_user_id', 'quality.contract_rate');

insert into private.attachment_kind values ('employee', 'masters.employees');

create or replace function private.employee_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_new     jsonb := coalesce(old, '{}') || payload;
    v_id      uuid := (payload ->> 'id')::uuid;
    v_pay     public.employee_pay;
    v_key     text;
    v_typed   boolean := old is not null and (coalesce(old, '{}') || payload) ->> 'pay_type' <> old ->> 'pay_type';
    v_rated   boolean;
    v_opening numeric;
    v_changed boolean;
    v_start   date;
    v_on      date := (payload ->> 'effective_date')::date;
begin
    select * into v_pay from public.employee_pay where id = v_id;
    foreach v_key in array array['rate', 'working_days', 'ot_factor', 'contract_basis', 'rate_override', 'pay_cycle',
                                 'opening_balance', 'opening_date'] loop
        if payload ->> v_key is not null
           and (select s.level from private.field_state('employee.' || v_key) s) <> 'editable' then
            return 'PERM: role may not set pay rates';
        end if;
    end loop;

    if (old is null or v_new ->> 'job' is distinct from old ->> 'job')
       and not exists (select 1 from public.list_item i
                       where i.kind = 'job' and i.code = v_new ->> 'job' and i.active) then
        return 'job: choose a job from the list';
    end if;

    if old is null or v_typed then
        if v_new ->> 'pay_type' not in ('Salary', 'Contract') then
            return 'pay_type: choose Salary or Contract';
        end if;
        if v_new ->> 'pay_type' = 'Contract' and not private.feature_on('contract_pay') then
            return 'pay_type: Contract pay is switched off in Feature Control';
        end if;
        if old is not null and not private.has_flag('view_salaries') then
            return 'PERM: role may not change the pay type';
        end if;
    end if;

    if payload ->> 'rate_override' is not null
       and (payload ->> 'rate_override')::numeric is distinct from v_pay.rate_override
       and private.current_app_role() <> 'owner' then
        return 'PERM: only the Owner sets a personal rate';
    end if;

    v_rated := old is not null and payload ? 'rate' and (payload ->> 'rate')::numeric is distinct from v_pay.rate;
    if v_typed or v_rated then  -- exactly one pay type on any date (FIN-61)
        v_start := case when jsonb_array_length(coalesce(v_pay.pay_history, '[]')) > 0
                        then (v_pay.pay_history -> -1 ->> 'from')::date
                        else (old ->> 'joining_date')::date end;
        if v_typed and v_on is null then
            return 'effective_date: say from which date the pay type changes';
        end if;
        if coalesce(v_on, current_date) < v_start or (v_typed and v_on = v_start) then
            return 'effective_date: must be after ' || to_char(v_start, 'DD-MM-YYYY');
        end if;
    end if;

    v_opening := coalesce((payload ->> 'opening_balance')::numeric, 0);
    v_changed := payload ? 'opening_balance' and (v_opening <> coalesce(v_pay.opening_balance, 0)
        or (v_opening <> 0 and (payload ->> 'opening_date')::date is distinct from v_pay.opening_date));
    if v_changed then
        if not private.has_perm('finance.manual_ledger', 'add') then
            return 'PERM: role may not set opening balances';
        end if;
        if coalesce(v_pay.opening_balance, 0) <> 0 and coalesce(btrim(payload ->> 'opening_reason'), '') = '' then
            return 'opening_reason: say why the opening balance changes';
        end if;
    end if;

    -- CC-58: inactive only at balance 0
    if coalesce((old ->> 'active')::boolean, false) and not coalesce((v_new ->> 'active')::boolean, true)
       and (select coalesce(sum(w.amount), 0) from public.worker_line w where w.employee_id = v_id)
           + (case when v_changed then v_opening - coalesce(v_pay.opening_balance, 0) else 0 end) <> 0 then
        return 'active: this worker''s balance is not zero; do the Final Settlement first';
    end if;
    return null;
end $$;

create or replace function private.employee_after(payload jsonb, old jsonb, new jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_id      uuid := (new ->> 'id')::uuid;
    v_was     public.employee_pay;
    v_row     public.employee_pay;
    v_history jsonb;
    v_from    text;
    ctx       jsonb;
begin
    select * into v_was from public.employee_pay where id = v_id;
    if old is not null and not payload ?| array['rate', 'working_days', 'ot_factor', 'contract_basis',
            'rate_override', 'pay_cycle', 'opening_balance', 'opening_date']
       and new ->> 'pay_type' = old ->> 'pay_type' then
        return;
    end if;
    v_row := jsonb_populate_record(v_was, payload - 'id' - 'pay_history' - 'change_id');
    v_history := coalesce(v_was.pay_history, '[]');
    if old is null then
        v_history := jsonb_build_array(jsonb_build_object(
            'from', coalesce(new ->> 'joining_date', payload ->> 'effective_date', current_date::text),
            'pay_type', new ->> 'pay_type', 'rate', v_row.rate::text));
    elsif new ->> 'pay_type' <> old ->> 'pay_type' or v_row.rate is distinct from v_was.rate then
        if jsonb_array_length(v_history) = 0 then
            v_history := jsonb_build_array(jsonb_build_object(
                'from', old ->> 'joining_date', 'pay_type', old ->> 'pay_type', 'rate', v_was.rate::text));
        end if;
        v_from := coalesce(payload ->> 'effective_date', current_date::text);
        if v_history -> -1 ->> 'from' = v_from then
            v_history := v_history - (jsonb_array_length(v_history) - 1);
        end if;
        v_history := v_history || jsonb_build_object('from', v_from, 'pay_type', new ->> 'pay_type',
                                                     'rate', v_row.rate::text);
    end if;

    insert into public.employee_pay as p (id, rate, working_days, ot_factor, contract_basis, rate_override,
                                          pay_cycle, opening_balance, opening_date, pay_history)
    values (v_id, v_row.rate, v_row.working_days, v_row.ot_factor, v_row.contract_basis, v_row.rate_override,
            v_row.pay_cycle, v_row.opening_balance, v_row.opening_date, v_history)
    on conflict (id) do update set rate = excluded.rate, working_days = excluded.working_days,
        ot_factor = excluded.ot_factor, contract_basis = excluded.contract_basis,
        rate_override = excluded.rate_override, pay_cycle = excluded.pay_cycle,
        opening_balance = excluded.opening_balance, opening_date = excluded.opening_date,
        pay_history = excluded.pay_history;

    -- BR-81, FIN-61: the opening balance is one worker line; a change reverses it and posts again
    if coalesce(v_row.opening_balance, 0) = coalesce(v_was.opening_balance, 0)
       and (coalesce(v_row.opening_balance, 0) = 0 or v_row.opening_date is not distinct from v_was.opening_date) then
        return;
    end if;
    ctx := jsonb_build_object('post_id', payload ->> 'client_doc_id', 'user_id', auth.uid(), 'source_id', v_id,
        'source_no', 'OPENING', 'version', (new ->> 'version')::integer,
        'date', coalesce(v_row.opening_date, v_was.opening_date, current_date));
    if coalesce(v_was.opening_balance, 0) <> 0 then
        perform private.reverse_source(ctx,
            coalesce(nullif(btrim(payload ->> 'opening_reason'), ''), 'opening balance changed'), false);
    end if;
    if coalesce(v_row.opening_balance, 0) <> 0 then
        perform private.post_worker(ctx, 1, jsonb_build_object('employee_id', v_id, 'source_type', 'opening',
            'kind', 'opening', 'amount', v_row.opening_balance));
    end if;
end $$;

create or replace function public.sf_pull_employee_pays(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('employee');
begin
    if private.current_app_role() is null or not private.has_perm('masters.employees', 'view')
       or 'rate' = any (v_hidden) then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object('rate', t.rate::text, 'ot_factor', t.ot_factor::text,
            'rate_override', t.rate_override::text, 'opening_balance', t.opening_balance::text)) - v_hidden
        from public.employee_pay t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

-- direct reads: a table cannot leave columns out for one user
drop policy employee_nothing_hidden on public.employee;
create policy employee_nothing_hidden on public.employee as restrictive for select to authenticated
    using ((select private.hidden_names('employee') <@ array['rate', 'working_days', 'ot_factor', 'contract_basis',
        'rate_override', 'pay_cycle', 'opening_balance', 'opening_date', 'pay_history', 'current_balance',
        'effective_date', 'opening_reason', 'default_looms']));
drop policy employee_pay_nothing_hidden on public.employee_pay;
create policy employee_pay_nothing_hidden on public.employee_pay as restrictive for select to authenticated
    using ((select not private.hidden_names('employee') && array['rate', 'working_days', 'ot_factor',
        'contract_basis', 'rate_override', 'pay_cycle', 'opening_balance', 'opening_date', 'pay_history']));

-- three small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        -- every pay value of the saved record, for the locked-field check (PF-06)
        ('private.upsert_master(text,text,text[],text,text,text,jsonb)',
         $a$jsonb_build_object('rate', p.rate::text)$a$, $b$to_jsonb(p) - 'change_id'$b$),
        -- pay stays out of the audit detail
        ('private.upsert_master_unchecked(text,text,text[],text,text,text,jsonb)',
         $a$payload - 'rate' || $a$,
         $b$(case when p_table in ('employee', 'rate_card') then payload - array['rate', 'working_days', 'ot_factor',
             'contract_basis', 'rate_override', 'opening_balance'] else payload end) || $b$),
        -- v3 salary workers are not contract workers (PY-04)
        ('private.off_blockers(text)', $a$e.pay_type <> 'Monthly salary'$a$,
         $b$e.pay_type not in ('Salary', 'Monthly salary')$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
