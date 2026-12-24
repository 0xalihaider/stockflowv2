-- Every server list of earning source types names all of them (earnings.EARNING_SOURCES): a patch that misses one
-- reverses or forgets the pay of packers and than tools.
do $$
declare
    v_bad text;
begin
    select string_agg(x.name, ', ') into v_bad from (
        select p.oid::regprocedure::text as name, replace(p.prosrc, '''''', '''') as body
          from pg_proc p join pg_namespace n on n.oid = p.pronamespace where n.nspname in ('private', 'public')
        union all
        select schemaname || '.' || viewname, definition from pg_views where schemaname in ('private', 'public')
    ) x
     where x.body ~ '''doffing''(::text)?, ''beam_loading''(::text)?, ''production'''
       and not (x.body ~ '''inhouse_packing''' and x.body ~ '''unpack''' and x.body ~ '''than_tool''');
    assert v_bad is null, 'earning types missing in: ' || v_bad;
end $$;

-- every screen that offers a photo (ui specs with photo=True) has a place to upload it
do $$
declare
    v_missing text;
begin
    select string_agg(e, ', ') into v_missing
      from unnest(array['bora_entry', 'sizing_output', 'process_receipt', 'sales_invoice', 'other_sale',
                        'dispatch_gatepass', 'purchase_bill', 'receipt', 'expense', 'employee', 'design']) e
     where not exists (select 1 from private.attachment_kind k where k.entity = e);
    assert v_missing is null, 'no attachment kind: ' || v_missing;
end $$;
