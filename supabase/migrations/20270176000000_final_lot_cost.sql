-- FIN-55, PD-78 (PRD Part 10 §6.9; F-46): processed-lot cost from the final grey cost once the months are locked,
-- worked out when read (services/ops/final_cost.py), and the provisional mark on a sale's cost.
create function private.than_per_m(p_than uuid) returns numeric
language sql stable security definer set search_path = '' as $$
    select coalesce(private.locked_cost(t.doc_date),
        case when exists (select 1 from public.document o where o.doc_type = 'opening_than' and o.status = 'active'
                            and (o.id = p_than or position(p_than::text in o.data::text) > 0))
             then (t.data ->> 'cost')::numeric / (t.data ->> 'meters')::numeric end)
      from private.than_docs t where t.id = p_than and t.status = 'active'
$$;

create function private.lot_unit_meters(p_kind text, p_doc uuid, p_unit text) returns numeric
language sql stable security definer set search_path = '' as $$
    select case when p_kind = 'fent' or p_unit = 'm' then 1 else private.meters_per_unit(p_doc, p_unit) end
$$;

create function private.lot_per_m(p_item uuid, p_seen uuid[] default '{}') returns numeric
language plpgsql stable security definer set search_path = '' as $$
declare
    v_lot   record;
    v_doc   public.document;
    v_issue public.document;
    v_line  jsonb;
    v_per   numeric;
    v_value numeric := 0;
    v_out   numeric;
    v_used  numeric;
    v_extra numeric;
    v_closed boolean;
begin
    if exists (select 1 from private.than_docs t where t.id = p_item) then
        return private.than_per_m(p_item);
    end if;
    select * into v_lot from private.processed_lot where id = p_item;
    if not found or p_item = any (p_seen) then
        return null;
    end if;
    p_seen := p_seen || p_item;
    select * into v_doc from public.document where id = v_lot.doc_id;
    if v_doc.doc_type = 'unpack' then
        v_per := private.lot_per_m((v_doc.data ->> 'lot_id')::uuid, p_seen);
        if v_per is null or not coalesce((v_doc.data ->> 'repack')::boolean, false) then
            return v_per;
        end if;
        v_out := (v_doc.data ->> 'pieces')::numeric * (v_doc.data ->> 'piece_length_m')::numeric
            + (v_doc.data ->> 'fents')::numeric;
        return (v_per * (v_doc.data ->> 'meters')::numeric
            + coalesce((v_doc.data ->> 'material_cost')::numeric, 0)) / nullif(v_out, 0);
    elsif v_doc.doc_type = 'than_tool' then
        return private.than_per_m((v_lot.sources -> 0 ->> 'than_id')::uuid);
    elsif v_doc.doc_type = 'opening_lot' then
        return v_lot.cost_per_unit / private.lot_unit_meters(v_lot.kind, v_lot.doc_id, v_lot.unit);
    elsif v_doc.doc_type = 'process_receipt' then
        select * into v_issue from public.document where id = (v_doc.data ->> 'issue_id')::uuid and status = 'active';
    else
        v_issue := v_doc;  -- in-house packing names its cloth itself
    end if;
    for v_line in select value from jsonb_array_elements(v_issue.data -> 'lines') loop
        v_per := private.lot_per_m((v_line ->> 'item_id')::uuid, p_seen);
        if v_per is null then
            return null;
        end if;
        v_value := v_value + v_per * (v_line ->> 'meters')::numeric;
    end loop;
    if v_doc.doc_type = 'inhouse_packing' then
        v_out := (v_doc.data ->> 'meters_used')::numeric + (v_doc.data ->> 'fents')::numeric;
        return (v_value + coalesce((v_doc.data ->> 'material_cost')::numeric, 0)) / nullif(v_out, 0);
    end if;
    v_closed := exists (select 1 from public.document r where r.doc_type = 'process_receipt' and r.status = 'active'
                           and r.data ->> 'issue_id' = v_issue.id::text and (r.data ->> 'close')::boolean);
    -- F-46: a closed issue has one cost for all its lots
    select sum((r.data ->> 'good_m')::numeric + (r.data ->> 'rejected_m')::numeric + (r.data ->> 'fents')::numeric),
           sum(coalesce((r.data ->> 'loss')::numeric, 0)),
           sum((r.data ->> case when v_closed then 'bill' else 'charge' end)::numeric
               - coalesce((r.data ->> 'claim_amount')::numeric, 0))
      into v_out, v_used, v_extra
      from public.document r
     where r.doc_type = 'process_receipt' and r.status = 'active' and r.data ->> 'issue_id' = v_issue.id::text
       and (v_closed or r.id = v_doc.id);
    return (v_value / (v_issue.data ->> 'meters')::numeric * (v_out + v_used) + v_extra) / nullif(v_out, 0);
end $$;

create function private.sale_cost_is_final(p_lines jsonb) returns boolean
language sql stable security definer set search_path = '' as $$
    select coalesce(bool_and(case split_part(l ->> 'item', '|', 1)
               when 'grey' then private.than_per_m(split_part(l ->> 'item', '|', 2)::uuid) is not null
               when 'printed' then private.lot_per_m(split_part(l ->> 'item', '|', 2)::uuid) is not null
               when 'packed' then private.lot_per_m(split_part(l ->> 'item', '|', 2)::uuid) is not null
               when 'fent' then private.lot_per_m(split_part(l ->> 'item', '|', 2)::uuid) is not null
               else true end), true)
      from jsonb_array_elements(p_lines) l
$$;

revoke all on function private.than_per_m(uuid), private.lot_unit_meters(text, uuid, text),
    private.lot_per_m(uuid, uuid[]), private.sale_cost_is_final(jsonb) from public, anon, authenticated;

do $mig$
declare
    s     record;
    v_src text;
begin
    for s in select * from (values
        ('private.sale_item(text,text)',
         $a$cost := nullif(v_lot.cost_per_unit::text, '')::numeric;$a$,
         $b$cost := coalesce(round(private.lot_per_m(p_item::uuid)
                                   * private.lot_unit_meters(v_lot.kind, v_lot.doc_id, v_lot.unit), 6),
                             nullif(v_lot.cost_per_unit::text, '')::numeric);$b$),
        ('private.doc_sale(jsonb,jsonb,text)',
         $a$'cost_of_goods', case when v_costed then private.txt(v_cost) end,$a$,
         $b$'cost_of_goods', case when v_costed then private.txt(v_cost) end,
        'cost_note', case when v_costed then
            case when private.sale_cost_is_final(v_lines) then 'final' else 'provisional' end end,$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $mig$;
