-- PY-03 (PRD v3 Part 11 §7.2, FIN-65): the Contract Rate Card. A null quality, grade or loom type means all.
-- Written through private.upsert_master; pay data, so it needs view_salaries too (PERM-09).
create sequence public.rate_card_no_seq;
create function private.next_rate_no() returns text
language sql security definer set search_path = '' as $$
    select coalesce(private.setting('number_prefixes')::jsonb ->> 'rate_card', 'RC-')
           || lpad(nextval('public.rate_card_no_seq')::text, 4, '0')
$$;
revoke all on function private.next_rate_no() from public, anon, authenticated;

create table public.rate_card (
    id             uuid primary key,
    rate_no        text not null unique default private.next_rate_no(),
    job            text not null check (length(btrim(job)) > 0),
    basis          text not null check (basis in ('meter', 'piece', 'beam', 'day')),
    quality_id     uuid references public.quality (id),
    grade          text,
    loom_type      text check (loom_type in ('Normal Power Loom', 'Automatic Loom', 'Air Jet')),
    rate           numeric not null check (rate >= 0 and rate < 'Infinity'),
    effective_from date not null,
    effective_to   date check (effective_to >= effective_from),
    notes          text,
    active         boolean not null default true,
    version        integer not null default 1,
    change_id      bigint not null default nextval('public.change_seq'),
    created_by     uuid,
    created_at     timestamptz not null default now(),
    updated_at     timestamptz not null default now()
);
create index rate_card_change_id_idx on public.rate_card (change_id);
create index rate_card_quality_idx on public.rate_card (quality_id);
create trigger rate_card_change_id before insert or update on public.rate_card
    for each row execute function private.stamp_change_id();
alter table public.rate_card enable row level security;
revoke all on public.rate_card from anon, authenticated;
grant select on public.rate_card to authenticated;
create policy rate_card_read on public.rate_card for select to authenticated
    using ((select private.has_flag('view_salaries')) and (select private.has_perm('payroll.rate_card', 'view')));
create policy rate_card_nothing_hidden on public.rate_card as restrictive for select to authenticated
    using ((select cardinality(private.hidden_names('rate_card')) = 0));

insert into public.field_def (key, required, has_default, flag, system) values
    ('rate_card.job', true, false, null, false),
    ('rate_card.basis', true, false, null, false),
    ('rate_card.quality_id', false, false, null, false),
    ('rate_card.grade', false, false, null, false),
    ('rate_card.loom_type', false, false, null, false),
    ('rate_card.rate', true, false, 'view_salaries', false),
    ('rate_card.effective_from', true, false, null, false),
    ('rate_card.effective_to', false, false, null, false),
    ('rate_card.notes', false, false, null, false),
    ('rate_card.active', false, false, null, false);

create function private.rate_card_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_new jsonb := coalesce(old, '{}') || payload;
    v_key text;
begin
    if payload ->> 'rate' is not null
       and (select s.level from private.field_state('rate_card.rate') s) <> 'editable' then
        return 'PERM: role may not set pay rates';
    end if;
    if not private.feature_on('contract_pay') then
        return 'job: Contract pay is switched off in Feature Control';
    end if;
    foreach v_key in array array['job', 'grade'] loop
        if v_new ->> v_key is not null and v_new ->> v_key is distinct from old ->> v_key
           and not exists (select 1 from public.list_item i
                           where i.kind = v_key and i.code = v_new ->> v_key and i.active) then
            return v_key || ': choose from the list';
        end if;
    end loop;
    if coalesce((v_new ->> 'active')::boolean, true) then
        perform pg_advisory_xact_lock(hashtext('rate_card'));  -- two PCs saving the same rate at once
        if exists (select 1 from public.rate_card r
                   where r.id <> (payload ->> 'id')::uuid and r.active and r.job = v_new ->> 'job'
                     and r.basis = v_new ->> 'basis'
                     and r.quality_id is not distinct from (v_new ->> 'quality_id')::uuid
                     and r.grade is not distinct from v_new ->> 'grade'
                     and r.loom_type is not distinct from v_new ->> 'loom_type'
                     and r.effective_from = (v_new ->> 'effective_from')::date) then
            return 'effective_from: there is already a rate for this from that date';
        end if;
    end if;
    return null;
end $$;

create function public.sf_upsert_rate_card(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('rate_card', 'payroll.rate_card', array['job', 'basis', 'quality_id', 'grade',
        'loom_type', 'rate', 'effective_from', 'effective_to', 'notes', 'active'], 'rate_no', 'rate_card_before', null,
        payload)
$$;

create function public.sf_pull_rate_cards(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('rate_card');
begin
    if private.current_app_role() is null or not private.has_flag('view_salaries')
       or not private.has_perm('payroll.rate_card', 'view') then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object('rate', t.rate::text)) - v_hidden
        from public.rate_card t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

revoke all on function private.rate_card_before(jsonb, jsonb) from public, anon, authenticated;
revoke all on function public.sf_upsert_rate_card(jsonb), public.sf_pull_rate_cards(bigint, integer) from public, anon;
grant execute on function public.sf_upsert_rate_card(jsonb), public.sf_pull_rate_cards(bigint, integer) to authenticated;

-- orphaned entries can be approved like the others (SYNC-22)
do $$
declare
    v_src text := pg_get_functiondef('public.sf_approve_entry(text,uuid,text,jsonb)'::regprocedure);
    v_at constant text := $a$when 'sf_set_field_rule' then$a$;
begin
    if position(v_at in v_src) = 0 then
        raise exception 'sf_approve_entry is not as expected';
    end if;
    execute replace(v_src, v_at,
        $b$when 'sf_upsert_rate_card' then v_result := public.sf_upsert_rate_card(payload);
        $b$ || v_at);
end $$;
