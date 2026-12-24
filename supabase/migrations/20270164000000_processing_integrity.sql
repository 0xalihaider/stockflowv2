-- PC-17 (PRD v3 Part 18; INV-R10, INV-R11, BR-93): processing and packed-lot checks.
-- Keep in step with services/reconciliation.py.

create function private.check_processing_per_issue() returns jsonb
language sql stable set search_path = '' as $$
    with issues as (
        select i.id, i.doc_no, (i.data ->> 'meters')::numeric as sent,
               coalesce((select sum(m.quantity) from public.stock_movement m
                          where m.place = 'at_processor' and m.issue_id = i.id), 0) as still,
               coalesce(sum((r.data ->> 'good_m')::numeric + (r.data ->> 'rejected_m')::numeric
                            + (r.data ->> 'returned')::numeric + (r.data ->> 'fents')::numeric
                            + (r.data ->> 'loss')::numeric), 0) as out,
               coalesce(bool_or((r.data ->> 'close')::boolean), false) as closed
          from public.document i
          left join public.document r on r.doc_type = 'process_receipt' and r.status = 'active'
               and r.data ->> 'issue_id' = i.id::text
         where i.doc_type = 'process_issue' and i.status = 'active'
         group by i.id
    ), found as (
        select private.finding('INV-R10', doc_no || ' does not add up',
                   private.records('document', id::text, doc_no), private.txt(sent - out - still) || ' m',
                   sent - out - still) as f
          from issues where sent - out - still > 0
        union all
        select private.finding('INV-R10', doc_no || ' is closed but still holds cloth',
                   private.records('document', id::text, doc_no), private.txt(still) || ' m', still)
          from issues where closed and still <> 0
    )
    select coalesce(jsonb_agg(f), '[]') from found
$$;

create function private.check_packed_lots() returns jsonb
language sql stable set search_path = '' as $$
    with docs as (
        select id, doc_no, doc_type, data from public.document
         where doc_type in ('process_receipt', 'inhouse_packing', 'unpack') and status = 'active'
    ), sums as (
        select id, doc_no, (data ->> 'meters')::numeric - (data ->> 'pieces')::numeric
                   * (data ->> 'piece_length_m')::numeric - (data ->> 'fents')::numeric
                   - (data ->> 'loss')::numeric as gap
          from docs
         where doc_type = 'inhouse_packing' or (doc_type = 'unpack' and (data ->> 'repack')::boolean)
    ), lots as (
        select d.id, d.doc_no, l.value ->> 'lot_no' as lot_no, l.value ->> 'unit' as unit,
               (l.value ->> 'quantity')::numeric - coalesce((
                   select sum(m.quantity) from public.stock_movement m
                    where m.source_id = d.id
                      and coalesce(m.printed_lot_id, m.packed_lot_id, m.fent_lot_id) = (l.value ->> 'id')::uuid), 0)
                   as gap
          from docs d, jsonb_array_elements(coalesce(d.data -> 'lots', '[]')) l
    ), found as (
        select private.finding('INV-R11', doc_no || ' does not add up',
                   private.records('document', id::text, doc_no), private.txt(gap) || ' m', gap) as f
          from sums where gap <> 0
        union all
        select private.finding('INV-R11', format('lot %s differs from %s', lot_no, doc_no),
                   private.records('document', id::text, doc_no), private.txt(gap) || ' ' || unit, gap)
          from lots where gap <> 0
    )
    select coalesce(jsonb_agg(f), '[]') from found
$$;

revoke all on function private.check_processing_per_issue(), private.check_packed_lots()
    from public, anon, authenticated;

insert into private.integrity_check (position, key, title, fields, fn)
select v.position, v.key, v.title, c.fields, v.fn
  from (values (16, 'processing_per_issue', 'Cloth sent for processing is all accounted for',
                'check_processing_per_issue'),
               (17, 'packed_lots', 'Packed lots against their entries', 'check_packed_lots')
       ) v(position, key, title, fn)
 cross join (select fields from private.integrity_check where key = 'stock_never_negative') c;
