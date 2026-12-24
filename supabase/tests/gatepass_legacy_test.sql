-- P6R-08: the operations gatepasses are written only while legacy_gatepasses is on. Rolled back.
begin;
do $$
declare
    ctx  jsonb := jsonb_build_object('post_id', gen_random_uuid(), 'user_id', gen_random_uuid(),
                                     'source_id', gen_random_uuid(), 'source_no', 'T-1', 'date', '2026-12-10');
    line jsonb := '{"direction": "inward", "gatepass_no": "GP-IN-9100", "returnable": false}';
    kind text;
begin
    foreach kind in array array['bora_entry', 'sizing_input', 'sizing_output', 'client_beams'] loop
        assert private.post_gatepass(ctx, 1, line || jsonb_build_object('source_type', kind)) is null,
            kind || ': a gatepass was written with the switch off';
    end loop;
    assert not exists (select 1 from public.gatepass where source_id = (ctx ->> 'source_id')::uuid);
    -- other sources are not part of this switch
    assert private.post_gatepass(ctx, 2, line || '{"source_type": "job_work_delivery"}') is not null;

    update public.feature_switch set enabled = true where key = 'legacy_gatepasses';
    assert private.post_gatepass(ctx, 3, line || '{"source_type": "bora_entry"}') is not null, 'switch on';
    -- a PC with the switch off sends no number: nothing to write, and the entry is not refused
    assert private.post_gatepass(ctx, 4, line || '{"source_type": "bora_entry", "gatepass_no": null}') is null;
end $$;
rollback;
