-- P1-13: remembers that the Owner has chosen the "(setting)" permission cells (PERM-12, OQ-04, OQ-05).
create table public.setup_state (
    key      text primary key,
    done_at  timestamptz not null default now(),
    done_by  uuid not null
);
alter table public.setup_state enable row level security;       -- no client policies: RPC only
revoke all on public.setup_state from anon, authenticated;

create function public.sf_admin_setup_state() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    return jsonb_build_object('status', 'ok',
        'done', exists (select 1 from public.setup_state s where s.key = 'permission_settings'));
end $$;

create function public.sf_admin_finish_setup() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    insert into public.setup_state (key, done_by) values ('permission_settings', (select auth.uid()))
    on conflict (key) do nothing;
    return jsonb_build_object('status', 'applied');
end $$;
revoke all on function public.sf_admin_setup_state(), public.sf_admin_finish_setup() from public, anon;
grant execute on function public.sf_admin_setup_state(), public.sf_admin_finish_setup() to authenticated;
