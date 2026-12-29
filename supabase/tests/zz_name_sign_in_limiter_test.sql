-- BUG-12: anonymous calls cannot fill or bypass the User Name limiter.
do $$
declare
    c_via constant text := 'name-sign-in';
begin
    delete from public.audit_log where false;
    set local role anon;
    perform public.sf_record_failed_login('limit-target') from generate_series(1, 20);
    begin
        perform public.sf_record_failed_name_login('limit-target');
        raise exception 'anon must not write limiter rows';
    exception when insufficient_privilege then null;
    end;
    reset role;
    assert (select count(*) from public.audit_log
            where entity_id = 'limit-target' and detail ->> 'via' = c_via) = 0, 'anon rows do not count';
    set local role service_role;
    perform public.sf_record_failed_name_login('Limit-Target ') from generate_series(1, 20);
    reset role;
    assert (select count(*) from public.audit_log
            where entity_id = 'limit-target' and detail ->> 'via' = c_via) = 5, 'five per name in 15 minutes';
    set local role service_role;
    perform public.sf_record_failed_name_login('junk' || g) from generate_series(1, 150) g;
    reset role;
    assert (select count(*) from public.audit_log where detail ->> 'via' = c_via) = 100, 'made-up names are capped';
    raise notice 'Name sign-in limiter checks passed';
end $$;
