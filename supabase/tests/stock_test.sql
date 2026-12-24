-- P3-03: stock movements are append-only, keyed by place, written only by server functions.
-- Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('ffffffff-0000-0000-0000-0000000000a1');
insert into public.app_user (user_id, full_name, role) values
    ('ffffffff-0000-0000-0000-0000000000a1', 'Stock Viewer', 'viewer');
insert into public.party (id, party_code, party_name, party_type, roles, created_by) values
    ('ffffffff-0000-0000-0000-0000000000b1', 'P-STK', 'Client', 'Company', array['Job Work Client'],
     'ffffffff-0000-0000-0000-0000000000a1');

create function pg_temp.add(p_extra jsonb) returns void language plpgsql as $$
begin
    insert into public.stock_movement
    select * from jsonb_populate_record(null::public.stock_movement, jsonb_build_object(
        'id', gen_random_uuid(), 'move_date', '2026-12-18', 'place', 'tana_store', 'lot_id', gen_random_uuid(),
        'owner', 'own', 'quantity', 500, 'unit', 'lbs', 'source_type', 'bora', 'source_id', gen_random_uuid(),
        'source_no', 'BE-0001', 'source_version', 1, 'created_by', 'ffffffff-0000-0000-0000-0000000000a1',
        'created_at', now(), 'change_id', 0) || p_extra);
end $$;

do $$
declare
    x jsonb;
    party constant text := 'ffffffff-0000-0000-0000-0000000000b1';
    good jsonb[];
    bad jsonb[];
begin
    good := array[
        '{}',
        jsonb_build_object('place', 'bana_store'),
        jsonb_build_object('place', 'at_sizing', 'sizing_party_id', party, 'sizing_input_id', gen_random_uuid()),
        jsonb_build_object('place', 'beams_ready', 'unit', 'beam', 'beam_id', gen_random_uuid()),
        jsonb_build_object('place', 'on_loom', 'unit', 'm', 'beam_id', gen_random_uuid(), 'loom_id', gen_random_uuid()),
        jsonb_build_object('place', 'grey_cloth', 'unit', 'm', 'than_id', gen_random_uuid(),
                           'quality_id', gen_random_uuid(), 'grade', 'A'),
        jsonb_build_object('place', 'waste', 'waste_source', 'beam_ends'),
        jsonb_build_object('owner', 'client', 'owner_party_id', party),
        -- v3 places (P6R-04)
        jsonb_build_object('place', 'on_loom_bana', 'beam_id', gen_random_uuid(), 'loom_id', gen_random_uuid()),
        jsonb_build_object('place', 'at_processor', 'unit', 'm', 'than_id', gen_random_uuid(),
                           'processor_party_id', party, 'issue_id', gen_random_uuid(), 'input_stage', 'grey'),
        jsonb_build_object('place', 'at_processor', 'unit', 'm', 'printed_lot_id', gen_random_uuid(),
                           'processor_party_id', party, 'issue_id', gen_random_uuid(), 'input_stage', 'printed',
                           'quantity', -20, 'source_type', 'process_receipt', 'waste_source', 'processing_loss'),
        jsonb_build_object('place', 'printed', 'unit', 'm', 'printed_lot_id', gen_random_uuid(), 'grade', 'B'),
        jsonb_build_object('place', 'fents', 'unit', 'm', 'fent_lot_id', gen_random_uuid(),
                           'quality_id', gen_random_uuid()),
        jsonb_build_object('place', 'sold_awaiting_dispatch', 'sale_id', gen_random_uuid())];
    -- every unit of packed goods, every source type and every waste type
    for x in select jsonb_build_object('place', 'packed', 'unit', u, 'packed_lot_id', gen_random_uuid())
               from unnest(array['pcs', 'pack', 'carton', 'bale']) u
    loop
        good := good || x;
    end loop;
    for x in select jsonb_build_object('source_type', t) from unnest(string_to_array(
        'bora purchase_return sizing_in sizing_out beam_receipt beam_load beam_transfer beam_finished production '
        || 'bana_issue doffing process_issue process_receipt inhouse_packing unpack regrade split use_change sale '
        || 'dispatch return delivery waste_disposal adjustment opening waste_sale', ' ')) t
    loop
        good := good || x;
    end loop;
    for x in select jsonb_build_object('place', 'waste', 'waste_source', t)
               from unnest(array['sizing', 'bana', 'beam_ends', 'loom_sweep', 'processing_loss', 'cloth_cut']) t
    loop
        good := good || x;
    end loop;
    bad := array[
        '{"lot_id": null}', '{"place": "at_sizing"}', '{"place": "beams_ready", "unit": "beam"}',
        '{"place": "on_loom", "unit": "m"}', '{"place": "grey_cloth", "unit": "m"}', '{"place": "waste"}',
        '{"place": "shop"}', '{"unit": "kg"}', '{"quantity": 0}', '{"owner": "client"}',
        jsonb_build_object('owner_party_id', party), '{"source_type": "guess"}', '{"source_no": null}',
        '{"quantity": "NaN"}', '{"waste_source": "dust"}', '{"place": "on_loom_bana"}',
        '{"place": "at_processor", "unit": "m"}', '{"place": "printed", "unit": "m"}',
        '{"place": "packed", "unit": "pcs"}', '{"place": "fents", "unit": "m"}',
        '{"place": "sold_awaiting_dispatch"}', '{"input_stage": "dyed"}'];
    foreach x in array good loop
        perform pg_temp.add(x);
    end loop;
    foreach x in array bad loop
        begin
            perform pg_temp.add(x);
            raise exception 'accepted a bad movement: %', x;
        exception when check_violation or not_null_violation then null;
        end;
    end loop;
    assert (select count(*) from public.stock_movement) = cardinality(good);
    assert (select count(*) from public.stock_movement where change_id > 0) = cardinality(good), 'no pull cursor';
    assert exists (select 1 from public.list_item where kind = 'grade' and code = 'Fent'), 'no grade Fent';

    -- append-only, even for the database owner
    begin
        update public.stock_movement set quantity = 1;
        raise exception 'update allowed';
    exception when restrict_violation then null;
    end;
    begin
        delete from public.stock_movement;
        raise exception 'delete allowed';
    exception when restrict_violation then null;
    end;
    begin
        truncate public.stock_movement;
        raise exception 'truncate allowed';
    exception when restrict_violation then null;
    end;

    -- one reversal per movement
    x := jsonb_build_object('quantity', -500, 'reverses_id', (select id from public.stock_movement limit 1));
    perform pg_temp.add(x);
    begin
        perform pg_temp.add(x);
        raise exception 'reversed twice';
    exception when unique_violation then null;
    end;

    perform set_config('request.jwt.claim.sub', 'ffffffff-0000-0000-0000-0000000000a1', true);
    set local role authenticated;
    assert (select count(*) from public.stock_movement) = cardinality(good) + 1, 'a Viewer cannot read movements';
    begin
        insert into public.stock_movement select * from public.stock_movement limit 1;
        raise exception 'a client inserted a movement';
    exception when insufficient_privilege then null;
    end;
    perform set_config('request.jwt.claim.sub', 'ffffffff-0000-0000-0000-0000000000c1', true);  -- not a user
    assert (select count(*) from public.stock_movement) = 0, 'a stranger can read movements';
    reset role;

    alter table public.stock_movement add column company_id text not null default 'main';   -- OQ-09
    raise notice 'Stock movement checks passed';
end $$;
rollback;
