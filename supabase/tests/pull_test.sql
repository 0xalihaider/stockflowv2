-- P2-04: what a PC downloads. Money travels as text (exact), and RLS decides who sees rows.
-- Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('dddddddd-0000-0000-0000-0000000000a4'), ('dddddddd-0000-0000-0000-0000000000b4');
insert into public.app_user (user_id, full_name, role) values
    ('dddddddd-0000-0000-0000-0000000000a4', 'Puller', 'viewer');
-- explicit code: do not use up a number from party_code_seq
insert into public.party (id, party_code, party_name, party_type, roles, credit_limit, created_by) values
    (gen_random_uuid(), 'P-PULL', 'Pulled', 'Company', array['Buyer'], 1234567.89,
     'dddddddd-0000-0000-0000-0000000000a4');

do $$
declare r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'dddddddd-0000-0000-0000-0000000000a4', true);
    set local role authenticated;
    select x into r from public.sf_pull_parties(0) as x where x ->> 'party_code' = 'P-PULL';
    assert jsonb_typeof(r -> 'credit_limit') = 'string' and r ->> 'credit_limit' = '1234567.89', r::text;
    assert (r ->> 'change_id')::bigint > 0 and r -> 'roles' = '["Buyer"]'::jsonb, r::text;
    assert not exists (select 1 from public.sf_pull_parties((r ->> 'change_id')::bigint) as x
                       where x ->> 'party_code' = 'P-PULL'), 'the cursor was not applied';

    perform set_config('request.jwt.claim.sub', 'dddddddd-0000-0000-0000-0000000000b4', true);  -- not a user
    assert (select count(*) from public.sf_pull_parties(0)) = 0, 'a stranger can read parties';
    reset role;
    raise notice 'Pull checks passed';
end $$;
rollback;
