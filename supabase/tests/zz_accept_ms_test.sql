-- Acceptance of MS-01, MS-03, MS-08 and MS-10 on the server: rate refusals and the duplicate recipe. Rolled back.
begin;
insert into auth.users values ('e1000000-0000-0000-0000-0000000000a1'), ('e1000000-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e1000000-0000-0000-0000-0000000000a1', 'MS Owner', 'owner'),
    ('e1000000-0000-0000-0000-0000000000b1', 'MS Manager', 'manager');

create function pg_temp.ms_send(p_user text, p_entity text, p_data jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-0000000000' || p_user, true);
    set local role authenticated;
    execute format('select public.sf_upsert_%s($1)', p_entity) into r
        using jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 0, 'id', gen_random_uuid()) || p_data;
    reset role;
    return r;
end $$;

do $$
declare
    party constant jsonb := '{"party_name": "MS Ink", "party_type": "Company", "roles": ["Printer"],
                             "opening_balance": "0", "credit_limit": "0"}';
    quality constant jsonb := '{"quality_name": "MS 40x40", "tana_count": "40", "tana_yarn_type": "Cotton",
        "bana_count": "40", "bana_yarn_type": "Cotton", "epi": "90", "ppi": "80", "width_in": "58", "weave": "Plain",
        "tana_crimp_pct": "8", "bana_crimp_pct": "5", "wastage_pct": "3"}';
    rate text;
    r jsonb;
begin
    foreach rate in array array['default_rate', 'rate_grey_m', 'rate_printed_m', 'rate_packed_m', 'rate_printing_m',
                                'rate_packing_pc', 'rate_conversion_pick'] loop
        r := pg_temp.ms_send('b1', 'party', party || jsonb_build_object(rate, '5'));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', rate || ': ' || r;
    end loop;

    r := pg_temp.ms_send('a1', 'quality', quality);
    assert r ->> 'status' = 'applied', r::text;
    r := pg_temp.ms_send('a1', 'quality', quality);
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%already exists%', 'duplicate recipe: ' || r;

    r := pg_temp.ms_send('b1', 'process_type', '{"name": "MS Dyeing", "output_stage": "Dyed",
        "input_stages": ["Grey"], "output_unit": "m", "charge_basis": "Per meter received", "bill_on": "Receipt",
        "allowed_loss_pct": "4"}');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'process type rate: ' || r;
    r := pg_temp.ms_send('b1', 'packing_spec', '{"name": "MS Suit", "piece_length_m": "4", "pieces_per_pack": "2",
        "material_cost_per_piece": "7"}');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'packing spec rate: ' || r;
    raise notice 'MS acceptance checks passed';
end $$;
rollback;
