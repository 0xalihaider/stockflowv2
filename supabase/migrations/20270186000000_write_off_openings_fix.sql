-- IV-11 (BR-44): with Waste tracking off, opening waste and returns were written off on the server but not in the app.
-- The exclusions named 'opening_stock', which no document is (waste._NOT_AUTOMATIC).
do $$
declare
    v_src text := pg_get_functiondef('private.apply_document(text,jsonb,jsonb,jsonb)'::regprocedure);
    v_old text := $a$('waste_disposal', 'waste_sale', 'stock_adjustment', 'opening_stock')$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.apply_document is not as expected';
    end if;
    execute replace(v_src, v_old, $b$('waste_disposal', 'waste_sale', 'stock_adjustment', 'opening_yarn',
        'opening_beams', 'opening_than', 'opening_lot', 'opening_waste', 'other_sale', 'sales_return')$b$);
end $$;
