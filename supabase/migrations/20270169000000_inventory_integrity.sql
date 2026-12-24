-- IV-20 (PRD v3 Part 18; INV-R1, INV-R6, INV-R13, BR-93): moves between places lose nothing.
-- Keep in step with services/reconciliation.py (moves_net).

create function private.check_moves_net() returns jsonb
language sql stable set search_path = '' as $$
    with s as (
        select d.id, d.doc_no, d.doc_type,
               coalesce((select sum(m.quantity) from public.stock_movement m where m.source_id = d.id), 0)
               - case d.doc_type
                     when 'use_change' then 0
                     when 'than_tool' then -(d.data ->> 'cut_loss')::numeric
                     else case when d.data ->> 'action' = 'reuse' then 0 else -(d.data ->> 'lbs')::numeric end
                 end as gap
          from public.document d
         where d.doc_type in ('use_change', 'than_tool', 'waste_disposal') and d.status = 'active'
    )
    select coalesce(jsonb_agg(private.finding(case doc_type when 'waste_disposal' then 'INV-R6' else 'INV-R1' end,
               doc_no || ' does not add up', private.records('document', id::text, doc_no), private.txt(gap), gap)),
               '[]')
      from s where gap <> 0
$$;
revoke all on function private.check_moves_net() from public, anon, authenticated;

insert into private.integrity_check (position, key, title, fields, fn)
select 18, 'moves_net', 'Moves between places lose nothing', fields, 'check_moves_net'
  from private.integrity_check where key = 'stock_never_negative';
