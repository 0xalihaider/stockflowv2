-- P6R-08 (PRD Part 6 §2.1, §2.3, §2.4; BR-71, ADR-0004 §3): Bora Entry, Sizing Input, Sizing Output and client
-- beams write a gatepass only while the legacy switch is on. Saved rows stay; reverse_source still voids them.
-- A posting-level switch: the entry itself is never refused. A PC with the switch off sends no gatepass_no, so
-- nothing is written for it even when the switch is on here.
create or replace function private.post_gatepass(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.gatepass
    select * from jsonb_populate_record(null::public.gatepass, private.line_row(ctx, 'gatepass', p_number) || line)
     where coalesce(line ->> 'source_type', '') not in ('bora_entry', 'sizing_input', 'sizing_output', 'client_beams')
        or (line ->> 'gatepass_no' is not null and private.feature_on('legacy_gatepasses'))
    returning id
$$;
