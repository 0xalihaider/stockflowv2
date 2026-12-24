-- PC-10, PC-12 (FIN-64): earnings are never reversed, an adjustment takes them back. reverse_source holds that list
-- inside a format() string, with doubled quotes, so the patches of 20270162, 20270163 and 20270167 missed it and
-- the server reversed packing, unpack and than tool earnings on edit and cancel.
do $$
declare
    v_src text := pg_get_functiondef('private.reverse_source(jsonb,text,boolean)'::regprocedure);
    v_old text := $a$(''doffing'', ''beam_loading'', ''production'')$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.reverse_source is not as expected';
    end if;
    execute replace(v_src, v_old,
        $b$(''doffing'', ''beam_loading'', ''production'', ''inhouse_packing'', ''unpack'', ''than_tool'')$b$);
end $$;
