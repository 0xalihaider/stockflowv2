-- Yarn Types from the Lists master, their Lot Number rule, and WhatsApp share links. Rolled back.
begin;
insert into auth.users values ('e9000000-0000-0000-0000-0000000000a1'), ('e9000000-0000-0000-0000-0000000000b1'),
    ('e9000000-0000-0000-0000-0000000000d1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e9000000-0000-0000-0000-0000000000a1', 'Y Owner', 'owner'),
    ('e9000000-0000-0000-0000-0000000000b1', 'Y Manager', 'manager');

create function pg_temp.act(p_who text) returns void language sql as $$
    select set_config('request.jwt.claim.sub', 'e9000000-0000-0000-0000-0000000000' || p_who, true)
$$;

do $$
declare
    r jsonb;
    v_item uuid := gen_random_uuid();
    v_doc uuid := gen_random_uuid();
    v_party uuid := gen_random_uuid();
    v_hash text := repeat('ab', 32);
    v_other text := repeat('cd', 32);
    v_seen jsonb;
begin
    perform pg_temp.act('a1');
    r := public.sf_upsert_list_item(jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 0,
        'id', v_item, 'kind', 'yarn_type', 'code', 'PV', 'name', 'PV', 'lot_no_required', true, 'active', true));
    assert r ->> 'status' = 'applied', r::text;
    assert (select lot_no_required from public.list_item where id = v_item), 'flag stored';
    assert exists (select 1 from public.sf_pull_list_items(0, 2000) p
                   where p ->> 'code' = 'PV' and (p ->> 'lot_no_required')::boolean), 'flag downloads';
    r := public.sf_upsert_list_item(jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 0,
        'id', gen_random_uuid(), 'kind', 'grade', 'code', 'C9', 'name', 'C9', 'lot_no_required', true,
        'active', true));
    assert r ->> 'status' = 'rejected', 'only a yarn type takes the flag';

    perform private.check_bora_yarn('{"yarn_type": "Cotton", "lot_no": "A-1", "lot_no_auto": true}');
    perform private.check_bora_yarn('{"yarn_type": "PV", "lot_no": "PV-1", "lot_no_auto": false}');
    -- an app from before the rule: allowed where no number is needed, refused where one is
    perform private.check_bora_yarn('{"yarn_type": "Cotton", "lot_no": "A-2"}');
    begin
        perform private.check_bora_yarn('{"yarn_type": "PV", "lot_no": "T-010"}');
        raise exception 'an old app passed';
    exception when others then
        assert sqlerrm like '%Update StockFlow%', sqlerrm;
    end;
    begin
        perform private.check_bora_yarn('{"yarn_type": "PV", "lot_no": "T-009", "lot_no_auto": true}');
        raise exception 'an assigned number passed';
    exception when others then
        assert sqlerrm like '%Lot Number is required%', sqlerrm;
    end;
    begin
        perform private.check_bora_yarn('{"yarn_type": "Nylon", "lot_no": "N-1"}');
        raise exception 'an unknown yarn type passed';
    exception when others then
        assert sqlerrm like '%Yarn Type list%', sqlerrm;
    end;
    assert pg_get_functiondef('private.doc_bora_entry(jsonb, jsonb)'::regprocedure) like '%check_bora_yarn%';

    insert into public.party (id, party_name, party_type, roles, version, created_by)
    select v_party, 'Share Mills', party_type, roles, 1, 'e9000000-0000-0000-0000-0000000000a1'
    from (values ('Company', array['Supplier'])) v(party_type, roles);
    insert into public.document (id, doc_type, doc_no, doc_date, party_id, data, version, created_by) values
        (v_doc, 'bora_entry', 'BE-SHARE-1', current_date, v_party,
         '{"lines": [{"yarn_type": "PV", "count": "30", "use": "Tana", "lot_no": "PV-1", "bags": "5",
                      "total_lbs": "500", "weighed_lbs": "500", "rate_per_10": "3000", "amount": "150000"}]}',
         1, 'e9000000-0000-0000-0000-0000000000a1');

    -- weight units: converted on the server from the typed figures, anything else refused, old apps held back
    assert private.to_lbs(45, 'kg') = 99.208018 and private.to_lbs(16, 'oz') = 1 and private.to_lbs(1, 't') = 2204.622622;
    assert private.bora_weights('{"weight_unit": "kg", "unit_per_bag": "45", "lbs_per_bag": "1", "weighed_lbs": "1"}')
        = '{"weight_unit": "kg", "unit_per_bag": "45", "lbs_per_bag": "99.208018"}', 'a sent conversion is ignored';
    assert private.bora_weights('{"lbs_per_bag": "100"}') = '{"lbs_per_bag": "100"}';
    begin
        perform private.bora_weights('{"weight_unit": "stone", "unit_per_bag": "1"}');
        raise exception 'an unknown unit passed';
    exception when others then
        assert sqlerrm like '%weight unit must be%', sqlerrm;
    end;
    begin
        perform private.keep_weight_unit('{"lbs_per_bag": "99"}', '{"weight_unit": "kg"}');
        raise exception 'an old app rewrote a kg line';
    exception when others then
        assert sqlerrm like '%update StockFlow%', sqlerrm;
    end;
    perform private.keep_weight_unit('{"lbs_per_bag": "100"}', '{}');
    begin
        insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by) values
            (gen_random_uuid(), 'bora_entry', 'BE-BAD', current_date, '{"lines": [{"weight_unit": "stone"}]}', 1,
             'e9000000-0000-0000-0000-0000000000a1');
        raise exception 'the table took an unknown unit';
    exception when check_violation then null;
    end;
    assert pg_get_functiondef('private.doc_bora_entry(jsonb, jsonb)'::regprocedure) like '%bora_weights%unit_keys%';

    -- a link: only its hash is kept, nothing of money is shown
    r := public.sf_create_entry_share(jsonb_build_object('document_id', v_doc, 'token_hash', v_hash, 'days', 7));
    assert r ->> 'status' = 'applied', r::text;
    v_seen := public.sf_shared_entry(v_hash);
    assert v_seen ->> 'doc_no' = 'BE-SHARE-1' and v_seen ->> 'supplier' = 'Share Mills', v_seen::text;
    assert v_seen #>> '{lines,0,lot_no}' = 'PV-1' and v_seen #>> '{lines,0,weight_lbs}' = '500', v_seen::text;
    assert v_seen::text !~ '150000|3000|rate|amount', 'no money: ' || v_seen::text;
    assert public.sf_shared_entry(v_other) is null, 'another token opens nothing';
    r := public.sf_create_entry_share(jsonb_build_object('document_id', v_doc, 'token_hash', v_other, 'days', 31));
    assert r ->> 'status' = 'rejected', 'at most 30 days';
    r := public.sf_create_entry_share(jsonb_build_object('document_id', gen_random_uuid(), 'token_hash', v_other));
    assert r ->> 'status' = 'rejected', 'the entry must exist';

    -- a stranger makes and stops nothing
    perform pg_temp.act('d1');
    r := public.sf_create_entry_share(jsonb_build_object('document_id', v_doc, 'token_hash', v_other));
    assert r ->> 'status' = 'rejected', r::text;
    r := public.sf_revoke_entry_share(jsonb_build_object('document_id', v_doc));
    assert r ->> 'status' = 'rejected', r::text;
    -- someone else stops only their own
    perform pg_temp.act('b1');
    r := public.sf_revoke_entry_share(jsonb_build_object('document_id', v_doc));
    assert (r ->> 'revoked')::integer = 0 and public.sf_shared_entry(v_hash) is not null, r::text;

    update private.entry_share set expires_at = now() - interval '1 second' where token_hash = v_hash;
    assert public.sf_shared_entry(v_hash) is null, 'expired';
    update private.entry_share set expires_at = now() + interval '1 day' where token_hash = v_hash;
    perform pg_temp.act('a1');
    r := public.sf_revoke_entry_share(jsonb_build_object('document_id', v_doc));
    assert (r ->> 'revoked')::integer = 1 and public.sf_shared_entry(v_hash) is null, 'stopped';
    update private.entry_share set revoked_at = null where token_hash = v_hash;
    update public.document set status = 'cancelled' where id = v_doc;
    assert public.sf_shared_entry(v_hash) is null, 'cancelled entry';
    update public.document set status = 'active' where id = v_doc;
    update public.app_user set active = false where user_id = 'e9000000-0000-0000-0000-0000000000a1';
    assert public.sf_shared_entry(v_hash) is null, 'the sharer lost access';
end $$;

set local role anon;
do $$ begin
    perform public.sf_shared_entry(repeat('ab', 32));
    raise exception 'anon read a shared entry directly';
exception when insufficient_privilege then null;
end $$;
reset role;
set local role authenticated;
do $$ begin
    perform public.sf_shared_entry(repeat('ab', 32));
    raise exception 'a signed-in user read a shared entry directly';
exception when insufficient_privilege then null;
end $$;
reset role;
rollback;
