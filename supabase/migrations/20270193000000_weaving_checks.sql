-- Links between weaving steps: the "Weaving entry warnings" switch and its three settings (the warnings are asked by
-- the app), no beam onto a loom in Repair (PRD Part 6 §2.6), and the provisional cost of a than (§2.8, PD-04).
-- Keep in step with services/ops/weaving.py and sales.item_info.
insert into public.feature_switch (key, parent, legacy, enabled) values
    ('weaving_checks', null, false, true);

insert into public.app_setting (key, value) values
    ('beam_pickup_alert_pct', '"20"'),
    ('beam_unwoven_alert_pct', '"5"'),
    ('pick_counter_tolerance_pct', '"1"');
alter function private.setting_ok(text, jsonb) rename to setting_ok_before_weaving;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k in ('beam_pickup_alert_pct', 'beam_unwoven_alert_pct', 'pick_counter_tolerance_pct') then
        return private.setting_number_ok(v, 100, false);
    end if;
    return private.setting_ok_before_weaving(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

-- the latest Loom Status record up to the day (queries.loom_state_on)
create function private.check_not_in_repair(p_loom uuid, p_on date, p_field text) returns void
language plpgsql stable security definer set search_path = '' as $$
declare
    v_state text;
begin
    select d.data ->> 'state' into v_state from public.document d
     where d.doc_type = 'loom_state' and d.status = 'active' and d.data ->> 'loom_id' = p_loom::text
       and (d.data ->> 'date')::date <= p_on
     order by (d.data ->> 'date')::date desc, d.data ->> 'time' desc, d.created_at desc limit 1;
    if v_state = 'Repair' then
        perform private.block(p_field, 'the loom is in Repair: mark it Running on Loom Status first');
    end if;
end $$;
revoke all on function private.check_not_in_repair(uuid, date, text) from public, anon, authenticated;

alter function private.doc_beam_loading(jsonb, jsonb) rename to doc_beam_loading_any_loom;
create function private.doc_beam_loading(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    perform private.check_not_in_repair((d ->> 'loom_id')::uuid, (ctx ->> 'date')::date, 'loom_id');
    return private.doc_beam_loading_any_loom(ctx, d);
end $$;

alter function private.doc_beam_transfer(jsonb, jsonb) rename to doc_beam_transfer_any_loom;
create function private.doc_beam_transfer(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    perform private.check_not_in_repair((d ->> 'to_loom_id')::uuid, (ctx ->> 'date')::date, 'to_loom_id');
    return private.doc_beam_transfer_any_loom(ctx, d);
end $$;
revoke all on function private.doc_beam_loading(jsonb, jsonb), private.doc_beam_transfer(jsonb, jsonb)
    from public, anon, authenticated;

-- finance.latest_cost
create function private.latest_cost(p_on date) returns numeric
language sql stable security definer set search_path = '' as $$
    select c.cost from public.month_lock l
      cross join lateral (select private.locked_cost(l.month) as cost) c
     where l.locked and l.month <= date_trunc('month', p_on)::date and c.cost is not null
     order by l.month desc limit 1
$$;
revoke all on function private.latest_cost(date) from public, anon, authenticated;

do $mig$
declare
    v_old text := $a$(v_than.data ->> 'cost')::numeric / (v_than.data ->> 'meters')::numeric);$a$;
    v_new text := $b$(v_than.data ->> 'cost')::numeric / (v_than.data ->> 'meters')::numeric,
                         private.latest_cost(v_than.doc_date));$b$;
    v_src text := pg_get_functiondef('private.sale_item(text,text)'::regprocedure);
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.sale_item is not as expected';
    end if;
    execute replace(v_src, v_old, v_new);
end $mig$;
