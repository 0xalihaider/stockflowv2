-- IV-07, IV-10 (PRD Part 8 §4.5): Sell was refused as an unknown action (20270175 never added it to the list); Reuse named a table that does not exist, so it failed on the server. Also, as in the app,
-- a lot moved to the Bana store by a Yarn Use Change may take the waste.
do $$
declare
    v_src text := pg_get_functiondef('private.doc_waste_disposal(jsonb,jsonb)'::regprocedure);
    v_new text;
begin
    v_new := regexp_replace(v_src, $r$from public\.yarn_lot(\s+)where (id = [^;]*?) and use = 'Bana' and owner = 'own';$r$,
        $t$from private.yarn_lot\1where \2 and private.lot_used_as(id, 'Bana') and owner = 'own';$t$);
    if v_new = v_src or position($a$('reuse', 'give_away', 'write_off', 'return_client')$a$ in v_new) = 0 then
        raise exception 'private.doc_waste_disposal is not as expected';
    end if;
    v_new := replace(v_new, $a$('reuse', 'give_away', 'write_off', 'return_client')$a$,
                     $b$('sell', 'reuse', 'give_away', 'write_off', 'return_client')$b$);
    execute v_new;
end $$;
