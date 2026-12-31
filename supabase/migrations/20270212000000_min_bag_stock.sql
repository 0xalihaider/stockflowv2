-- Client, 30 Dec 2026: a minimum number of bags per yarn type, with alerts. The minimums are one setting, so the
-- existing rules hold: only the Owner writes it (sf_upsert_setting), every signed-in user reads it, versioned and
-- audited. Stock and alerts are worked out on each PC from the stock book; nothing else is stored.
insert into public.app_setting (key, value) values
    ('min_bag_stock', '{}')
on conflict (key) do nothing;

insert into public.feature_switch (key, parent, legacy, enabled) values ('min_bag_alerts', null, false, true);

insert into public.field_def (key, required, has_default, flag, system) values
    ('dashboard.low_bags', false, false, null, false);

alter function private.setting_ok(text, jsonb) rename to setting_ok_before_min_bags;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql stable security definer set search_path = '' as $$
begin
    if k <> 'min_bag_stock' then
        return private.setting_ok_before_min_bags(k, v);
    end if;
    if jsonb_typeof(v) is distinct from 'object' then
        return false;
    end if;
    -- whole bags, for yarn types that exist
    return not exists (
        select 1 from jsonb_each(v) e
        where not private.setting_whole_ok(e.value, 0, 1000000)
           or not exists (select 1 from public.list_item l where l.kind = 'yarn_type' and l.code = e.key));
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;
