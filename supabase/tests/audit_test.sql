-- P1-09: Login and Failed login are recorded; the audit log is append-only for everyone (PERM-10, PERM-11)
insert into auth.users values ('00000000-0000-0000-0000-0000000000a6'), ('00000000-0000-0000-0000-0000000000b6');
insert into public.app_user (user_id, full_name, role) values
    ('00000000-0000-0000-0000-0000000000a6', 'Books', 'accountant'),
    ('00000000-0000-0000-0000-0000000000b6', 'Mgr', 'manager');

do $$
declare n int;
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000a6', true);
    set local role authenticated;
    assert public.sf_record_login() ->> 'status' = 'ok';
    reset role;
    assert (select last_login_at from public.app_user
            where user_id = '00000000-0000-0000-0000-0000000000a6') is not null;
    assert (select count(*) from public.audit_log
            where action = 'Login' and user_id = '00000000-0000-0000-0000-0000000000a6') = 1;

    perform set_config('request.jwt.claim.sub', '', true);
    set local role anon;
    perform public.sf_record_failed_login('ghost@x.pk') from generate_series(1, 20);
    perform public.sf_record_failed_login(repeat('z', 5000));
    perform public.sf_record_failed_login('  ');
    reset role;
    assert (select count(*) from public.audit_log where action = 'Failed login' and entity_id = 'ghost@x.pk') = 5,
        'one name is recorded at most five times in 15 minutes';
    assert (select max(length(entity_id)) from public.audit_log where action = 'Failed login') <= 120;
    set local role anon;
    perform public.sf_record_failed_login('name' || g) from generate_series(1, 500) g;
    reset role;
    assert (select count(*) from public.audit_log where action = 'Failed login') <= 100, 'hourly cap';

    -- only Owner and Accountant read the log
    set local role authenticated;
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000a6', true);
    select count(*) into n from public.audit_log;
    assert n > 0, 'accountant reads the audit log';
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000b6', true);
    select count(*) into n from public.audit_log;
    assert n = 0, 'manager must not read the audit log';
    begin
        insert into public.audit_log (action, entity, entity_id) values ('Login', 'app_user', 'forged');
        raise exception 'a client must not write audit rows';
    exception when insufficient_privilege then null;
    end;
    reset role;

    begin
        update public.audit_log set action = 'x';
        raise exception 'audit rows must not change, even for the database owner';
    exception when restrict_violation then null;
    end;
    begin
        delete from public.audit_log;
        raise exception 'audit rows must not be deleted';
    exception when restrict_violation then null;
    end;
    begin
        truncate public.audit_log;
        raise exception 'the audit log must not be truncated';
    exception when restrict_violation then null;
    end;
    raise notice 'Audit checks passed';
end $$;
