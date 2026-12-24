-- P6R-05 (BR-01, FIN-60, SYNC-31, INV-E1, F-41, PD-47): the Worker Ledger, the fourth book. Append-only,
-- written only by server functions. `amount` is signed by its effect: positive = we owe the worker more.

create table public.worker_line (
    id             uuid primary key,
    entry_date     date not null,
    employee_id    uuid not null references public.employee (id),
    kind           text not null check (kind in ('opening', 'earned', 'adjustment', 'advance', 'loan', 'paid', 'deduction', 'write_off')),
    amount         numeric not null check (amount <> 0 and amount > '-Infinity' and amount < 'Infinity'),
    source_type    text not null check (length(source_type) > 0),
    source_id      uuid not null,
    source_no      text not null,
    source_version integer not null default 1 check (source_version > 0),
    reverses_id    uuid unique references public.worker_line (id),
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq'),
    -- earned and write-off add, advance, loan, paid and deduction subtract; a reversal is the other way round
    check (kind in ('opening', 'adjustment')
           or (amount > 0) = ((kind in ('earned', 'write_off')) = (reverses_id is null)))
);
create index worker_line_employee_idx on public.worker_line (employee_id, entry_date);
create index worker_line_source_idx on public.worker_line (source_id);
create index worker_line_change_id_idx on public.worker_line (change_id);
create trigger worker_line_append_only before update or delete on public.worker_line
    for each row execute function private.book_is_append_only();
create trigger worker_line_no_truncate before truncate on public.worker_line
    for each statement execute function private.book_is_append_only();
create trigger worker_line_change_id before insert on public.worker_line
    for each row execute function private.stamp_change_id();
create trigger worker_line_month_open before insert on public.worker_line
    for each row execute function private.check_month_open('entry_date');
alter table public.worker_line enable row level security;
revoke all on public.worker_line from anon, authenticated;
grant select on public.worker_line to authenticated;
-- pay is hidden without view_salaries, whatever the page grant says (PERM-09)
create policy worker_line_read on public.worker_line for select to authenticated
    using ((select private.has_flag('view_salaries')) and (select private.has_perm('payroll.worker_ledger', 'view')));

-- F-41, never stored
create view public.worker_balance with (security_invoker = true) as
    select employee_id, sum(amount) as balance from public.worker_line group by employee_id;
revoke all on public.worker_balance from anon, authenticated;
grant select on public.worker_balance to authenticated;

create function private.post_worker(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.worker_line
    select * from jsonb_populate_record(null::public.worker_line, private.line_row(ctx, 'worker_line', p_number) || line)
    returning id
$$;
revoke all on function private.post_worker(jsonb, integer, jsonb) from public, anon, authenticated;

create function public.sf_pull_worker_lines(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('amount', t.amount::text) from public.worker_line t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_worker_lines(bigint, integer) from public, anon;
grant execute on function public.sf_pull_worker_lines(bigint, integer) to authenticated;

-- 20270107's reverse_source with the fourth book added; its amount takes the `else` branch (negated)
create or replace function private.reverse_source(ctx jsonb, p_reason text, p_required boolean default true) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_post   uuid := (ctx ->> 'post_id')::uuid;
    v_source uuid := (ctx ->> 'source_id')::uuid;
    v_common jsonb;
    v_table  text;
    v_row    jsonb;
    v_count  integer := 0;
    v_bill   record;
    v_pass   record;
    n        integer := 0;
begin
    v_common := jsonb_build_object('created_by', ctx ->> 'user_id', 'created_at', now(), 'change_id', 0,
                                   'source_version', coalesce((ctx ->> 'version')::integer, 1));
    foreach v_table in array array['stock_movement', 'ledger_line', 'cash_line', 'worker_line', 'bill_allocation'] loop
        for v_row in execute format(
            'select to_jsonb(t) from public.%1$I t where t.source_id = $1 and t.reverses_id is null and not exists '
            '(select 1 from public.%1$I r where r.reverses_id = t.id) order by t.change_id for update', v_table)
            using v_source
        loop
            v_row := v_row || v_common || jsonb_build_object(
                'id', md5((v_row ->> 'id') || '|rev|' || v_post::text)::uuid, 'reverses_id', v_row ->> 'id')
                || case v_table
                    when 'stock_movement' then jsonb_build_object('quantity', -(v_row ->> 'quantity')::numeric)
                    when 'ledger_line' then jsonb_build_object('debit', v_row -> 'credit', 'credit', v_row -> 'debit')
                    when 'cash_line' then jsonb_build_object('money_in', v_row -> 'money_out',
                                                             'money_out', v_row -> 'money_in')
                    else jsonb_build_object('amount', -(v_row ->> 'amount')::numeric) end;
            execute format('insert into public.%1$I select * from jsonb_populate_record(null::public.%1$I, $1)',
                           v_table) using v_row;
            v_count := v_count + 1;
        end loop;
    end loop;

    for v_bill in select b.id from public.bill b where b.source_id = v_source
                  and not exists (select 1 from public.bill_void v where v.bill_id = b.id)
                  order by b.id for update
    loop
        if (select coalesce(sum(a.amount), 0) from public.bill_allocation a
            where a.bill_id = v_bill.id and a.source_type <> 'advance') <> 0 then
            raise exception 'the bill is already paid by another entry' using errcode = '23514';
        end if;
        -- an advance used on this bill goes back to its payment
        for v_row in select to_jsonb(a) from public.bill_allocation a where a.bill_id = v_bill.id
                     and a.source_type = 'advance' and a.reverses_id is null and not exists
                     (select 1 from public.bill_allocation r where r.reverses_id = a.id) order by a.id
        loop
            insert into public.bill_allocation select * from jsonb_populate_record(null::public.bill_allocation,
                v_row || jsonb_build_object('id', md5((v_row ->> 'id') || '|rev|' || v_post::text)::uuid,
                    'reverses_id', v_row ->> 'id', 'amount', -(v_row ->> 'amount')::numeric,
                    'created_by', ctx ->> 'user_id', 'created_at', now(), 'change_id', 0));
        end loop;
        n := n + 1;
        insert into public.bill_void (id, bill_id, void_date, reason, created_by)
        values (md5(v_bill.id::text || '|void|' || v_post::text)::uuid, v_bill.id, (ctx ->> 'date')::date, p_reason,
                (ctx ->> 'user_id')::uuid);
    end loop;
    v_count := v_count + n;

    n := 0;
    for v_pass in select g.id from public.gatepass g where g.source_id = v_source
                  and not exists (select 1 from public.gatepass_event e where e.gatepass_id = g.id and e.kind = 'voided')
                  order by g.id
    loop
        n := n + 1;
        insert into public.gatepass_event (id, gatepass_id, kind, at, reason, created_by)
        values (md5(v_pass.id::text || '|voided|' || v_post::text)::uuid, v_pass.id, 'voided', now(), p_reason,
                (ctx ->> 'user_id')::uuid);
    end loop;

    if p_required and v_count + n = 0 then
        raise exception 'nothing left to cancel' using errcode = '23514';
    end if;
end $$;
