-- IV-16 (PD-79): the Owner can close Opening Stock by hand, also with Month lock off.
insert into public.app_setting (key, value) values ('opening_stock_closed', 'false') on conflict (key) do nothing;

alter function private.setting_ok(text, jsonb) rename to setting_ok_p12;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'opening_stock_closed' then
        return v is not null and jsonb_typeof(v) = 'boolean';
    end if;
    return private.setting_ok_p12(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

do $$
declare
    v_src text := pg_get_functiondef('private.doc_opening(jsonb,jsonb,text)'::regprocedure);
    v_old text := $a$v_head := jsonb_build_object('date', v_date, 'owner', v_owner, 'owner_party_id', v_party, 'party_id', v_party);$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.doc_opening is not as expected';
    end if;
    execute replace(v_src, v_old, $b$if private.setting('opening_stock_closed') = 'true' then
        perform private.block('date', 'opening stock is closed (Settings)');
    end if;
    $b$ || v_old);
end $$;
