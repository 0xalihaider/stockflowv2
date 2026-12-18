-- P3-14 (SYNC-23, ADR-0002): which PC each kind of document belongs to, and when that is enforced.

insert into public.app_setting (key, value) values
    ('pc_duties_mode', '"offline"'),
    ('pc_duties', '{}');

-- the two new keys, on top of the checks from 20270102
alter function private.setting_ok(text, jsonb) rename to setting_ok_base;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if v is null then
        return false;
    elsif k = 'pc_duties_mode' then
        return v in ('"off"', '"offline"', '"always"');
    elsif k = 'pc_duties' then
        if jsonb_typeof(v) <> 'object' then
            return false;
        end if;
        return not exists (
            select 1 from jsonb_each(v) d
            where not ((select s.value from public.app_setting s where s.key = 'number_prefixes') ? d.key)
               or jsonb_typeof(d.value) <> 'string' or (d.value #>> '{}') !~ '^[A-Z][A-Z0-9]{0,3}$');
    end if;
    return private.setting_ok_base(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon;

-- A posting function refuses the document when this returns a message (mode "always" only).
create function private.pc_duty_refusal(p_doc_type text, p_code text) returns text
language sql stable security definer set search_path = '' as $$
    select 'PC duties: ' || p_doc_type || ' is entered on PC ' || (d.value ->> p_doc_type) || ' only'
    from public.app_setting m, public.app_setting d
    where m.key = 'pc_duties_mode' and m.value = '"always"' and d.key = 'pc_duties'
      and d.value ->> p_doc_type is distinct from p_code and d.value ? p_doc_type
$$;
revoke all on function private.pc_duty_refusal(text, text) from public, anon, authenticated;
