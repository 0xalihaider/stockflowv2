-- Custom roles (PRD Part 12 §9.2): the Owner copies a role and ticks or unticks permissions.
-- Roles replace the four-value constraint on app_user. They are retired (active = false), never deleted.

create table public.app_role (
    role         text primary key check (role ~ '^[a-z][a-z0-9_]{1,39}$'),
    name         text not null unique check (length(btrim(name)) > 0),
    built_in     boolean not null default false,
    copied_from  text references public.app_role (role),
    active       boolean not null default true,
    created_at   timestamptz not null default now()
);
insert into public.app_role (role, name, built_in) values
    ('owner', 'Owner', true), ('manager', 'Manager', true),
    ('accountant', 'Accountant', true), ('viewer', 'Viewer', true);

alter table public.app_user drop constraint app_user_role_check;
alter table public.app_user
    add constraint app_user_role_fk foreign key (role) references public.app_role (role);
alter table public.role_permission
    add constraint role_permission_role_fk foreign key (role) references public.app_role (role);
alter table public.role_flag
    add constraint role_flag_role_fk foreign key (role) references public.app_role (role);
create index app_user_role_idx on public.app_user (role);

alter table public.app_role enable row level security;
create policy app_role_read on public.app_role for select to authenticated using (true);
revoke all on public.app_role from anon, authenticated;
grant select on public.app_role to authenticated;

create or replace function private.current_app_role() returns text
language sql stable security definer set search_path = '' as $$
    select u.role from public.app_user u
    join public.app_role r on r.role = u.role and r.active
    where u.user_id = (select auth.uid()) and u.active
$$;
