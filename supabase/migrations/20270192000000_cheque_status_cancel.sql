-- PD-97, BR-06: a cheque status has no Edit, so the Owner may cancel a wrong one (its postings are reversed).
do $mig$
declare
    v_old text := 'if not private.has_perm(v_menu, v_perm) and not (';
    v_new text := 'if not private.has_perm(v_menu, v_perm) and not (v_old.doc_type = ''cheque_status'' and v_perm = ''cancel''
                    and private.current_app_role() = ''owner'') and not (';
    v_src text := pg_get_functiondef('public.sf_save_document(jsonb)'::regprocedure);
begin
    if position(v_old in v_src) = 0 then
        raise exception 'sf_save_document is not as expected';
    end if;
    execute replace(v_src, v_old, v_new);
end $mig$;
