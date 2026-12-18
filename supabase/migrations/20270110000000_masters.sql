-- P4-01 to P4-19 (PRD Part 10): the remaining party fields and the Quality, Employee, Loom and Expense Head
-- masters, the account screen's fields, and one checked upsert that every master goes through.

-- ---------------------------------------------------------------- Parties §7.1
alter table public.party
    add column contact_person text,
    add column address text,
    add column ntn text,
    add column strn text,
    add column cnic text,
    add column opening_balance numeric not null default 0
        check (opening_balance >= 0 and opening_balance < 'Infinity'),
    add column opening_side text not null default 'they_owe' check (opening_side in ('they_owe', 'we_owe')),
    add column opening_date date,
    add column credit_days integer not null default 0 check (credit_days >= 0),
    add column over_limit_action text not null default 'warn' check (over_limit_action in ('warn', 'block')),
    add column overdue_block_days integer check (overdue_block_days >= 0),
    add column default_rate numeric check (default_rate >= 0 and default_rate < 'Infinity');

-- ---------------------------------------------------------------- the other masters
create sequence public.quality_code_seq;
create table public.quality (
    id             uuid primary key,
    quality_code   text not null unique default ('Q-' || lpad(nextval('public.quality_code_seq')::text, 2, '0')),
    quality_name   text not null check (length(btrim(quality_name)) > 0),
    tana_count     numeric not null check (tana_count > 0 and tana_count < 'Infinity'),
    tana_yarn_type text not null check (tana_yarn_type in ('Cotton', 'PC', 'Polyester', 'Other')),
    bana_count     numeric not null check (bana_count > 0 and bana_count < 'Infinity'),
    bana_yarn_type text not null check (bana_yarn_type in ('Cotton', 'PC', 'Polyester', 'Other')),
    epi            numeric not null check (epi > 0 and epi < 'Infinity'),
    ppi            numeric not null check (ppi > 0 and ppi < 'Infinity'),
    width_in       numeric not null check (width_in > 0 and width_in < 'Infinity'),
    weave          text not null check (weave in ('Plain', 'Twill', 'Satin')),
    tana_crimp_pct numeric not null check (tana_crimp_pct >= 0 and tana_crimp_pct < 'Infinity'),
    bana_crimp_pct numeric not null check (bana_crimp_pct >= 0 and bana_crimp_pct < 'Infinity'),
    wastage_pct    numeric not null check (wastage_pct >= 0 and wastage_pct < 'Infinity'),
    sale_rate      numeric check (sale_rate >= 0 and sale_rate < 'Infinity')
);

create sequence public.employee_code_seq;
create table public.employee (
    id             uuid primary key,
    employee_code  text not null unique default ('E-' || lpad(nextval('public.employee_code_seq')::text, 3, '0')),
    name           text not null check (length(btrim(name)) > 0),
    father_name    text,
    cnic           text,
    phone          text,
    address        text,
    job            text not null check (job in ('Weaver', 'Fitter', 'Supervisor', 'Guard', 'Store Keeper',
                       'Manager', 'Accountant', 'Helper', 'Other')),
    pay_type       text not null check (pay_type in ('Monthly salary', 'Per pick', 'Per meter', 'Daily')),
    joining_date   date,
    leaving_date   date check (leaving_date >= joining_date),
    linked_user_id uuid references public.app_user (user_id)
);

create table public.loom (
    id                uuid primary key,
    loom_no           text not null check (length(btrim(loom_no)) > 0),
    loom_type         text not null check (loom_type in ('Normal Power Loom', 'Automatic Loom', 'Air Jet')),
    width_in          numeric not null check (width_in > 0 and width_in < 'Infinity'),
    rpm               numeric not null check (rpm > 0 and rpm < 'Infinity'),
    hall              text,
    default_weaver_id uuid references public.employee (id),
    efficiency_target numeric check (efficiency_target >= 0 and efficiency_target <= 100)
);

create table public.expense_head (
    id              uuid primary key,
    name            text not null check (length(btrim(name)) > 0),
    cost_group      text not null check (cost_group in ('Fixed', 'Variable')),
    include_in_cost boolean not null default true
);

alter table public.account add column bank text, add column account_no text, add column iban text;

-- what every master has besides its own fields (party and account have some of it already)
do $$
declare
    t text;
begin
    foreach t in array array['quality', 'employee', 'loom', 'expense_head', 'account'] loop
        if t <> 'account' then
            execute format('alter table public.%I add column active boolean not null default true, '
                'add column version integer not null default 1, '
                'add column change_id bigint not null default nextval(''public.change_seq'')', t);
            execute format('create trigger %1$s_change_id before insert or update on public.%1$I '
                'for each row execute function private.stamp_change_id()', t);
            execute format('create index %1$s_change_id_idx on public.%1$I (change_id)', t);
            execute format('alter table public.%I enable row level security', t);
            execute format('revoke all on public.%I from anon, authenticated', t);
            execute format('grant select on public.%I to authenticated', t);
        end if;
        execute format('alter table public.%I add column created_by uuid, '
            'add column created_at timestamptz not null default now(), '
            'add column updated_at timestamptz not null default now()', t);
    end loop;
end $$;

create unique index loom_no_unique on public.loom (lower(loom_no)) where active;
create unique index expense_head_name_unique on public.expense_head (lower(name)) where active;
create unique index account_name_unique on public.account (lower(name)) where active;

create policy quality_read on public.quality for select to authenticated
    using ((select private.has_perm('masters.qualities', 'view')));
create policy employee_read on public.employee for select to authenticated
    using ((select private.has_perm('masters.employees', 'view')));
create policy loom_read on public.loom for select to authenticated
    using ((select private.has_perm('masters.looms', 'view')));
-- whoever records daily expenses picks a head
create policy expense_head_read on public.expense_head for select to authenticated
    using ((select private.has_perm('masters.expense_heads', 'view'))
           or (select private.has_perm('finance.daily_expenses', 'view')));

-- pay rates apart (PERM-E3): RLS filters rows, not columns. id = employee id
create table public.employee_pay (
    id        uuid primary key references public.employee (id),
    rate      numeric not null check (rate >= 0 and rate < 'Infinity'),
    change_id bigint not null default nextval('public.change_seq')
);
create trigger employee_pay_change_id before insert or update on public.employee_pay
    for each row execute function private.stamp_change_id();
create index employee_pay_change_id_idx on public.employee_pay (change_id);
alter table public.employee_pay enable row level security;
revoke all on public.employee_pay from anon, authenticated;
grant select on public.employee_pay to authenticated;
create policy employee_pay_read on public.employee_pay for select to authenticated
    using ((select private.has_flag('view_salaries')) and (select private.has_perm('masters.employees', 'view')));

-- the PRD starting list (Part 8 §5.8), with the same ids as the app's local migration 0018
insert into public.expense_head (id, name, cost_group, include_in_cost, created_by) values
    ('8be95ec0-c90e-e6d8-dad8-6045e32aee2e', 'Electricity', 'Variable', true, null),
    ('95132b1c-df6d-6fb0-d964-f553f15a6512', 'Gas', 'Variable', true, null),
    ('a78c520d-6b6f-e437-919a-d4f850423278', 'Generator diesel', 'Variable', true, null),
    ('0e415e34-cba2-2713-b9c8-d59a884e20bc', 'Rent', 'Fixed', true, null),
    ('4a5fb290-7af3-acdd-be59-7d99aaf716fc', 'Repairs and spare parts', 'Variable', true, null),
    ('c57f1ad3-0b52-2797-46c2-8a1686bd906d', 'Starch / chemicals', 'Variable', true, null),
    ('0d3785c1-f021-02ea-7801-7411d942270f', 'Transport and freight', 'Variable', true, null),
    ('7c0975e1-7064-07a3-4792-00c2c7d8ad91', 'Loading / unloading labour', 'Variable', true, null),
    ('4e884c4c-203f-1882-cee5-a38944bab845', 'Tea and mess', 'Variable', true, null),
    ('0699c82d-5f96-8a16-412e-95a4c8e29849', 'Telephone and internet', 'Fixed', true, null),
    ('c5547b3f-e2a8-21db-a474-564b00be44de', 'Office and stationery', 'Variable', true, null),
    ('b0f730b5-09e8-9659-c8c1-e86b06b87498', 'Bank charges', 'Variable', true, null),
    ('22d38e1d-16d4-7b23-889d-823e7e19b8ec', 'Taxes and fees', 'Fixed', true, null),
    ('7fc597c8-da30-f60f-57bd-f7ebc59a295a', 'Staff salaries', 'Fixed', true, null),
    ('644dd115-7f2e-7b58-4bb0-9aa81a5ec98a', 'Weaver wages', 'Variable', true, null),
    ('0e8043ff-d515-93a3-c25f-c7797f290815', 'Other', 'Variable', true, null);

-- ---------------------------------------------------------------- the two new settings
insert into public.app_setting (key, value) values
    ('over_limit_action', '"warn"'),
    ('loom_rpm_defaults', '{"Normal Power Loom": "144", "Automatic Loom": "144"}');

alter function private.setting_ok(text, jsonb) rename to setting_ok_p3;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if v is null then
        return false;
    elsif k = 'over_limit_action' then
        return v in ('"warn"', '"block"');
    elsif k = 'loom_rpm_defaults' then
        if jsonb_typeof(v) <> 'object' then
            return false;
        end if;
        return not exists (
            select 1 from jsonb_each(v) r
            where jsonb_typeof(r.value) <> 'string' or (r.value #>> '{}') !~ '^[0-9]+(\.[0-9]+)?$');
    end if;
    return private.setting_ok_p3(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon;

-- ---------------------------------------------------------------- one upsert for every master
-- Every name below (table, columns, hook functions) is a constant from the wrappers, never input.
create function private.upsert_master(p_table text, p_perm text, p_cols text[], p_code text,
                                      p_before text, p_after text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid    uuid := (select auth.uid());
    v_doc    uuid := (payload ->> 'client_doc_id')::uuid;
    v_id     uuid := (payload ->> 'id')::uuid;
    v_base   integer := coalesce((payload ->> 'base_version')::integer, 0);
    v_cols   text[];
    v_list   text;
    v_old    jsonb;
    v_new    jsonb;
    v_reason text;
    v_result jsonb;
begin
    if v_uid is null or private.current_app_role() is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_id is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and id are required');
    end if;
    v_result := private.claim_doc(v_doc, 'sf_upsert_' || p_table, v_uid);
    if v_result is not null then
        return v_result;
    end if;

    begin  -- a refusal inside leaves no rows; the claim above keeps its answer
        execute format('select to_jsonb(t) from public.%I t where t.id = $1 for update', p_table)
            into v_old using v_id;
        v_cols := array(select c from unnest(p_cols) c where payload ? c);
        if v_old is null and v_base <> 0 then
            v_result := jsonb_build_object('status', 'conflict', 'reason', p_table || ' does not exist on server');
        elsif not private.has_perm(p_perm, case when v_old is null then 'add' else 'edit' end) then
            v_result := jsonb_build_object('status', 'rejected', 'reason',
                'PERM: role may not ' || case when v_old is null then 'add ' else 'edit ' end || p_table);
        elsif v_old is not null and (v_old ->> 'version')::integer <> v_base then
            v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                           'version', (v_old ->> 'version')::integer);
        elsif p_before is not null then
            execute format('select private.%I($1, $2)', p_before) into v_reason using payload, v_old;
            if v_reason is not null then
                v_result := jsonb_build_object('status', 'rejected', 'reason', v_reason);
            end if;
        end if;

        if v_result is null then
            if v_old is null then
                select string_agg(', ' || quote_ident(c), '') into v_list from unnest(v_cols) c;
                execute format('insert into public.%1$I as t (id, created_by%2$s) select $1, $2%2$s '
                    'from jsonb_populate_record(null::public.%1$I, $3) returning to_jsonb(t)',
                    p_table, coalesce(v_list, '')) into v_new using v_id, v_uid, payload;
            else
                select string_agg(format('%1$I = (jsonb_populate_record(t, $1)).%1$I', c), ', ') into v_list
                from unnest(v_cols) c;
                execute format('update public.%I t set %sversion = t.version + 1, updated_at = now() '
                    'where t.id = $2 returning to_jsonb(t)', p_table, coalesce(v_list || ', ', ''))
                    into v_new using payload, v_id;
            end if;
            if p_after is not null then
                execute format('select private.%I($1, $2, $3)', p_after) using payload, v_old, v_new;
            end if;
            v_result := jsonb_build_object('status', 'applied', 'version', (v_new ->> 'version')::integer);
            if p_code is not null then
                v_result := v_result || jsonb_build_object(p_code, v_new ->> p_code);
            end if;
        end if;
    exception
        when check_violation or not_null_violation or unique_violation or foreign_key_violation
             or invalid_text_representation or numeric_value_out_of_range or datetime_field_overflow
             or invalid_datetime_format then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;

    perform private.finish_doc(v_doc, v_result);
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'upsert_' || (v_result ->> 'status'), p_table, v_id::text,
            payload - 'rate' || jsonb_build_object('pay_changed', payload ->> 'rate' is not null));
    return v_result;
end $$;

-- ---------------------------------------------------------------- party rules: credit limit and opening balance
create function private.signed_opening(r jsonb) returns numeric
language sql immutable set search_path = '' as $$
    select coalesce((r ->> 'opening_balance')::numeric, 0)
           * case when r ->> 'opening_side' = 'we_owe' then -1 else 1 end
$$;

create function private.opening_changed(payload jsonb, old jsonb) returns boolean
language sql immutable set search_path = '' as $$
    select private.signed_opening(coalesce(old, '{}') || payload) <> private.signed_opening(coalesce(old, '{}'))
        or (old is not null and private.signed_opening(old || payload) <> 0
            and (old || payload) ->> 'opening_date' is distinct from old ->> 'opening_date')
$$;

create function private.party_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
begin
    if coalesce((coalesce(old, '{}') || payload ->> 'credit_limit')::numeric, 0)
           <> coalesce((old ->> 'credit_limit')::numeric, 0)
       and not private.has_perm('masters.credit_limits', 'edit') then
        return 'PERM: only the Owner edits credit limits';
    end if;
    if private.opening_changed(payload, old) then
        if not private.has_perm('finance.manual_ledger', 'add') then
            return 'PERM: role may not set opening balances';
        end if;
        if private.signed_opening(coalesce(old, '{}')) <> 0 and coalesce(btrim(payload ->> 'opening_reason'), '') = '' then
            return 'a reason is required to change the opening balance';
        end if;
    end if;
    return null;
end $$;

-- BR-81, BR-06: the opening balance is a ledger line; a change reverses it and posts again (ids as in the app)
create function private.party_after(payload jsonb, old jsonb, new jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_amount numeric := private.signed_opening(new);
    ctx      jsonb;
begin
    if not private.opening_changed(payload, old) then
        return;
    end if;
    ctx := jsonb_build_object('post_id', payload ->> 'client_doc_id', 'user_id', auth.uid(),
        'source_id', new ->> 'id', 'source_no', 'OPENING', 'version', (new ->> 'version')::integer,
        'date', coalesce(new ->> 'opening_date', old ->> 'opening_date'));
    if private.signed_opening(coalesce(old, '{}')) <> 0 then
        perform private.reverse_source(ctx,
            coalesce(nullif(btrim(payload ->> 'opening_reason'), ''), 'opening balance changed'));
    end if;
    if v_amount <> 0 then
        perform private.post_ledger(ctx, 1, jsonb_build_object('party_id', new ->> 'id', 'source_type', 'opening',
            'debit', greatest(v_amount, 0), 'credit', greatest(-v_amount, 0)));
    end if;
end $$;

-- ---------------------------------------------------------------- employee rules: pay is kept apart
create function private.employee_before(payload jsonb, old jsonb) returns text
language sql security definer set search_path = '' as $$
    select case when payload ->> 'rate' is not null and not private.has_flag('view_salaries')
                then 'PERM: role may not set pay rates' end
$$;

create function private.employee_after(payload jsonb, old jsonb, new jsonb) returns void
language sql security definer set search_path = '' as $$
    insert into public.employee_pay (id, rate)
    select (new ->> 'id')::uuid, (payload ->> 'rate')::numeric where payload ->> 'rate' is not null
    on conflict (id) do update set rate = excluded.rate
$$;

-- ---------------------------------------------------------------- the write functions
create or replace function public.sf_upsert_party(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('party', 'masters.parties', array['party_name', 'party_type', 'roles',
        'contact_person', 'phone', 'address', 'city', 'ntn', 'strn', 'cnic', 'opening_balance', 'opening_side',
        'opening_date', 'credit_limit', 'credit_days', 'over_limit_action', 'overdue_block_days', 'default_rate',
        'active'], 'party_code', 'party_before', 'party_after', payload)
$$;
create function public.sf_upsert_quality(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('quality', 'masters.qualities', array['quality_name', 'tana_count', 'tana_yarn_type',
        'bana_count', 'bana_yarn_type', 'epi', 'ppi', 'width_in', 'weave', 'tana_crimp_pct', 'bana_crimp_pct',
        'wastage_pct', 'sale_rate', 'active'], 'quality_code', null, null, payload)
$$;
create function public.sf_upsert_employee(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('employee', 'masters.employees', array['name', 'father_name', 'cnic', 'phone',
        'address', 'job', 'pay_type', 'joining_date', 'leaving_date', 'linked_user_id', 'active'],
        'employee_code', 'employee_before', 'employee_after', payload)
$$;
create function public.sf_upsert_loom(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('loom', 'masters.looms', array['loom_no', 'loom_type', 'width_in', 'rpm', 'hall',
        'default_weaver_id', 'efficiency_target', 'active'], null, null, null, payload)
$$;
create function public.sf_upsert_expense_head(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('expense_head', 'masters.expense_heads',
        array['name', 'cost_group', 'include_in_cost', 'active'], null, null, null, payload)
$$;
create function public.sf_upsert_account(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('account', 'masters.accounts', array['name', 'type', 'bank', 'account_no', 'iban',
        'opening_balance', 'opening_date', 'active'], null, null, null, payload)
$$;

revoke all on function private.upsert_master(text, text, text[], text, text, text, jsonb),
    private.signed_opening(jsonb), private.opening_changed(jsonb, jsonb), private.party_before(jsonb, jsonb),
    private.party_after(jsonb, jsonb, jsonb), private.employee_before(jsonb, jsonb),
    private.employee_after(jsonb, jsonb, jsonb) from public, anon, authenticated;

-- ---------------------------------------------------------------- downloads (amounts as text) and grants
drop function public.sf_pull_accounts(bigint, integer);
do $$
declare
    s record;
    v_text text;
begin
    for s in select * from (values
        ('parties', 'party', array['credit_limit', 'opening_balance', 'default_rate']),
        ('qualities', 'quality', array['tana_count', 'bana_count', 'epi', 'ppi', 'width_in', 'tana_crimp_pct',
                                       'bana_crimp_pct', 'wastage_pct', 'sale_rate']),
        ('employees', 'employee', array[]::text[]),
        ('employee_pays', 'employee_pay', array['rate']),
        ('looms', 'loom', array['width_in', 'rpm', 'efficiency_target']),
        ('expense_heads', 'expense_head', array[]::text[]),
        ('accounts', 'account', array['opening_balance'])
    ) v(stream, tbl, amounts)
    loop
        select string_agg(format('%L, t.%I::text', c, c), ', ') into v_text from unnest(s.amounts) c;
        execute format('create or replace function public.sf_pull_%s(since bigint, max_rows integer default 500) '
            'returns setof jsonb language sql stable security invoker set search_path = '''' as '
            '$f$ select to_jsonb(t) %s from public.%I t where t.change_id > since order by t.change_id '
            'limit least(max_rows, 2000) $f$', s.stream,
            coalesce('|| jsonb_build_object(' || v_text || ')', ''), s.tbl);
        execute format('revoke all on function public.sf_pull_%s(bigint, integer) from public, anon', s.stream);
        execute format('grant execute on function public.sf_pull_%s(bigint, integer) to authenticated', s.stream);
    end loop;
end $$;

do $$
declare
    f text;
begin
    foreach f in array array['party', 'quality', 'employee', 'loom', 'expense_head', 'account'] loop
        execute format('revoke all on function public.sf_upsert_%s(jsonb) from public, anon', f);
        execute format('grant execute on function public.sf_upsert_%s(jsonb) to authenticated', f);
    end loop;
end $$;

-- orphaned entries can be approved like the others (SYNC-22)
create or replace function public.sf_approve_entry(p_rpc text, p_author uuid, p_reason text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
    v_result jsonb;
begin
    if private.current_app_role() is distinct from 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner approves entries');
    end if;
    if coalesce(btrim(p_reason), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'a reason is required');
    end if;
    -- one branch per posting function; never build a function name from input
    case p_rpc
        when 'sf_upsert_party' then v_result := public.sf_upsert_party(payload);
        when 'sf_upsert_setting' then v_result := public.sf_upsert_setting(payload);
        when 'sf_upsert_quality' then v_result := public.sf_upsert_quality(payload);
        when 'sf_upsert_employee' then v_result := public.sf_upsert_employee(payload);
        when 'sf_upsert_loom' then v_result := public.sf_upsert_loom(payload);
        when 'sf_upsert_expense_head' then v_result := public.sf_upsert_expense_head(payload);
        when 'sf_upsert_account' then v_result := public.sf_upsert_account(payload);
        else return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end case;
    if v_result ->> 'status' <> 'duplicate' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Approve entry', p_rpc, coalesce(payload ->> 'id', payload ->> 'key', ''), jsonb_build_object(
            'client_doc_id', payload ->> 'client_doc_id', 'reason', btrim(p_reason), 'outcome', v_result ->> 'status',
            'author_id', p_author,
            'author_name', (select full_name from public.app_user where user_id = p_author),
            'approved_by_name', (select full_name from public.app_user where user_id = v_uid)));
    end if;
    return v_result;
end $$;
