-- Phase 8 added the cheque_status, ledger_entry and month_lock series, but the check of 20270118 still wanted the
-- older count, so the server refused every change of the prefixes. Same rules as domain/settings.py (SYNC-12).
-- Opening Stock had no series at all, so no opening entry could be numbered.

alter function private.setting_ok(text, jsonb) rename to setting_ok_p11;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k is distinct from 'number_prefixes' then
        return private.setting_ok_p11(k, v);
    end if;
    if v is null or jsonb_typeof(v) <> 'object' then
        return false;
    end if;
    return v @> '{"wage_sheet": "WG-", "gatepass_in": "GP-IN-", "gatepass_out": "GP-OUT-", "waste_sale": "WS-"}'::jsonb
       and v ?& array['bora_entry', 'sizing_input', 'sizing_output', 'beam_loading', 'production', 'than', 'sales_invoice', 'sales_return', 'job_work_order', 'job_work_delivery', 'purchase_bill', 'payment', 'receipt', 'expense', 'salary_sheet', 'wage_sheet', 'advance', 'gatepass_in', 'gatepass_out', 'waste_sale', 'stock_adjustment', 'yarn_return', 'direct_beam', 'process_issue', 'process_receipt', 'packing', 'dispatch_gatepass', 'other_sale', 'waste_disposal', 'contract_sheet', 'pay_worker', 'rate_card', 'printed_lot', 'packed_lot', 'beam_transfer', 'loom_status', 'bana_issue', 'yarn_use_change', 'than_tool', 'repack', 'client_yarn_return', 'earning_adjustment', 'debit_note', 'account_transfer', 'cash_closing', 'final_settlement', 'cheque_status', 'ledger_entry', 'month_lock', 'opening_stock']
       and (select count(*) = 50 and count(distinct p.value) = count(*)
                   and bool_and(jsonb_typeof(p.value) = 'string'
                                and (p.value #>> '{}') ~ '^[A-Z][A-Z0-9-]{0,10}-$')
              from jsonb_each(v) p);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

update public.app_setting set value = value || '{"opening_stock": "OPN-"}' where key = 'number_prefixes';
