-- P12-05 (PRD Part 14 §10.6; BR-10, PERM-10, PERM-11): the Audit Log read side. The log stays append-only
-- (20261222000000); this adds one paged read with the PRD action names, old and new values and the reason.
-- Security definer so that user names can be shown; it repeats the two checks of the table's read policies.

create index if not exists audit_log_at_idx on public.audit_log (at desc, id desc);

create function private.audit_action(p_action text, p_detail jsonb) returns text
language sql immutable set search_path = '' as $$
    select case
        when p_action = 'upsert_applied' then
            case when coalesce(p_detail -> 'old', 'null'::jsonb) = 'null'::jsonb then 'Created' else 'Edited' end
        when p_action in ('upsert_rejected', 'upsert_conflict') then 'Refused'
        when p_action = 'Cancel entry' then 'Cancelled'
        when p_action = 'Approve entry' then 'Approved'
        when p_action = 'password_changed' then 'Edited'
        else p_action
    end
$$;
revoke all on function private.audit_action(text, jsonb) from public, anon, authenticated;

create function public.sf_audit_log(p_from date default null, p_to date default null, p_user uuid default null,
                                    p_action text default null, p_entity text default null,
                                    p_before_id bigint default null, p_limit integer default 500)
returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare
    v_rows jsonb;
begin
    if (select auth.uid()) is null or not private.has_perm('admin.audit_log', 'view') then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: role may not read the audit log');
    end if;
    if private.hides_anything() then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: your role has hidden fields');
    end if;
    select coalesce(jsonb_agg(to_jsonb(x) order by x.id desc), '[]'::jsonb) into v_rows from (
        select a.id, a.at, a.user_id, coalesce(u.full_name, '') as user_name,
               private.audit_action(a.action, a.detail) as action, a.entity, a.entity_id,
               a.detail -> 'old' as old, a.detail -> 'new' as new, a.detail ->> 'reason' as reason
          from public.audit_log a left join public.app_user u on u.user_id = a.user_id
         where (p_from is null or (a.at at time zone 'Asia/Karachi')::date >= p_from)
           and (p_to is null or (a.at at time zone 'Asia/Karachi')::date <= p_to)
           and (p_user is null or a.user_id = p_user)
           and (p_action is null or private.audit_action(a.action, a.detail) = p_action)
           and (p_entity is null or a.entity = p_entity)
           and (p_before_id is null or a.id < p_before_id)
         order by a.id desc
         limit least(greatest(coalesce(p_limit, 500), 1), 2000)
    ) x;
    return jsonb_build_object('status', 'ok', 'rows', v_rows);
end $$;
revoke all on function public.sf_audit_log(date, date, uuid, text, text, bigint, integer) from public, anon;
grant execute on function public.sf_audit_log(date, date, uuid, text, text, bigint, integer) to authenticated;
