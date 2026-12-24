-- PY-25: a Final Settlement without a write-off failed with 'record "v_head" is not assigned yet'. The expense head
-- is now held in two plain variables, empty when nothing is written off.
do $do$
declare
    v_sql text := pg_get_functiondef('private.doc_final_settlement(jsonb, jsonb)'::regprocedure);
    v_new text;
begin
    v_new := replace(v_sql, 'v_head        record;', 'v_head_id     uuid; v_head_name text;');
    v_new := replace(v_new, 'select id, name into v_head from', 'select id, name into v_head_id, v_head_name from');
    v_new := replace(v_new, 'then v_head.id end', 'then v_head_id end');
    v_new := replace(v_new, 'then v_head.name end', 'then v_head_name end');
    if v_new like '%v_head.%' or v_new like '%v_head %' then
        raise exception 'doc_final_settlement was not fully patched';
    end if;
    execute v_new;
end $do$;
