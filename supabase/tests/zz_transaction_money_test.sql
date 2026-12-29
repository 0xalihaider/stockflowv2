-- PD-91 (20270205): Manager and Accountant are sent the amounts and rates of entries; cost figures and Viewer are not.
begin;
insert into auth.users (id) values ('1c000000-0000-0000-0000-000000000001'),
    ('1c000000-0000-0000-0000-000000000003') on conflict do nothing;
insert into public.app_user (user_id, full_name, role) values
    ('1c000000-0000-0000-0000-000000000001', 'AmountM', 'manager'),
    ('1c000000-0000-0000-0000-000000000003', 'AmountV', 'viewer');
delete from public.field_rule where field_key like 'bora_entry.%' or field_key like 'sales_invoice.%';
do $$
begin
    perform set_config('request.jwt.claim.sub', '1c000000-0000-0000-0000-000000000001', true);
    assert not (private.doc_hidden('bora_entry') && array['amount', 'bill_total', 'rate_per_10', 'rate_per_lb', 'paid_now']),
        'manager is not sent the entry amounts';
    assert not (private.doc_hidden('sales_invoice') && array['rate', 'amount', 'received_now']), 'sales amounts';
    assert private.doc_hidden('sales_invoice') @> array['cost_of_goods', 'gross_profit'], 'cost figures must stay hidden';
    perform set_config('request.jwt.claim.sub', '1c000000-0000-0000-0000-000000000003', true);
    assert private.doc_hidden('bora_entry') @> array['amount', 'bill_total'], 'viewer must stay as before';
    assert private.doc_hidden('sales_invoice') @> array['rate', 'amount'], 'viewer sales amounts';
    raise notice 'Transaction amount checks passed';
end $$;
rollback;
