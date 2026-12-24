-- MS-03 (PRD v3 Part 12 §8.2, BR-83): the new quality fields; selvedge ends in Total Ends (F-01); a duplicate
-- recipe name and deactivating a quality with stock are refused. Rates are Owner-edit by default (PD-52).

alter table public.quality
    add column reed_count numeric check (reed_count > 0 and reed_count < 'Infinity'),
    add column ends_per_dent integer check (ends_per_dent > 0),
    add column selvedge_ends integer check (selvedge_ends >= 0),
    add column than_length numeric check (than_length > 0 and than_length < 'Infinity'),
    add column rate_printed numeric check (rate_printed >= 0 and rate_printed < 'Infinity'),
    add column rate_packed numeric check (rate_packed >= 0 and rate_packed < 'Infinity'),
    add column conversion_rate numeric check (conversion_rate >= 0 and conversion_rate < 'Infinity'),
    drop constraint quality_weave_check,
    add constraint quality_weave_check check (weave in ('Plain', 'Twill', 'Satin', 'Dobby', 'Other'));

insert into public.field_def (key, required, has_default, flag, system) values
    ('quality.reed_count', false, false, null, false),
    ('quality.ends_per_dent', false, false, null, false),
    ('quality.selvedge_ends', false, false, null, false),
    ('quality.than_length', false, false, null, false),
    ('quality.rate_printed', false, false, null, false),
    ('quality.rate_packed', false, false, null, false),
    ('quality.conversion_rate', false, false, null, false),
    ('quality.quality_code', false, false, null, false),
    ('quality.total_ends', false, false, null, false),
    ('quality.reed_width', false, false, null, false),
    ('quality.tana_lbs_m', false, false, null, false),
    ('quality.bana_lbs_m', false, false, null, false),
    ('quality.yarn_lbs_m', false, false, null, false),
    ('quality.picks_per_m', false, false, null, false),
    ('quality.gsm', false, false, null, false),
    ('quality.expected_m_day', false, false, null, false),
    ('quality.contract_rate', false, false, null, false),
    ('quality.latest_cost', false, false, 'view_costs_profit', false);

create function private.quality_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_new  jsonb := coalesce(old, '{}') || payload;
    v_id   uuid := (payload ->> 'id')::uuid;
    v_name text := btrim(v_new ->> 'quality_name');
    v_rate text;
begin
    foreach v_rate in array array['sale_rate', 'rate_printed', 'rate_packed', 'conversion_rate'] loop
        if payload ? v_rate and (payload ->> v_rate)::numeric is distinct from (old ->> v_rate)::numeric
           and not private.has_perm('masters.credit_limits', 'edit')
           and not (select s.ruled and s.level = 'editable' from private.field_state('quality.' || v_rate) s) then
            return 'PERM: only the Owner edits rates';
        end if;
    end loop;
    if coalesce((v_new ->> 'active')::boolean, true) then
        perform pg_advisory_xact_lock(hashtext('quality_name'));  -- two PCs saving the same recipe at once
        if exists (select 1 from public.quality q
                   where q.id <> v_id and q.active and lower(btrim(q.quality_name)) = lower(v_name)) then
            return 'quality_name: ' || v_name || ' already exists';
        end if;
    elsif coalesce((old ->> 'active')::boolean, false)
          and (exists (select 1 from public.stock_movement m where m.quality_id = v_id
                       group by m.place, m.unit having sum(m.quantity) <> 0)
               or exists (select 1 from private.beam b where b.quality_id = v_id and b.status <> 'Finished')) then
        return 'active: this quality still has stock';
    end if;
    return null;
end $$;
revoke all on function private.quality_before(jsonb, jsonb) from public, anon, authenticated;

create or replace function public.sf_upsert_quality(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('quality', 'masters.qualities', array['quality_name', 'tana_count', 'tana_yarn_type',
        'bana_count', 'bana_yarn_type', 'epi', 'ppi', 'width_in', 'weave', 'tana_crimp_pct', 'bana_crimp_pct',
        'wastage_pct', 'sale_rate', 'reed_count', 'ends_per_dent', 'selvedge_ends', 'than_length', 'rate_printed',
        'rate_packed', 'conversion_rate', 'active'], 'quality_code', 'quality_before', null, payload)
$$;

create or replace function public.sf_pull_qualities(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('quality');
begin
    if private.current_app_role() is null or not private.has_perm('masters.qualities', 'view') then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object(
            'tana_count', t.tana_count::text,
            'bana_count', t.bana_count::text,
            'epi', t.epi::text,
            'ppi', t.ppi::text,
            'width_in', t.width_in::text,
            'tana_crimp_pct', t.tana_crimp_pct::text,
            'bana_crimp_pct', t.bana_crimp_pct::text,
            'wastage_pct', t.wastage_pct::text,
            'sale_rate', t.sale_rate::text,
            'reed_count', t.reed_count::text,
            'than_length', t.than_length::text,
            'rate_printed', t.rate_printed::text,
            'rate_packed', t.rate_packed::text,
            'conversion_rate', t.conversion_rate::text)) - v_hidden
        from public.quality t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

-- F-01: the default beam ends of a Sizing Input and of client beams count the selvedge, as the app does. The two
-- builders are long; only that one expression changes, and the migration stops if it is not there.
do $$
declare
    f text;
    v_src text;
    v_old constant text := 'v_quality.epi * v_quality.width_in';
begin
    foreach f in array array['private.doc_sizing_input(jsonb,jsonb)', 'private.doc_client_beams(jsonb,jsonb)'] loop
        v_src := pg_get_functiondef(f::regprocedure);
        if position(v_old in v_src) = 0 then
            raise exception '% no longer computes the ends as expected', f;
        end if;
        execute replace(v_src, v_old, v_old || ' + coalesce(v_quality.selvedge_ends, 0)');
    end loop;
end $$;
