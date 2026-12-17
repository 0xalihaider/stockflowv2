-- P2-04: send money to the desktop app as text. A JSON number is read as a float, and amounts must stay exact.
-- Same name and arguments as before; rows are now JSON objects. RLS still applies (security invoker).

drop function public.sf_pull_parties(bigint, integer);

create function public.sf_pull_parties(since bigint, max_rows integer default 500)
returns setof jsonb
language sql stable security invoker set search_path = '' as $$
    select to_jsonb(p) || jsonb_build_object('credit_limit', p.credit_limit::text)
    from public.party p
    where p.change_id > since
    order by p.change_id
    limit least(max_rows, 2000)
$$;

revoke all on function public.sf_pull_parties(bigint, integer) from public, anon;
grant execute on function public.sf_pull_parties(bigint, integer) to authenticated;
