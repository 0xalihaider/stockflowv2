-- User Name sign-in (PD-21): the name-sign-in Edge Function looks up whose name it is as service_role.
-- A project without automatic grants refused that read, so every name was answered "Wrong user name or password".
grant select (user_id, user_name) on public.app_user to service_role;
