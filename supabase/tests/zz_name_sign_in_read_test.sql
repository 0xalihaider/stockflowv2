-- The name-sign-in function reads app_user as service_role; a deployed project grants it nothing by itself.
do $$
begin
    assert has_column_privilege('service_role', 'public.app_user', 'user_id', 'select'), 'service_role reads user_id';
    assert has_column_privilege('service_role', 'public.app_user', 'user_name', 'select'), 'service_role reads user_name';
    assert not has_column_privilege('service_role', 'public.app_user', 'role', 'update'), 'and may not change a role';
end $$;
