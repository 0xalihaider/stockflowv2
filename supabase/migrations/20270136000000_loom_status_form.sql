-- OP-13 (PRD Part 6 §2.9, BR-29, CC-21, PERM-19): the Loom Status form. A record carries the time, and for
-- Stopped or Repair a reason from Lists; it moves to the Loom Status Board's permission. Records set by hand
-- before it have neither and stay as they are. Keep in step with LoomState (services/ops/weaving.py).
insert into public.field_def (key, required, has_default, flag, system) values
    ('loom_state.time', true, false, null, false),
    ('loom_state.stop_reason', true, false, null, false);

create or replace function private.doc_menu(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'bora_entry' then 'operations.bora_entry'
        when 'sizing_input' then 'operations.sizing_input'
        when 'sizing_output' then 'operations.sizing_output'
        when 'client_beams' then 'operations.sizing_output'
        when 'beam_loading' then 'operations.beam_loading'
        when 'beam_finish' then 'operations.beam_loading'
        when 'loom_state' then 'operations.loom_status'
        when 'production' then 'operations.daily_production'
        when 'doffing' then 'operations.doffing'
        when 'job_order' then 'operations.job_work_orders'
        when 'payment' then 'finance.make_payment'
        when 'waste_sale' then 'inventory.waste'
        when 'stock_adjustment' then 'inventory.stock_adjustment'
        when 'job_work_delivery' then 'sales.job_work_delivery'
        when 'debit_note' then 'operations.bora_entry'
    end
$$;

create or replace function private.doc_loom_state(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_reason text;
begin
    perform private.need_loom(d ->> 'loom_id');
    perform private.one_of(d, 'state', array['Running', 'Stopped', 'Repair']);
    if coalesce(d ->> 'time', '') !~ '^([01][0-9]|2[0-3]):[0-5][0-9]$' then
        perform private.block('time', 'enter the time as HH:MM');
    end if;
    if d ->> 'state' <> 'Running' then
        v_reason := private.list_code(ctx, d, 'stop_reason', 'stop_reason');
    end if;
    return private.result(d || jsonb_build_object('stop_reason', v_reason), null, '{}', '{}');
end $$;
