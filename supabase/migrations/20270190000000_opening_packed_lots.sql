-- P7-02, IV-16: packed goods entered as Opening Stock could not be sold: the cost per meter needs a piece length
-- that Opening Stock did not take. The length is now optional; without it the typed cost per piece is the cost.
insert into public.field_def (key, required, has_default, flag, system) values
    ('opening_lot.piece_length_m', false, false, null, false) on conflict (key) do nothing;

-- no piece length and no packing spec: the length is not known, which is not an error for a sale
create or replace function private.lot_unit_meters(p_kind text, p_doc uuid, p_unit text) returns numeric
language sql stable security definer set search_path = '' as $$
    select case when p_kind = 'fent' or p_unit = 'm' then 1
                when exists (select 1 from public.document d where d.id = p_doc and d.doc_type = 'opening_lot'
                                and nullif(d.data ->> 'piece_length_m', '') is null) then null
                else private.meters_per_unit(p_doc, p_unit) end
$$;

do $mig$
declare
    s     record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_opening(jsonb,jsonb,text)',
         $a$v_head := v_head || jsonb_build_object('kind', v_kind);$a$,
         $b$v_head := v_head || jsonb_build_object('kind', v_kind);
        if v_kind = 'packed' and nullif(d ->> 'piece_length_m', '') is not null then
            v_head := v_head || jsonb_build_object('piece_length_m',
                private.txt(private.num(d, 'piece_length_m', null, true)));
        end if;$b$),
        ('private.lot_per_m(uuid,uuid[])',
         $a$return v_lot.cost_per_unit / private.lot_unit_meters(v_lot.kind, v_lot.doc_id, v_lot.unit);$a$,
         $b$if v_lot.unit not in ('m') and v_lot.kind <> 'fent'
           and nullif(v_doc.data ->> 'piece_length_m', '') is null then
            return null;
        end if;
        return v_lot.cost_per_unit / private.lot_unit_meters(v_lot.kind, v_lot.doc_id, v_lot.unit);$b$),
        ('private.sale_cost_is_final(jsonb)',
         $a$when 'packed' then private.lot_per_m(split_part(l ->> 'item', '|', 2)::uuid) is not null$a$,
         $b$when 'packed' then private.lot_per_m(split_part(l ->> 'item', '|', 2)::uuid) is not null
                   or exists (select 1 from private.processed_lot x join public.document o on o.id = x.doc_id
                               where x.id = split_part(l ->> 'item', '|', 2)::uuid and o.doc_type = 'opening_lot')$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $mig$;
