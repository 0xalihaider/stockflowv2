-- StockFlow server foundation for Supabase (PostgreSQL). Apply with the Supabase CLI (`supabase db push`)
-- or paste into the SQL editor of a STAGING project first. Never edit after release; add a new file.
--
-- Security model (PERM-02, SYNC-04, SYNC-12):
--   * The desktop app ships only the publishable key and signs users in (authenticated role).
--   * RLS is enabled on every table. Clients get SELECT policies only; all writes go through
--     SECURITY DEFINER RPC functions that re-check role permissions and business rules.
--   * Every write RPC is idempotent by client_doc_id (SYNC-03) and checks row versions for masters (SYNC-10).

create schema if not exists private;          -- not exposed through the Data API
revoke all on schema private from public, anon, authenticated;
grant usage on schema private to authenticated;

-- ---------------------------------------------------------------- users and permissions (PRD Part 12)
create table public.app_user (
    user_id     uuid primary key references auth.users (id),
    full_name   text not null,
    role        text not null check (role in ('owner', 'manager', 'accountant', 'viewer')),
    active      boolean not null default true,              -- users are never deleted (PERM-04)
    created_at  timestamptz not null default now()
);

create table public.role_permission (
    role        text not null,
    sub_menu    text not null,
    can_view    boolean not null default false,
    can_add     boolean not null default false,
    can_edit    boolean not null default false,
    can_cancel  boolean not null default false,
    primary key (role, sub_menu)
);
-- Seed: Masters > Parties row of the PRD permission table (A V E | A V | V | V). Add the other rows
-- from PERMISSIONS_REFERENCE.md as each screen is built.
insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel) values
    ('owner', 'parties', true, true, true, false),
    ('manager', 'parties', true, true, false, false),
    ('accountant', 'parties', true, false, false, false),
    ('viewer', 'parties', true, false, false, false);

create function private.current_app_role() returns text
language sql stable security definer set search_path = '' as $$
    select u.role from public.app_user u where u.user_id = (select auth.uid()) and u.active
$$;

create function private.has_perm(p_sub_menu text, p_action text) returns boolean
language sql stable security definer set search_path = '' as $$
    select coalesce((
        select case p_action when 'view' then rp.can_view when 'add' then rp.can_add
                             when 'edit' then rp.can_edit when 'cancel' then rp.can_cancel else false end
        from public.role_permission rp
        where rp.role = private.current_app_role() and rp.sub_menu = p_sub_menu), false)
$$;

-- ---------------------------------------------------------------- sync bookkeeping
create sequence public.change_seq;              -- pull cursor (SYNC-11): server-assigned, monotonic

create table public.applied_doc (
    client_doc_id  uuid primary key,             -- idempotency key (SYNC-03)
    rpc            text not null,
    user_id        uuid not null,
    result         jsonb not null default '{}'::jsonb,
    received_at    timestamptz not null default now()   -- server time is authoritative (SYNC-18)
);

create table public.audit_log (
    id          bigint generated always as identity primary key,
    at          timestamptz not null default now(),
    user_id     uuid,
    action      text not null,
    entity      text not null,
    entity_id   text not null,
    detail      jsonb not null default '{}'::jsonb
);

-- ---------------------------------------------------------------- Parties (PRD Part 10 §7.1, subset)
create sequence public.party_code_seq;

create table public.party (
    id            uuid primary key,                                  -- created on the client
    party_code    text not null unique
                  default ('P-' || lpad(nextval('public.party_code_seq')::text, 4, '0')),
    party_name    text not null check (length(btrim(party_name)) > 0),
    party_type    text not null check (party_type in ('Company', 'Person')),
    roles         text[] not null check (cardinality(roles) > 0 and roles <@ array['Supplier', 'Buyer',
                      'Sizing Unit', 'Job Work Client', 'Transporter', 'Waste Buyer', 'Other']),
    phone         text,
    city          text,
    credit_limit  numeric not null default 0 check (credit_limit >= 0),  -- precision: EQ-01 (open)
    active        boolean not null default true,
    version       integer not null default 1,
    change_id     bigint not null default nextval('public.change_seq'),
    created_by    uuid not null,
    created_at    timestamptz not null default now(),
    updated_at    timestamptz not null default now()
);
create index party_change_id_idx on public.party (change_id);

-- ---------------------------------------------------------------- RLS
alter table public.app_user enable row level security;
alter table public.role_permission enable row level security;
alter table public.applied_doc enable row level security;     -- no client policies: RPC only
alter table public.audit_log enable row level security;       -- no client policies yet
alter table public.party enable row level security;

create policy app_user_self_read on public.app_user for select to authenticated
    using (user_id = (select auth.uid()));
create policy role_permission_read on public.role_permission for select to authenticated using (true);
create policy party_read on public.party for select to authenticated
    using ((select private.has_perm('parties', 'view')));
-- deliberately no INSERT/UPDATE/DELETE policies: writes only through sf_upsert_party

-- ---------------------------------------------------------------- write RPC
create function public.sf_upsert_party(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid      uuid := (select auth.uid());
    v_doc      uuid := (payload ->> 'client_doc_id')::uuid;
    v_id       uuid := (payload ->> 'id')::uuid;
    v_base     integer := coalesce((payload ->> 'base_version')::integer, 0);
    v_limit    numeric := coalesce((payload ->> 'credit_limit')::numeric, 0);
    v_roles    text[] := case when jsonb_typeof(payload -> 'roles') = 'array'
                             then array(select jsonb_array_elements_text(payload -> 'roles')) else '{}' end;
    v_role     text := private.current_app_role();
    v_existing public.party;
    v_result   jsonb;
    v_claimed  uuid;
begin
    if v_uid is null or v_role is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_id is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and id are required');
    end if;

    -- claim the idempotency key; a concurrent duplicate waits here, then sees the stored result
    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_upsert_party', v_uid)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
          into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;

    select * into v_existing from public.party where id = v_id for update;

    if v_existing.id is null then
        if v_base <> 0 then
            v_result := jsonb_build_object('status', 'conflict', 'reason', 'party does not exist on server');
        elsif not private.has_perm('parties', 'add') then
            v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: role may not add parties');
        elsif v_limit <> 0 and v_role <> 'owner' then
            v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner sets credit limits');
        else
            insert into public.party (id, party_name, party_type, roles, phone, city, credit_limit, created_by)
            values (v_id, btrim(payload ->> 'party_name'), payload ->> 'party_type', v_roles,
                    payload ->> 'phone', payload ->> 'city', v_limit, v_uid)
            returning * into v_existing;
            v_result := jsonb_build_object('status', 'applied', 'version', v_existing.version,
                                           'party_code', v_existing.party_code);
        end if;
    elsif not private.has_perm('parties', 'edit') then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: role may not edit parties');
    elsif v_existing.version <> v_base then
        v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                       'version', v_existing.version);
    elsif v_limit <> v_existing.credit_limit and v_role <> 'owner' then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner edits credit limits');
    else
        update public.party set party_name = btrim(payload ->> 'party_name'), party_type = payload ->> 'party_type',
               roles = v_roles, phone = payload ->> 'phone', city = payload ->> 'city', credit_limit = v_limit,
               version = version + 1, change_id = nextval('public.change_seq'), updated_at = now()
         where id = v_id
        returning * into v_existing;
        v_result := jsonb_build_object('status', 'applied', 'version', v_existing.version,
                                       'party_code', v_existing.party_code);
    end if;

    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'upsert_' || (v_result ->> 'status'), 'party', v_id::text, payload);
    return v_result;
exception
    when check_violation or not_null_violation or invalid_text_representation then
        -- business validation failed: record the rejection under the same key so replays get the same answer
        v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
        insert into public.applied_doc (client_doc_id, rpc, user_id, result)
        values (v_doc, 'sf_upsert_party', v_uid, v_result)
        on conflict (client_doc_id) do update set result = excluded.result;
        return v_result;
end;
$$;

-- pull: changes since a cursor, RLS applies (security invoker)
create function public.sf_pull_parties(since bigint, max_rows integer default 500)
returns setof public.party
language sql stable security invoker set search_path = '' as $$
    select * from public.party where change_id > since order by change_id limit least(max_rows, 2000)
$$;

revoke all on function public.sf_upsert_party(jsonb) from public, anon;
revoke all on function public.sf_pull_parties(bigint, integer) from public, anon;
revoke all on function private.current_app_role() from public, anon;
revoke all on function private.has_perm(text, text) from public, anon;
grant execute on function public.sf_upsert_party(jsonb) to authenticated;
grant execute on function public.sf_pull_parties(bigint, integer) to authenticated;
grant execute on function private.current_app_role() to authenticated;
grant execute on function private.has_perm(text, text) to authenticated;
grant select on public.party, public.app_user, public.role_permission to authenticated;
