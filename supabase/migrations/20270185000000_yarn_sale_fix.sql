-- P7-02 (PRD Part 9 §5.6): selling yarn read a cost column private.yarn_lot does not have, so every yarn sale failed
-- on the server. The cost per lb is read from the lot's own line, as the app's yarn_lot view does.
do $$
declare
    v_src text := pg_get_functiondef('private.sale_item(text,text)'::regprocedure);
    v_old text := $a$select y.lot_no, y.cost_per_lb::numeric into no, cost from private.yarn_lot y where y.id = p_item::uuid;$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.sale_item is not as expected';
    end if;
    execute replace(v_src, v_old, $b$select y.lot_no, (
            select (l.value ->> 'cost_per_lb')::numeric from public.document d,
                   jsonb_array_elements(case when jsonb_typeof(d.data -> 'lines') = 'array'
                                             then d.data -> 'lines' else '[]' end) l
             where d.status = 'active' and l.value ->> 'id' = p_item and l.value ? 'lot_no' limit 1)
          into no, cost from private.yarn_lot y where y.id = p_item::uuid;$b$);
end $$;
