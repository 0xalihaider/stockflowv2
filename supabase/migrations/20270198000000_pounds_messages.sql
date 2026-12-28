-- The unit is shown as "Pounds". Only the text of refusal and warning messages changes; stored unit codes, field
-- names and every calculation stay as they are. Rewritten in place so each function keeps its latest body and grants.
do $$
declare
    f record;
    d text;
begin
    for f in select p.oid from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where n.nspname in ('public', 'private') and p.prokind = 'f'
               and (p.prosrc like '%\%s lbs%' or p.prosrc like '% lbs of the client%') loop
        d := pg_get_functiondef(f.oid);
        d := replace(replace(d, '%s lbs', '%s Pounds'), ' lbs of the client', ' Pounds of the client');
        execute d;
    end loop;
end $$;
