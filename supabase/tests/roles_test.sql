-- P1-04: a custom role made by the Owner (copy and tick, PERM-02). Here a Guard who only adds gatepasses.
insert into auth.users values ('00000000-0000-0000-0000-0000000000a4');
insert into public.app_role (role, name, built_in, copied_from) values ('guard', 'Guard', false, 'viewer');
insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel)
select 'guard', sub_menu, sub_menu in ('gate.inward', 'gate.outward'), sub_menu in ('gate.inward', 'gate.outward'),
       false, false
from public.permission_item;
insert into public.role_flag (role) values ('guard');
insert into public.app_user (user_id, full_name, role) values ('00000000-0000-0000-0000-0000000000a4', 'Guard', 'guard');

do $$
declare allowed text;
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000a4', true);
    set local role authenticated;
    select string_agg(i.sub_menu || ':' || a.action, ' ' order by i.sub_menu, a.action) into allowed
    from public.permission_item i cross join unnest(array['view', 'add', 'edit', 'cancel']) as a(action)
    where private.has_perm(i.sub_menu, a.action);
    assert allowed = 'gate.inward:add gate.inward:view gate.outward:add gate.outward:view', allowed;
    reset role;

    begin
        insert into public.app_user (user_id, full_name, role) values (gen_random_uuid(), 'x', 'pilot');
        raise exception 'a role that does not exist should be refused';
    exception when foreign_key_violation then null;
    end;

    update public.app_role set active = false where role = 'guard';   -- roles are retired, never deleted
    set local role authenticated;
    assert not private.has_perm('gate.inward', 'add'), 'a retired role must grant nothing';
    reset role;
    raise notice 'Custom role checks passed';
end $$;
