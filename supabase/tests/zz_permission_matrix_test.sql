-- P12-07 (PERM-02, PERM-E6): generated over every public function and table, so a new one is covered at once.
do $$
declare
    f record;
    t record;
begin
    -- without a session only the two sign-in helpers may be called
    for f in select p.oid::regprocedure as name, p.proname from pg_proc p
              where p.pronamespace = 'public'::regnamespace and p.proname like 'sf\_%' loop
        if f.proname <> 'sf_record_failed_login' then
            assert not has_function_privilege('anon', f.name, 'execute'), 'anon may call ' || f.name;
        end if;
    end loop;
    -- no client writes a table directly, and every table has row level security
    for t in select c.oid::regclass as name, c.relrowsecurity from pg_class c
              where c.relnamespace = 'public'::regnamespace and c.relkind = 'r' loop
        assert t.relrowsecurity, 'no row level security on ' || t.name;
        assert not has_table_privilege('authenticated', t.name, 'insert, update, delete, truncate'),
            'authenticated may write ' || t.name;
        assert not has_table_privilege('anon', t.name, 'select, insert, update, delete, truncate'),
            'anon may reach ' || t.name;
    end loop;
end $$;
