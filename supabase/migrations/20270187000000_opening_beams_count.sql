-- IV-16: Opening Beams did not keep the entry's yarn count, which the app keeps (the quality's Tana count).
do $$
declare
    v_src text := pg_get_functiondef('private.doc_opening(jsonb,jsonb,text)'::regprocedure);
    v_old text := $a$v_head := v_head || jsonb_build_object('quality_id', v_quality.id);$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.doc_opening is not as expected';
    end if;
    execute replace(v_src, v_old, v_old || $b$
        if p_section = 'beams' then
            v_head := v_head || jsonb_build_object('count', private.txt(v_quality.tana_count));
        end if;$b$);
end $$;
