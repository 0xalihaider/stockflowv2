-- Client, 30 Dec 2026: each Bora Entry line says which unit its weights were typed in. Stock, price and every
-- calculation stay in Pounds (lbs_per_bag, bill_lbs, weighed_lbs, total_lbs keep their meaning). A line in another
-- unit also keeps what was typed (unit_per_bag, unit_weighed), and the Pounds are worked out from that here.
insert into public.field_def (key, required, has_default, flag, system) values
    ('bora_entry.weight_unit', false, false, null, true);

-- the typed figures are hidden and locked together with the Pounds they were turned into (PERM-02)
alter function private.hidden_names(text, boolean) rename to hidden_names_base;
alter function private.locked(text, boolean) rename to locked_base;
create function private.hidden_names(p_screen text, p_ruled_only boolean default false) returns text[]
language sql stable security definer set search_path = '' as $$
    select n || case when p_screen = 'bora_entry' and 'lbs_per_bag' = any (n) then array['unit_per_bag']
                     else '{}'::text[] end
             || case when p_screen = 'bora_entry' and 'weighed_lbs' = any (n) then array['unit_weighed']
                     else '{}'::text[] end
    from (select private.hidden_names_base(p_screen, p_ruled_only) as n) base
$$;
create function private.locked(p_screen text, p_new boolean) returns jsonb
language sql stable security definer set search_path = '' as $$
    select l || case when p_screen = 'bora_entry' and l ? 'lbs_per_bag'
                     then jsonb_build_object('unit_per_bag', l -> 'lbs_per_bag') else '{}'::jsonb end
             || case when p_screen = 'bora_entry' and l ? 'weighed_lbs'
                     then jsonb_build_object('unit_weighed', l -> 'weighed_lbs') else '{}'::jsonb end
    from (select private.locked_base(p_screen, p_new) as l) base
$$;
revoke all on function private.hidden_names(text, boolean), private.locked(text, boolean) from public, anon;
grant execute on function private.hidden_names(text, boolean) to authenticated;

create function private.to_lbs(p_value numeric, p_unit text) returns numeric
language sql immutable set search_path = '' as $$
    select round(p_value * case p_unit when 'kg' then 1 when 'g' then 0.001 when 'lb' then 0.45359237
                                       when 'oz' then 0.028349523125 when 't' then 1000 end / 0.45359237, 6)
$$;

-- the line as the calculations take it: its Pounds worked out from the typed figures, never from a sent conversion
create function private.bora_weights(line jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_unit text := coalesce(nullif(line ->> 'weight_unit', ''), 'lb');
begin
    if v_unit not in ('lb', 'kg', 'g', 'oz', 't') then
        perform private.block('weight_unit', 'weight unit must be lb, kg, g, oz or t');
    end if;
    if v_unit = 'lb' then
        return line;
    end if;
    if coalesce(line ->> 'unit_per_bag', '') <> '' then
        line := line || jsonb_build_object('lbs_per_bag',
            private.to_lbs(private.num(line, 'unit_per_bag', null, true), v_unit)::text);
    elsif coalesce(line ->> 'lbs_per_bag', '') <> '' then
        perform private.block('lbs_per_bag', 'required');  -- Pounds are never read as another unit
    end if;
    line := line - 'weighed_lbs' - 'total_lbs';
    if coalesce(line ->> 'unit_weighed', '') <> '' then
        line := line || jsonb_build_object('weighed_lbs',
            private.to_lbs(private.num(line, 'unit_weighed', null, true), v_unit)::text);
    end if;
    return line;
end $$;

-- an app from before units does not send one: it may not rewrite a line typed in another unit
create function private.keep_weight_unit(line jsonb, old jsonb) returns void
language plpgsql security definer set search_path = '' as $$
begin
    if coalesce(old ->> 'weight_unit', 'lb') <> 'lb' and not line ? 'weight_unit' then
        perform private.block('lines', 'this entry has another weight unit: update StockFlow on this PC to edit it');
    end if;
end $$;

-- the keys a saved line keeps (only those the line has, so what was saved before this looks as it did)
create function private.unit_keys(line jsonb) returns jsonb
language sql immutable set search_path = '' as $$
    select case when not line ? 'weight_unit' then '{}'::jsonb else
        jsonb_strip_nulls(jsonb_build_object(
            'weight_unit', coalesce(nullif(line ->> 'weight_unit', ''), 'lb'),
            'unit_per_bag', case when line ->> 'weight_unit' <> 'lb'
                                 then private.txt((nullif(line ->> 'unit_per_bag', ''))::numeric) end,
            'unit_weighed', case when line ->> 'weight_unit' <> 'lb'
                                 then private.txt((nullif(line ->> 'unit_weighed', ''))::numeric) end)) end
$$;
revoke all on function private.to_lbs(numeric, text), private.bora_weights(jsonb),
    private.keep_weight_unit(jsonb, jsonb), private.unit_keys(jsonb) from public, anon, authenticated;

-- whatever writes an entry, a line holds no other unit
create function private.weight_units_ok(data jsonb) returns boolean
language sql immutable set search_path = '' as $$
    select not exists (
        select 1 from jsonb_array_elements(case when jsonb_typeof(data -> 'lines') = 'array' then data -> 'lines'
                                                else '[]'::jsonb end) l
        where l.value ? 'weight_unit' and coalesce(l.value ->> 'weight_unit', '') not in ('lb', 'kg', 'g', 'oz', 't'))
$$;
alter table public.document add constraint document_weight_unit_check
    check (doc_type <> 'bora_entry' or private.weight_units_ok(data));

do $$
declare
    v_def text := pg_get_functiondef('private.doc_bora_entry(jsonb, jsonb)'::regprocedure);
    v_pair text[];
begin
    foreach v_pair slice 1 in array array[
        ['v_use := private.one_of(v_line, ''use''', 'v_line := private.bora_weights(v_line);
        v_use := private.one_of(v_line, ''use'''],
        ['if v_old is not null and (v_old ->> ''bags'')', 'perform private.keep_weight_unit(v_line, v_old);
        if v_old is not null and (v_old ->> ''bags'')'],
        ['''amount'', private.txt(v_amount))', '''amount'', private.txt(v_amount)) || private.unit_keys(v_line)']]
    loop
        if position(v_pair[1] in v_def) = 0 then
            raise exception 'doc_bora_entry no longer holds: %', v_pair[1];
        end if;
        v_def := replace(v_def, v_pair[1], v_pair[2]);
    end loop;
    execute v_def;
end $$;
