-- PF-06 (PRD Part 4 §4.2 rule 6, PERM-02, PERM-E3, PERM-E7, SYNC-29): Field Visibility enforced by the database.
-- Downloads carry no field that is hidden for the caller, nobody reads the tables behind them directly, writes to a
-- field the Owner's rule locks are refused, and hidden values are taken from the stored record or the server's own
-- default. private.field_state is the SQL twin of domain/fields.resolve (a test keeps field_def identical).

alter table public.field_def add column reveals text[] not null default '{}';
-- @reveals (generated from domain/fields.py; tests/test_field_server.py)
update public.field_def d set reveals = v.reveals::text[] from (values
    ('bora_entry.bill_total', '{yarn_stock.value}'),
    ('bora_entry.rate_per_10', '{bora_entry.rate_per_lb,bora_entry.cost_per_lb,bora_entry.amount,bora_entry.bill_total,bora_entry.claim_amount,yarn_stock.rate_per_lb,yarn_stock.value}'),
    ('bora_entry.cost_per_lb', '{yarn_stock.rate_per_lb,yarn_stock.value}'),
    ('bora_entry.amount', '{bora_entry.bill_total,bora_entry.cost_per_lb}'),
    ('sizing_input.rate', '{sizing_input.expected_bill,sizing_output.expected_bill,sizing_output.bill}'),
    ('sizing_output.claim_amount', '{debit_note.amount}'),
    ('sizing_output.claim_expected', '{sizing_output.claim_amount}'),
    ('sizing_output.bill', '{sizing_output.expected_bill}'),
    ('sizing_output.expected_bill', '{sizing_output.bill}'),
    ('job_order.rate', '{job_work_delivery.rate,job_work_delivery.amount}'),
    ('job_work_delivery.rate', '{job_work_delivery.amount}'),
    ('waste_sale.rate', '{waste_sale.amount}'),
    ('loom.double_beam', '{loom.double_beam_text}'),
    ('loom.weavers', '{loom.weaver_names}'),
    ('yarn_stock.rate_per_lb', '{yarn_stock.value}'),
    ('payables.total', '{payables.balance}')
) v(key, reveals) where d.key = v.key;
-- @end

-- what one field is for the signed-in user; `ruled`: the Owner's rule decided, not a shipped default
create function private.field_state(p_key text, out level text, out ruled boolean)
language plpgsql stable security definer set search_path = '' as $$
declare
    v_uid      uuid := (select auth.uid());
    v_role     text := private.current_app_role();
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

-- the names of one screen the caller is not sent
create function private.hidden_names(p_screen text, p_ruled_only boolean default false) returns text[]
language sql stable security definer set search_path = '' as $$
    select coalesce(array_agg(split_part(d.key, '.', 2) order by d.key), '{}')
    from public.field_def d, lateral private.field_state(d.key) s
    where split_part(d.key, '.', 1) = p_screen and s.level = 'hidden' and (s.ruled or not p_ruled_only)
$$;

-- the same for an entry: keys no screen registers still follow the cost list (PD-39)
create function private.doc_hidden(p_type text) returns text[]
language sql stable security definer set search_path = '' as $$
    select private.hidden_names(p_type)
        || coalesce((select array_agg(k) from unnest(private.cost_keys()) k
                     where not private.has_flag('view_costs_profit')
                       and not exists (select 1 from public.field_def d where d.key = p_type || '.' || k)), '{}')
$$;

create function private.hides_anything() returns boolean
language sql stable security definer set search_path = '' as $$
    select exists (select 1 from public.field_def d, lateral private.field_state(d.key) s where s.level = 'hidden')
$$;

-- document types whose money a rule of the Owner hides from the caller: their book lines are not sent either
create function private.money_blind() returns text[]
language sql stable security definer set search_path = '' as $$
    select coalesce(array_agg(distinct split_part(d.key, '.', 1)), '{}')
    from public.field_def d, lateral private.field_state(d.key) s
    where split_part(d.key, '.', 2) in ('amount', 'bill_total', 'bill', 'paid_now') and s.level = 'hidden' and s.ruled
$$;

create function private.source_blind(p_source uuid, p_blind text[]) returns boolean
language sql stable security definer set search_path = '' as $$
    select cardinality(p_blind) > 0 and exists (
        select 1 from public.document d left join public.document p on p.id = d.parent_id
        where d.id = p_source and (
            (d.doc_type = any (p_blind)
             and private.hidden_names(d.doc_type, true) && array['amount', 'bill_total', 'bill'])
            or (p.doc_type = any (p_blind) and 'paid_now' = any (private.hidden_names(p.doc_type, true)))))
$$;

revoke all on function private.field_state(text), private.hidden_names(text, boolean), private.doc_hidden(text),
    private.money_blind(), private.source_blind(uuid, text[]) from public, anon, authenticated;
revoke all on function private.hides_anything() from public, anon;
grant execute on function private.hides_anything() to authenticated;

-- the app asks which fields to take off this PC
create function public.sf_hidden_fields() returns setof jsonb
language sql stable security definer set search_path = '' as $$
    select jsonb_build_object('key', d.key)
    from public.field_def d, lateral private.field_state(d.key) s
    where private.current_app_role() is not null and s.level = 'hidden'
    union all  -- cost keys no screen registers (PD-39): taken off every entry
    select jsonb_build_object('key', '*.' || k) from unnest(private.cost_keys()) k
    where private.current_app_role() is not null and not private.has_flag('view_costs_profit')
$$;
revoke all on function public.sf_hidden_fields() from public, anon;
grant execute on function public.sf_hidden_fields() to authenticated;

-- ---------------------------------------------------------------- downloads: the only way to read these tables
create or replace function public.sf_pull_documents(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_row    public.document;
    v_hidden jsonb := '{}';
    v_names  text[];
    v_out    jsonb;
begin
    if (select auth.uid()) is null or private.current_app_role() is null then
        return;
    end if;
    for v_row in select * from public.document t
                 where t.change_id > since and private.has_perm(private.doc_menu(t.doc_type), 'view')
                 order by t.change_id limit least(max_rows, 2000)
    loop
        if not v_hidden ? v_row.doc_type then
            v_hidden := v_hidden || jsonb_build_object(v_row.doc_type, to_jsonb(private.doc_hidden(v_row.doc_type)));
        end if;
        v_names := array(select jsonb_array_elements_text(v_hidden -> v_row.doc_type));
        if v_row.parent_id is not null and v_row.doc_type = 'payment' and exists (
               select 1 from public.document p where p.id = v_row.parent_id
                  and 'paid_now' = any (private.hidden_names(p.doc_type))) then
            v_names := v_names || array['amount', 'allocated', 'advance', 'balance'];
        end if;
        v_out := to_jsonb(v_row) || jsonb_build_object('data', private.strip_keys(v_row.data, v_names));
        if 'party_id' = any (v_names) then
            v_out := v_out - 'party_id';
        end if;
        return next v_out;
    end loop;
end $$;

do $$
declare
    s record;
    v_text text;
begin
    for s in select * from (values
        ('parties', 'party', 'party', array['credit_limit', 'opening_balance', 'default_rate'],
         $p$private.has_perm('masters.parties', 'view')$p$),
        ('qualities', 'quality', 'quality', array['tana_count', 'bana_count', 'epi', 'ppi', 'width_in',
         'tana_crimp_pct', 'bana_crimp_pct', 'wastage_pct', 'sale_rate'],
         $p$private.has_perm('masters.qualities', 'view')$p$),
        ('employees', 'employee', 'employee', array[]::text[], $p$private.has_perm('masters.employees', 'view')$p$),
        ('looms', 'loom', 'loom', array['width_in', 'rpm', 'efficiency_target'],
         $p$private.has_perm('masters.looms', 'view')$p$),
        ('expense_heads', 'expense_head', 'expense_head', array[]::text[],
         $p$private.has_perm('masters.expense_heads', 'view')
            or private.has_perm('finance.daily_expenses', 'view')$p$),
        ('accounts', 'account', 'account', array['opening_balance'],
         $p$private.has_perm('masters.accounts', 'view') or private.has_perm('finance.cash_bank_book', 'view')$p$),
        ('list_items', 'list_item', 'list_item', array['hours', 'sale_rate_pct'],
         $p$private.current_app_role() is not null$p$)
    ) v(stream, tbl, screen, amounts, allowed)
    loop
        select string_agg(format('%L, t.%I::text', c, c), ', ') into v_text from unnest(s.amounts) c;
        execute format('create or replace function public.sf_pull_%s(since bigint, max_rows integer default 500) '
            'returns setof jsonb language plpgsql stable security definer set search_path = '''' as $f$ '
            'declare v_hidden text[] := private.hidden_names(%L); begin '
            'if private.current_app_role() is null or not (%s) then return; end if; '
            'return query select (to_jsonb(t) %s) - v_hidden from public.%I t where t.change_id > since '
            'order by t.change_id limit least(max_rows, 2000); end $f$',
            s.stream, s.screen, s.allowed, coalesce('|| jsonb_build_object(' || v_text || ')', ''), s.tbl);
    end loop;
end $$;

create or replace function public.sf_pull_employee_pays(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
begin
    if private.current_app_role() is null or not private.has_perm('masters.employees', 'view')
       or (select s.level from private.field_state('employee.rate') s) = 'hidden' then
        return;
    end if;
    return query select to_jsonb(t) || jsonb_build_object('rate', t.rate::text) from public.employee_pay t
        where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

-- the books: a line whose amount a rule hides is not sent (the line is nothing but that amount)
create function private.bill_shown(p_bill public.bill, p_blind text[], p_no_total boolean) returns boolean
language sql stable security definer set search_path = '' as $$
    select private.has_perm(case p_bill.direction when 'payable' then 'finance.payables'
                                                  else 'finance.receivables' end, 'view')
       and not (p_bill.direction = 'payable' and p_no_total)
       and not private.source_blind(p_bill.source_id, p_blind)
$$;
revoke all on function private.bill_shown(public.bill, text[], boolean) from public, anon, authenticated;

create or replace function public.sf_pull_bills(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_blind    text[] := private.money_blind();
    v_no_total boolean := 'total' = any (private.hidden_names('payables', true));
begin
    if private.current_app_role() is null then
        return;
    end if;
    return query select to_jsonb(t) || jsonb_build_object('total', t.total::text) from public.bill t
        where t.change_id > since and private.bill_shown(t, v_blind, v_no_total)
        order by t.change_id limit least(max_rows, 2000);
end $$;

create or replace function public.sf_pull_bill_voids(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_blind    text[] := private.money_blind();
    v_no_total boolean := 'total' = any (private.hidden_names('payables', true));
begin
    if private.current_app_role() is null then
        return;
    end if;
    return query select to_jsonb(t) from public.bill_void t join public.bill b on b.id = t.bill_id
        where t.change_id > since and private.bill_shown(b, v_blind, v_no_total)
        order by t.change_id limit least(max_rows, 2000);
end $$;

create or replace function public.sf_pull_bill_allocations(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_blind    text[] := private.money_blind();
    v_no_total boolean := 'total' = any (private.hidden_names('payables', true));
begin
    if private.current_app_role() is null or 'paid' = any (private.hidden_names('payables', true)) then
        return;
    end if;
    return query select to_jsonb(t) || jsonb_build_object('amount', t.amount::text)
        from public.bill_allocation t join public.bill b on b.id = t.bill_id
        where t.change_id > since and private.bill_shown(b, v_blind, v_no_total)
          and not private.source_blind(t.source_id, v_blind)
        order by t.change_id limit least(max_rows, 2000);
end $$;

create or replace function public.sf_pull_ledger_lines(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_blind   text[] := private.money_blind();
    v_opening boolean := 'opening_balance' = any (private.hidden_names('party', true));
begin
    if private.current_app_role() is null or not private.has_perm('finance.party_ledger', 'view') then
        return;
    end if;
    return query select to_jsonb(t) || jsonb_build_object('debit', t.debit::text, 'credit', t.credit::text)
        from public.ledger_line t
        where t.change_id > since and not (v_opening and t.source_type = 'opening')
          and not private.source_blind(t.source_id, v_blind)
        order by t.change_id limit least(max_rows, 2000);
end $$;

create or replace function public.sf_pull_cash_lines(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_blind text[] := private.money_blind();
begin
    if private.current_app_role() is null or not private.has_perm('finance.cash_bank_book', 'view') then
        return;
    end if;
    return query select to_jsonb(t) || jsonb_build_object('money_in', t.money_in::text,
                                                          'money_out', t.money_out::text)
        from public.cash_line t where t.change_id > since and not private.source_blind(t.source_id, v_blind)
        order by t.change_id limit least(max_rows, 2000);
end $$;

-- Direct reads are for those nothing is hidden from on that table: a table cannot leave columns out for one user,
-- the pulls can. Restrictive, so it only narrows the read policies above; the pulls run as definer.
create function private.books_open() returns boolean
language sql stable security definer set search_path = '' as $$
    select private.money_blind() = '{}'
       and not (private.hidden_names('payables', true) && array['total', 'paid'])
       and not ('opening_balance' = any (private.hidden_names('party', true)))
$$;
revoke all on function private.books_open() from public, anon;
grant execute on function private.books_open(), private.hidden_names(text, boolean) to authenticated;

do $$
declare
    s record;
begin
    for s in select * from (values
        ('party', $p$cardinality(private.hidden_names('party')) = 0$p$),
        ('quality', $p$cardinality(private.hidden_names('quality')) = 0$p$),
        ('employee', $p$cardinality(private.hidden_names('employee') ) = 0
                        or private.hidden_names('employee') = array['rate']$p$),
        ('employee_pay', $p$not ('rate' = any (private.hidden_names('employee')))$p$),
        ('loom', $p$cardinality(private.hidden_names('loom')) = 0$p$),
        ('expense_head', $p$cardinality(private.hidden_names('expense_head')) = 0$p$),
        ('account', $p$cardinality(private.hidden_names('account')) = 0$p$),
        ('list_item', $p$cardinality(private.hidden_names('list_item')) = 0$p$),
        ('bill', 'private.books_open()'), ('bill_void', 'private.books_open()'),
        ('bill_allocation', 'private.books_open()'), ('ledger_line', 'private.books_open()'),
        ('cash_line', 'private.books_open()'), ('audit_log', 'not private.hides_anything()')
    ) v(tbl, allowed)
    loop
        execute format('create policy %I on public.%I as restrictive for select to authenticated '
                       'using ((select %s))', s.tbl || '_nothing_hidden', s.tbl, s.allowed);
    end loop;
end $$;

-- ---------------------------------------------------------------- writes
create function private.same(a jsonb, b jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if a = b or (a #>> '{}') = (b #>> '{}') then
        return true;
    end if;
    return (a #>> '{}')::numeric = (b #>> '{}')::numeric;
exception when invalid_text_representation then
    return false;
end $$;

-- the rule-locked names of a screen with their level. A required field with no safe default is typed on a new
-- entry even when View only (PD-89). On a new record the app also derives a few values the table insists on (lot
-- number, opening date, speed, list code, quality name): those are taken from it.
create function private.locked(p_screen text, p_new boolean) returns jsonb
language sql stable security definer set search_path = '' as $$
    select coalesce(jsonb_object_agg(split_part(d.key, '.', 2), s.level), '{}')
    from public.field_def d, lateral private.field_state(d.key) s
    where split_part(d.key, '.', 1) = p_screen and s.ruled and s.level <> 'editable'
      and not (p_new and ((d.required and not d.has_default) or d.key = any (array['bora_entry.lot_no',
               'account.opening_date', 'loom.rpm', 'list_item.code', 'quality.quality_name'])))
$$;

-- what the builder is given: locked and unsent hidden values come from the saved row, never from the caller
create function private.clean_row(p_row jsonb, p_old jsonb, p_locked text[], p_hidden text[]) returns jsonb
language sql immutable set search_path = '' as $$
    select (p_row - p_locked)
        || coalesce((select jsonb_object_agg(e.key, e.value) from jsonb_each(coalesce(p_old, '{}')) e
                     where e.key = any (p_locked)
                        or (e.key = any (p_hidden) and coalesce(p_row ->> e.key, '') = '')), '{}')
$$;

create function private.check_row(p_typed jsonb, p_built jsonb, p_locked jsonb, p_new boolean) returns void
language plpgsql set search_path = '' as $$
declare
    k text;
    v_level text;
    v jsonb;
begin
    for k, v_level in select * from jsonb_each_text(p_locked) loop
        v := p_typed -> k;
        continue when v is null or v = 'null';
        continue when (v_level = 'hidden' or p_new) and v in ('""', 'false');
        if not (p_built ? k) or not private.same(v, p_built -> k) then
            perform private.block(k, 'your role cannot change this');
        end if;
    end loop;
end $$;

-- the line of the saved entry that a sent line replaces
create function private.old_line(p_line jsonb, p_before jsonb) returns jsonb
language sql immutable set search_path = '' as $$
    select e.value from jsonb_array_elements(coalesce(p_before, '[]')) e,
           (select k from unnest(array['id', 'lot_id', 'than_id']) with ordinality as t(k, n)
            where coalesce(p_line ->> k, '') <> '' order by n limit 1) m
    where e.value ->> m.k = p_line ->> m.k limit 1
$$;

alter function private.apply_document(text, jsonb, jsonb, jsonb) rename to apply_document_unchecked;
create function private.apply_document(p_type text, ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_new     boolean := p_old is null;
    v_locks   jsonb := private.locked(p_type, p_old is null);
    v_locked  text[];
    v_hidden  text[] := private.doc_hidden(p_type);
    v_data    jsonb;
    v_built   jsonb;
    v_key     text;
    v_line    jsonb;
    v_old     jsonb;
    v_i       integer;
begin
    v_locked := array(select jsonb_object_keys(v_locks));
    v_data := private.clean_row(d, p_old, v_locked, v_hidden);
    foreach v_key in array array['lines', 'beams_in'] loop
        if jsonb_typeof(d -> v_key) = 'array' then
            v_data := jsonb_set(v_data, array[v_key], coalesce((
                select jsonb_agg(private.clean_row(e.value, private.old_line(e.value, p_old -> v_key),
                                                   v_locked, v_hidden) order by e.n)
                from jsonb_array_elements(d -> v_key) with ordinality as e(value, n)), '[]'));
        end if;
    end loop;
    v_built := private.apply_document_unchecked(p_type, ctx, v_data, p_old);
    perform private.check_row(d, v_built -> 'data', v_locks, v_new);
    foreach v_key in array array['lines', 'beams_in'] loop
        if jsonb_typeof(d -> v_key) = 'array' then
            for v_line, v_i in select e.value, e.n from jsonb_array_elements(d -> v_key)
                                   with ordinality as e(value, n) loop
                v_old := v_built -> 'data' -> v_key -> (v_i - 1);
                if v_old is not null then
                    perform private.check_row(v_line, v_old, v_locks, v_new);
                end if;
            end loop;
        end if;
    end loop;
    return v_built;
end $$;

revoke all on function private.same(jsonb, jsonb), private.locked(text, boolean),
    private.clean_row(jsonb, jsonb, text[], text[]), private.check_row(jsonb, jsonb, jsonb, boolean),
    private.old_line(jsonb, jsonb), private.apply_document(text, jsonb, jsonb, jsonb),
    private.apply_document_unchecked(text, jsonb, jsonb, jsonb) from public, anon, authenticated;

-- masters: the same before the posting function sees the payload
alter function private.upsert_master(text, text, text[], text, text, text, jsonb) rename to upsert_master_unchecked;
create function private.upsert_master(p_table text, p_perm text, p_cols text[], p_code text,
                                      p_before text, p_after text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid    uuid := (select auth.uid());
    v_doc    uuid := (payload ->> 'client_doc_id')::uuid;
    v_id     uuid := (payload ->> 'id')::uuid;
    v_old    jsonb;
    v_locks  jsonb;
    v_send   jsonb := payload;
    v_key    text;
    v_level  text;
    v_keep   jsonb;
    v_bad    text;
    v_result jsonb;
begin
    if v_uid is null or private.current_app_role() is null or v_doc is null or v_id is null then
        return private.upsert_master_unchecked(p_table, p_perm, p_cols, p_code, p_before, p_after, payload);
    end if;
    execute format('select to_jsonb(t) from public.%I t where t.id = $1 for update', p_table) into v_old using v_id;
    if v_old is not null and p_table = 'employee' then
        v_old := v_old || coalesce((select jsonb_build_object('rate', p.rate::text)
                                    from public.employee_pay p where p.id = v_id), '{}');
    end if;
    -- a value the caller was never sent is left as it is
    for v_key in select unnest(private.hidden_names(p_table)) loop
        if v_old is not null and coalesce(v_send ->> v_key, '') = '' then
            v_send := v_send - v_key;
        end if;
    end loop;
    v_locks := private.locked(p_table, v_old is null);
    for v_key, v_level in select * from jsonb_each_text(v_locks) loop
        v_keep := case when v_old is not null then v_old -> v_key
                       when v_key = 'party_type' then to_jsonb('Company'::text)
                       when v_key = 'opening_balance' then to_jsonb('0'::text)
                       when v_key in ('tana_crimp_pct', 'bana_crimp_pct', 'wastage_pct')
                           then to_jsonb(private.setting(v_key)) end;
        if v_send ? v_key and v_send -> v_key <> 'null'
           and not (v_level = 'hidden' and v_send -> v_key in ('""', 'false'))
           and (v_keep is null or not private.same(v_send -> v_key, v_keep))
           and not (v_old is null and v_send -> v_key in ('""', 'false', '[]')) then
            v_bad := coalesce(v_bad, v_key);
        end if;
        v_send := v_send - v_key;
        if v_old is null and v_keep is not null then
            v_send := v_send || jsonb_build_object(v_key, v_keep);
        end if;
    end loop;
    if v_bad is not null then
        v_result := private.claim_doc(v_doc, 'sf_upsert_' || p_table, v_uid);
        if v_result is not null then
            return v_result;
        end if;
        v_result := jsonb_build_object('status', 'rejected', 'reason', v_bad || ': your role cannot change this');
        perform private.finish_doc(v_doc, v_result);
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'upsert_rejected', p_table, v_id::text, jsonb_build_object('field', v_bad));
        return v_result;
    end if;
    return private.upsert_master_unchecked(p_table, p_perm, p_cols, p_code, p_before, p_after, v_send);
end $$;
revoke all on function private.upsert_master(text, text, text[], text, text, text, jsonb),
    private.upsert_master_unchecked(text, text, text[], text, text, text, jsonb) from public, anon, authenticated;

-- a rule may widen or narrow who sets pay, as it does who sees it (PD-53)
create or replace function private.employee_before(payload jsonb, old jsonb) returns text
language sql security definer set search_path = '' as $$
    select case when payload ->> 'rate' is not null
                 and (select s.level from private.field_state('employee.rate') s) <> 'editable'
                then 'PERM: role may not set pay rates' end
$$;
