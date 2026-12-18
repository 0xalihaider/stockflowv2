-- P5-44 (PRD Part 12 §9.2, PERM-02, PERM-E3, PD-39): cost figures never reach a PC whose role may not see costs.
-- Until now every role that may view an operations screen was sent the whole document, rates and bill amounts
-- included, and only the screen hid them. Now the server removes the keys listed in the setting `cost_fields`
-- (Owner can edit the list) from what it sends to a role without view_costs_profit, and nobody reads the table
-- directly any more: the only way to read documents is sf_pull_documents.

insert into public.app_setting (key, value) values
    ('cost_fields', '["rate", "rate_per_lb", "rate_per_10", "amount", "bill_total", "paid_now", "received_now", "expected_bill", "bill", "cost", "than_cost", "beam_cost", "value", "conversion_amount"]');

alter function private.setting_ok(text, jsonb) rename to setting_ok_p5;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    case
        when v is null then return false;
        when k = 'cost_fields' then
            return jsonb_typeof(v) = 'array'
               and not exists (select 1 from jsonb_array_elements(v) e
                               where jsonb_typeof(e) <> 'string' or (e #>> '{}') !~ '^[a-z][a-z0-9_]{0,40}$')
               and (select count(distinct e) = count(*) from jsonb_array_elements(v) e);
        else return private.setting_ok_p5(k, v);
    end case;
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

-- a copy of a JSON value without the named keys, at every depth
create function private.strip_keys(j jsonb, keys text[]) returns jsonb
language plpgsql immutable set search_path = '' as $$
declare
    r jsonb;
    k text;
    v jsonb;
begin
    case jsonb_typeof(j)
        when 'object' then
            r := '{}'::jsonb;
            for k, v in select key, value from jsonb_each(j) loop
                if not (k = any (keys)) then
                    r := r || jsonb_build_object(k, private.strip_keys(v, keys));
                end if;
            end loop;
            return r;
        when 'array' then
            return coalesce((select jsonb_agg(private.strip_keys(e, keys) order by n)
                             from jsonb_array_elements(j) with ordinality as t(e, n)), '[]'::jsonb);
        else
            return j;
    end case;
end $$;
revoke all on function private.strip_keys(jsonb, text[]) from public, anon, authenticated;

create function private.cost_keys() returns text[]
language sql stable security definer set search_path = '' as $$
    select coalesce(array(select jsonb_array_elements_text(value) from public.app_setting where key = 'cost_fields'),
                    '{}'::text[])
$$;
revoke all on function private.cost_keys() from public, anon, authenticated;

-- the one way to read documents; it checks the screen permission itself and strips costs for other roles
create or replace function public.sf_pull_documents(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_costs boolean := private.has_flag('view_costs_profit');
    v_keys  text[] := private.cost_keys();
begin
    if (select auth.uid()) is null or private.current_app_role() is null then
        return;
    end if;
    return query
        select case when v_costs then to_jsonb(t)
                    else to_jsonb(t) || jsonb_build_object('data', private.strip_keys(t.data, v_keys)) end
        from public.document t
        where t.change_id > since and private.has_perm(private.doc_menu(t.doc_type), 'view')
        order by t.change_id
        limit least(max_rows, 2000);
end $$;
revoke all on function public.sf_pull_documents(bigint, integer) from public, anon;
grant execute on function public.sf_pull_documents(bigint, integer) to authenticated;

drop policy document_read on public.document;
revoke select on public.document from authenticated;
