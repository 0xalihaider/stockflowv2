-- SYNC-03: an active user learns which line ids exist, and nothing else; others learn nothing.
begin;
insert into auth.users (id) values ('1a000000-0000-0000-0000-000000000001') on conflict do nothing;
insert into public.app_user (user_id, full_name, role) values ('1a000000-0000-0000-0000-000000000001', 'M', 'manager');
insert into public.stock_movement (id, move_date, place, lot_id, owner, quantity, unit, source_type, source_id, source_no, created_by)
values ('1a000000-0000-0000-0000-000000000002', '2026-12-28', 'tana_store', '1a000000-0000-0000-0000-000000000004', 'own', 1, 'lbs', 'bora',
        '1a000000-0000-0000-0000-000000000003', 'T-1', '1a000000-0000-0000-0000-000000000001');
do $$
declare
    v_user uuid;
    v_line uuid;
    v_none uuid := gen_random_uuid();
begin
    v_user := '1a000000-0000-0000-0000-000000000001';
    v_line := '1a000000-0000-0000-0000-000000000002';
    set local role authenticated;
    perform set_config('request.jwt.claim.sub', v_user::text, true);
    assert (select count(*) from public.sf_lines_held(array[v_line, v_none])) = 1, 'only the line that exists';
    perform set_config('request.jwt.claim.sub', gen_random_uuid()::text, true);
    begin
        perform public.sf_lines_held(array[v_line]);
        raise exception 'a refused user got an answer, which a PC would read as missing lines';
    exception when insufficient_privilege then null;
    end;
    reset role;
    set local role anon;
    begin
        perform public.sf_lines_held(array[v_line]);
        raise exception 'anon must not call it';
    exception when insufficient_privilege then null;
    end;
    reset role;
    raise notice 'Lines held checks passed';
end $$;
rollback;
