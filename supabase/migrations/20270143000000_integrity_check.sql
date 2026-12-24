-- PF-18 (PRD Part 14 §10.7, Part 18; BR-93, SYNC-32): the Integrity Check on the server, nightly and on demand.
-- Read only: the checks are stable functions, so they cannot write. Each is the twin of a check in
-- services/reconciliation.py and returns a JSON array of findings; a later step adds its own function and one row
-- in private.integrity_check. Only the run's result is stored, and only downloads reach it.

create table public.integrity_run (
    id        uuid primary key default gen_random_uuid(),
    run_at    timestamptz not null default now(),
    origin    text not null check (origin in ('nightly', 'demand')),
    run_by    uuid,
    passed    boolean not null,
    results   jsonb not null,
    change_id bigint not null default nextval('public.change_seq')
);
create index integrity_run_change_idx on public.integrity_run (change_id);
alter table public.integrity_run enable row level security;
revoke all on public.integrity_run from anon, authenticated;

create table private.integrity_check (
    position integer primary key,
    key      text not null unique,
    title    text not null,
    fields   text[] not null default '{}',  -- Field Visibility keys the figures come from
    fn       text not null                  -- a function private.<fn>() returns jsonb
);

create function private.finding(p_rule text, p_subject text, p_records jsonb default '[]',
                                p_figures text default '', p_difference numeric default null) returns jsonb
language sql immutable set search_path = '' as $$
    select jsonb_build_object('rule', p_rule, 'subject', p_subject, 'records', p_records,
                              'figures', p_figures, 'difference', p_difference::text)
$$;

create function private.records(p_kind text, p_id text, p_label text) returns jsonb
language sql immutable set search_path = '' as $$
    select jsonb_build_array(jsonb_build_object('kind', p_kind, 'id', p_id, 'label', coalesce(p_label, p_id)))
$$;

create function private.beam_no(p_beam uuid) returns text
language sql stable set search_path = '' as $$
    select b.value ->> 'beam_no' from public.document d
     cross join jsonb_array_elements(coalesce(d.data -> 'beams', '[]')) b
     where d.doc_type in ('sizing_output', 'client_beams') and d.status = 'active' and b.value ->> 'id' = p_beam::text
     limit 1
$$;

create function private.check_stock_negative() returns jsonb
language sql stable set search_path = '' as $$
    with g as (
        select place, lot_id, beam_id, than_id, waste_source, printed_lot_id, packed_lot_id, fent_lot_id,
               unit, sum(quantity) as total
          from public.stock_movement
         group by place, lot_id, beam_id, than_id, waste_source, sizing_input_id, owner, owner_party_id, unit,
                  printed_lot_id, packed_lot_id, fent_lot_id, issue_id, sale_id
        having sum(quantity) < 0),
    named as (
        select g.*,
               case when beam_id is not null then 'beam' when than_id is not null then 'than'
                    when lot_id is not null then 'yarn_lot' else place end as kind,
               coalesce(beam_id::text, than_id::text, lot_id::text, printed_lot_id::text, packed_lot_id::text,
                        fent_lot_id::text, waste_source) as item,
               case when beam_id is not null then private.beam_no(beam_id)
                    when than_id is not null then (select d.doc_no from public.document d where d.id = g.than_id)
                    when lot_id is not null then
                        (select l.value ->> 'lot_no' from public.document d
                          cross join jsonb_array_elements(coalesce(d.data -> 'lines', '[]')) l
                          where d.doc_type in ('bora_entry', 'beam_finish') and d.status = 'active'
                            and l.value ->> 'id' = g.lot_id::text limit 1) end as label
          from g)
    select coalesce(jsonb_agg(private.finding('INV-05',
        format('%s %s is below zero', place, coalesce(label, item)), private.records(kind, item, label),
        format('%s %s', total, unit), total)), '[]')
      from named
$$;

create function private.check_stock_sources() returns jsonb
language sql stable set search_path = '' as $$
    with rules(rule, places, allowed) as (values
        ('INV-R1', array['tana_store', 'bana_store'],
         array['bora', 'sizing_in', 'sizing_out', 'production', 'beam_finished', 'doffing', 'adjustment']),
        ('INV-R2', array['at_sizing'], array['sizing_in', 'sizing_out', 'adjustment']),
        ('INV-R3', array['on_loom_bana'], array['production', 'doffing', 'beam_finished', 'bana_issue']),
        ('INV-R4', array['beams_ready', 'on_loom'],
         array['sizing_out', 'beam_load', 'beam_finished', 'production', 'doffing', 'adjustment']),
        ('INV-R5', array['grey_cloth'], array['doffing', 'sale', 'return', 'delivery', 'adjustment']),
        ('INV-R6', array['waste'],
         array['sizing_out', 'beam_finished', 'production', 'doffing', 'waste_sale', 'adjustment']))
    select coalesce(jsonb_agg(private.finding(r.rule,
        format('%s: %s may not change %s', m.source_no, m.source_type, m.place),
        private.records('document', m.source_id::text, m.source_no))), '[]')
      from rules r join public.stock_movement m
        on m.place = any (r.places) and not m.source_type = any (r.allowed)
$$;

create function private.check_one_doffing() returns jsonb
language sql stable set search_path = '' as $$
    with doffed as (
        select than_id, count(*) as n from public.stock_movement m
         where source_type = 'doffing' and place = 'grey_cloth' and reverses_id is null
           and not exists (select 1 from public.stock_movement r where r.reverses_id = m.id)
         group by than_id having count(*) > 1)
    select coalesce(jsonb_agg(private.finding('INV-R8',
        format('than %s was doffed %s times', coalesce(d.doc_no, x.than_id::text), x.n),
        private.records('than', x.than_id::text, d.doc_no))), '[]')
      from doffed x left join public.document d on d.id = x.than_id
$$;

create function private.check_beam_length() returns jsonb
language sql stable set search_path = '' as $$
    with beams as (
        select b.value ->> 'id' as id, b.value ->> 'beam_no' as beam_no, (b.value ->> 'length')::numeric as length
          from public.document d cross join jsonb_array_elements(coalesce(d.data -> 'beams', '[]')) b
         where d.doc_type in ('sizing_output', 'client_beams') and d.status = 'active'),
    held as (
        select beam_id::text as id,
               coalesce(sum(quantity) filter (where place = 'beams_ready'), 0) as ready,
               coalesce(sum(quantity) filter (where place = 'on_loom'), 0) as meters
          from public.stock_movement where place in ('beams_ready', 'on_loom') group by beam_id),
    s as (
        select beams.*, coalesce(held.ready, 0) as ready, coalesce(held.meters, 0) as meters
          from beams left join held using (id)),
    found as (
        select private.finding('INV-R4',
                   case when ready not in (0, 1) then format('beam %s is ready %s times', beam_no, ready)
                        else format('beam %s is ready and on a loom', beam_no) end,
                   private.records('beam', id, beam_no)) as f
          from s where ready not in (0, 1) or (ready = 1 and meters <> 0)
        union all
        select private.finding('INV-R4', format('beam %s holds more meters than it was made with', beam_no),
                   private.records('beam', id, beam_no), format('%s m, length %s m', meters, length), meters - length)
          from s where meters > length
        union all
        select private.finding('INV-R4', format('beam %s has stock but no Sizing Output', id),
                   private.records('beam', id, null))
          from held where (ready + meters) <> 0 and not exists (select 1 from beams b where b.id = held.id))
    select coalesce(jsonb_agg(f), '[]') from found
$$;

create function private.check_grey_cloth() returns jsonb
language sql stable set search_path = '' as $$
    with moves as (
        select m.quantity, m.source_id, m.source_no, d.id is not null as known
          from public.stock_movement m
          left join public.document d
            on d.id = m.than_id and d.doc_type = 'doffing' and d.status = 'active'
         where m.place = 'grey_cloth'),
    sums as (
        select coalesce(sum(quantity), 0) as by_place, coalesce(sum(quantity) filter (where known), 0) as by_than
          from moves)
    select case when by_place = by_than then '[]'::jsonb else jsonb_build_array(private.finding('INV-R5',
        'grey cloth by place and by than are not the same',
        coalesce((select jsonb_agg(distinct jsonb_build_object('kind', 'document', 'id', source_id,
                                                               'label', source_no))
                    from moves where not known), '[]'),
        format('%s m by place, %s m by than', by_place, by_than), by_place - by_than)) end
      from sums
$$;

create function private.check_reversals() returns jsonb
language sql stable set search_path = '' as $$
    with bad(tbl, source_id, source_no) as (
        select 'stock_movement', r.source_id, r.source_no from public.stock_movement r
          left join public.stock_movement o on o.id = r.reverses_id
         where r.reverses_id is not null and (o.id is null or r.quantity <> -o.quantity)
        union all
        select 'ledger_line', r.source_id, r.source_no from public.ledger_line r
          left join public.ledger_line o on o.id = r.reverses_id
         where r.reverses_id is not null and (o.id is null or r.debit <> o.credit or r.credit <> o.debit)
        union all
        select 'cash_line', r.source_id, r.source_no from public.cash_line r
          left join public.cash_line o on o.id = r.reverses_id
         where r.reverses_id is not null and (o.id is null or r.money_in <> o.money_out or r.money_out <> o.money_in)
        union all
        select 'worker_line', r.source_id, r.source_no from public.worker_line r
          left join public.worker_line o on o.id = r.reverses_id
         where r.reverses_id is not null and (o.id is null or r.amount <> -o.amount)
        union all
        select 'bill_allocation', r.source_id, r.source_no from public.bill_allocation r
          left join public.bill_allocation o on o.id = r.reverses_id
         where r.reverses_id is not null and (o.id is null or r.amount <> -o.amount))
    -- one reversal per line is already a unique constraint on every book
    select coalesce(jsonb_agg(private.finding('INV-R9',
        format('%s: a reversal in %s does not cancel its original', source_no, tbl),
        private.records('document', source_id::text, source_no))), '[]')
      from bad
$$;

create function private.check_bill_paid() returns jsonb
language sql stable set search_path = '' as $$
    with paid as (
        select b.source_id, b.bill_no, b.total,
               coalesce((select sum(a.amount) from public.bill_allocation a where a.bill_id = b.id), 0) as paid,
               case when exists (select 1 from public.bill_void v where v.bill_id = b.id) then 0 else b.total end
                   as top
          from public.bill b),
    found as (
        select private.finding('FIN-E4 bill', format('%s: paid is outside the bill', bill_no),
                   private.records('document', source_id::text, bill_no),
                   format('paid %s of %s', paid, total), paid - top) as f
          from paid where paid < 0 or paid > top
        union all
        select private.finding('FIN-E4 bill', format('%s: paid on a bill that does not count', a.source_no),
                   private.records('document', a.source_id::text, a.source_no))
          from public.bill_allocation a where not exists (select 1 from public.bill b where b.id = a.bill_id))
    select coalesce(jsonb_agg(f), '[]') from found
$$;

create function private.check_bill_ledger() returns jsonb
language sql stable set search_path = '' as $$
    with billed as (
        select b.source_id, b.party_id, b.direction, max(b.bill_no) as bill_no,
               sum(case when exists (select 1 from public.bill_void v where v.bill_id = b.id) then 0
                        else b.total end) as total
          from public.bill b group by b.source_id, b.party_id, b.direction),
    posted as (
        select billed.*,
               coalesce((select sum(case billed.direction when 'payable' then l.credit - l.debit
                                                          else l.debit - l.credit end)
                           from public.ledger_line l
                          where l.source_id = billed.source_id and l.party_id = billed.party_id
                            and l.source_type in ('bora', 'sizing_bill', 'purchase_bill', 'expense',
                                                  'sales_invoice', 'conversion_bill', 'waste_sale')), 0) as ledger
          from billed)
    select coalesce(jsonb_agg(private.finding('FIN-E4 ledger',
        format('%s: the bill and the party ledger differ', bill_no),
        private.records('document', source_id::text, bill_no),
        format('bills %s, ledger %s', total, ledger), total - ledger)), '[]')
      from posted where ledger <> total
$$;

create function private.check_money_accounts() returns jsonb
language sql stable set search_path = '' as $$
    select coalesce(jsonb_agg(private.finding('FIN-E4 account', format('%s: money on an unknown account', source_no),
        private.records('document', source_id::text, source_no))), '[]')
      from public.cash_line c where not exists (select 1 from public.account a where a.id = c.account_id)
$$;

insert into private.integrity_check (position, key, title, fields, fn)
select v.position, v.key, v.title,
       case v.figures
           when 'quantities' then array['movement_history.quantity', 'yarn_stock.balance', 'beam_stock.meters_left',
                                        'grey_cloth_stock.meters', 'waste_stock.balance']
           when 'amounts' then array['payables.total', 'payables.paid', 'payment.amount', 'bora_entry.bill_total',
                                     'sizing_output.bill', 'job_work_delivery.amount', 'waste_sale.amount',
                                     'debit_note.amount']
           when 'beam' then array['beam_stock.length', 'beam_stock.meters_left']
           when 'cloth' then array['grey_cloth_stock.meters']
           else '{}'::text[] end,
       v.fn
from (values
    (1, 'stock_never_negative', 'Stock never negative', 'quantities', 'check_stock_negative'),
    (2, 'stock_sources', 'Stock changed only by its own entries', '', 'check_stock_sources'),
    (3, 'one_doffing_per_than', 'Every than is doffed once', '', 'check_one_doffing'),
    (4, 'beam_length', 'Beams against their length', 'beam', 'check_beam_length'),
    (5, 'grey_cloth', 'Grey cloth by place and by than', 'cloth', 'check_grey_cloth'),
    (6, 'reversals', 'Cancelled and edited entries add to zero', '', 'check_reversals'),
    (7, 'bill_paid', 'Bills paid within their total', 'amounts', 'check_bill_paid'),
    (8, 'bill_ledger', 'Bills agree with the party ledger', 'amounts', 'check_bill_ledger'),
    (9, 'money_accounts', 'Cash and bank accounts', '', 'check_money_accounts')
) v(position, key, title, figures, fn);

create function private.run_integrity(p_origin text, p_user uuid) returns public.integrity_run
language plpgsql security definer set search_path = '' as $$
declare
    c         private.integrity_check;
    v_found   jsonb;
    v_results jsonb := '[]';
    v_passed  boolean := true;
    v_run     public.integrity_run;
begin
    perform pg_advisory_xact_lock(hashtext('stockflow.posting'));  -- the books hold still while they are read
    for c in select * from private.integrity_check order by position loop
        begin
            execute format('select private.%I()', c.fn) into v_found;
        exception when others then  -- unreadable data must show as a failed check, not end the run
            v_found := jsonb_build_array(private.finding(c.key, format('this check could not run (%s)', sqlstate)));
        end;
        v_passed := v_passed and v_found = '[]'::jsonb;
        v_results := v_results || jsonb_build_object('key', c.key, 'title', c.title, 'fields', to_jsonb(c.fields),
                                                     'findings', v_found);
    end loop;
    insert into public.integrity_run (origin, run_by, passed, results)
    values (p_origin, p_user, v_passed, v_results) returning * into v_run;
    return v_run;
end $$;

-- a run as the caller may see it: figures that come from a field hidden for them are taken out
create function private.shown_run(r public.integrity_run) returns jsonb
language sql stable security definer set search_path = '' as $$
    select to_jsonb(r) || jsonb_build_object('results', coalesce((
        select jsonb_agg(
            case when exists (select 1 from jsonb_array_elements_text(c.value -> 'fields') f,
                                     lateral private.field_state(f) s where s.level = 'hidden')
                 then c.value || jsonb_build_object('findings', coalesce((
                     select jsonb_agg(x.value || '{"figures": "", "difference": null}' order by x.n)
                       from jsonb_array_elements(c.value -> 'findings') with ordinality x(value, n)), '[]'))
                 else c.value end order by c.n)
          from jsonb_array_elements(r.results) with ordinality c(value, n)), '[]'))
$$;

revoke all on function private.finding(text, text, jsonb, text, numeric), private.records(text, text, text),
    private.beam_no(uuid), private.check_stock_negative(), private.check_stock_sources(), private.check_one_doffing(),
    private.check_beam_length(), private.check_grey_cloth(), private.check_reversals(), private.check_bill_paid(),
    private.check_bill_ledger(), private.check_money_accounts(), private.run_integrity(text, uuid),
    private.shown_run(public.integrity_run) from public, anon, authenticated;

create function public.sf_run_integrity_check() returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    if private.current_app_role() is null or not private.has_perm('admin.integrity_check', 'view') then
        raise exception 'PERM: your role cannot run the Integrity Check' using errcode = '42501';
    end if;
    return private.shown_run(private.run_integrity('demand', (select auth.uid())));
end $$;

create function public.sf_pull_integrity_runs(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
begin
    if private.current_app_role() is null or not private.has_perm('admin.integrity_check', 'view') then
        return;
    end if;
    return query select private.shown_run(t) from public.integrity_run t
        where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

revoke all on function public.sf_run_integrity_check(), public.sf_pull_integrity_runs(bigint, integer)
    from public, anon;
grant execute on function public.sf_run_integrity_check(), public.sf_pull_integrity_runs(bigint, integer)
    to authenticated;

-- nightly at 02:00 Pakistan time, where the server has pg_cron; without it the run is on demand only
do $$
begin
    if exists (select 1 from pg_available_extensions where name = 'pg_cron') then
        begin
            create extension if not exists pg_cron;
            perform cron.schedule('stockflow-integrity', '0 21 * * *',
                                  $job$select private.run_integrity('nightly', null)$job$);
        exception when others then
            raise notice 'nightly Integrity Check not scheduled: %', sqlerrm;
        end;
    end if;
end $$;
