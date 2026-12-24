-- PC-17 (FIN-E4): the bill check counts processor bills as the app's does; without this every one is a difference.
do $$
declare
    v_src text := pg_get_functiondef('private.check_bill_ledger()'::regprocedure);
    v_old text := $a$'conversion_bill', 'waste_sale')$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.check_bill_ledger is not as expected';
    end if;
    execute replace(v_src, v_old, $b$'conversion_bill', 'waste_sale', 'process_bill')$b$);
end $$;
