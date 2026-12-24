-- Acceptance of PF-18 (server run, Owner and Accountant only), PF-21 (profile) and PF-22 (changed by). Rolled back.
begin;
insert into auth.users values ('e2000000-0000-0000-0000-0000000000a1'), ('e2000000-0000-0000-0000-0000000000b1'),
                              ('e2000000-0000-0000-0000-0000000000c1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e2000000-0000-0000-0000-0000000000a1', 'PF Owner', 'owner'),
    ('e2000000-0000-0000-0000-0000000000b1', 'PF Manager', 'manager'),
    ('e2000000-0000-0000-0000-0000000000c1', 'PF Accountant', 'accountant');

create function pg_temp.pf_as(p_user text) returns void language sql as $$
    select set_config('request.jwt.claim.sub', 'e2000000-0000-0000-0000-0000000000' || p_user, true)::text::void
$$;

do $$
declare
    r jsonb;
    u text;
begin
    foreach u in array array['a1', 'c1'] loop
        perform pg_temp.pf_as(u);
        set local role authenticated;
        r := public.sf_run_integrity_check();
        assert jsonb_array_length(r -> 'results') >= 21, 'run: ' || r;
        reset role;
    end loop;
    perform pg_temp.pf_as('b1');
    set local role authenticated;
    begin
        perform public.sf_run_integrity_check();
        raise exception 'a manager ran the check';
    exception when insufficient_privilege then null;
    end;
    assert not exists (select 1 from public.sf_pull_integrity_runs(0)), 'a manager pulled a run';
    reset role;
    raise notice 'PF-18 server checks passed';
end $$;

do $$
declare
    r jsonb;
begin
    perform pg_temp.pf_as('b1');
    set local role authenticated;
    r := public.sf_admin_set_user_profile('e2000000-0000-0000-0000-0000000000b1', null, 'ur', 'ur_first', 'x');
    assert r ->> 'status' = 'rejected', 'manager set a profile: ' || r;
    reset role;
    perform pg_temp.pf_as('a1');
    set local role authenticated;
    r := public.sf_admin_set_user_profile('e2000000-0000-0000-0000-0000000000b1', null, 'ur', 'ur_first', 'asked');
    assert r ->> 'status' = 'applied', r::text;
    assert public.sf_my_profile() ->> 'label_language' <> 'ur', 'the Owner keeps the own language';
    perform pg_temp.pf_as('b1');
    assert public.sf_my_profile() ->> 'label_language' = 'ur', 'the user gets Urdu';
    reset role;
    raise notice 'PF-21 server checks passed';
end $$;

do $$
declare
    d public.document;
begin
    d.updated_by_name := 'PF Owner';
    d.updated_at := '2026-12-24 05:00:00+00';
    assert private.changed_by(d) = 'changed by PF Owner at 24-12-2026 10:00; reload and try again', private.changed_by(d);
    raise notice 'PF-22 server message passed';
end $$;
rollback;
