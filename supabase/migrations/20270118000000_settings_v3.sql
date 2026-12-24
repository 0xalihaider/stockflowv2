-- P6R-06 (PRD Part 14 §10.8, BR-08, BR-14, SYNC-13): v3 settings and number series.
-- Prefixes the Owner already changed stay; only the new series are added. Retired series (WG-, GP-IN-, GP-OUT-, WS-)
-- keep their prefix, so saved numbers stay valid and no other series can take it.

insert into public.app_setting (key, value) values
    ('weight_tolerance_pct', '"1"'),
    ('sizing_open_alert_days', '15'),
    ('earning_split_method', '"shift_meters"'),
    ('earning_event', '"doffing"'),
    ('minimum_wage_monthly', '"40000"'),
    ('advance_approval_above', '"20000"'),
    ('advance_limit_per_worker', '"50000"'),
    ('overtime_rate_factor', '"1.0"'),
    ('processing_alert_days', '15'),
    ('over_receipt_allowance_pct', '"3"'),
    ('processing_bill_per', '"issue"'),
    ('awaiting_dispatch_alert_days', '3'),
    ('rounding', '{"money": 2, "lbs": 2, "meters": 1, "pieces": 0}'),
    ('label_language', '"en"'),
    ('help_order', '"en_first"');

update public.app_setting set value = '{"yarn_return": "YR-", "direct_beam": "DB-", "process_issue": "PI-", "process_receipt": "PR-P-", "packing": "IP-", "dispatch_gatepass": "GP-", "other_sale": "OS-", "waste_disposal": "WD-", "contract_sheet": "CPS-", "pay_worker": "PW-", "rate_card": "RC-", "printed_lot": "PL-", "packed_lot": "PK-", "beam_transfer": "BT-", "loom_status": "LS-", "bana_issue": "BI-", "yarn_use_change": "YU-", "than_tool": "TT-", "repack": "UR-", "client_yarn_return": "CYR-", "earning_adjustment": "EA-", "debit_note": "DN-", "account_transfer": "AT-", "cash_closing": "DCC-", "final_settlement": "FS-"}'::jsonb || value
 where key = 'number_prefixes';

-- The same checks as domain/settings.py (SYNC-12), on top of the earlier layers.
alter function private.setting_ok(text, jsonb) rename to setting_ok_p6;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    case
        when v is null then return false;
        when k = 'number_prefixes' then  -- replaces the check of 20270102, which knew only the v2 series
            if jsonb_typeof(v) <> 'object' then
                return false;
            end if;
            return v @> '{"wage_sheet": "WG-", "gatepass_in": "GP-IN-", "gatepass_out": "GP-OUT-", "waste_sale": "WS-"}'::jsonb
               and v ?& array['bora_entry', 'sizing_input', 'sizing_output', 'beam_loading', 'production', 'than', 'sales_invoice', 'sales_return', 'job_work_order', 'job_work_delivery', 'purchase_bill', 'payment', 'receipt', 'expense', 'salary_sheet', 'wage_sheet', 'advance', 'gatepass_in', 'gatepass_out', 'waste_sale', 'stock_adjustment', 'yarn_return', 'direct_beam', 'process_issue', 'process_receipt', 'packing', 'dispatch_gatepass', 'other_sale', 'waste_disposal', 'contract_sheet', 'pay_worker', 'rate_card', 'printed_lot', 'packed_lot', 'beam_transfer', 'loom_status', 'bana_issue', 'yarn_use_change', 'than_tool', 'repack', 'client_yarn_return', 'earning_adjustment', 'debit_note', 'account_transfer', 'cash_closing', 'final_settlement']
               and (select count(*) = 46 and count(distinct p.value) = count(*)
                           and bool_and(jsonb_typeof(p.value) = 'string'
                                        and (p.value #>> '{}') ~ '^[A-Z][A-Z0-9-]{0,10}-$')
                    from jsonb_each(v) p);
        when k in ('weight_tolerance_pct', 'over_receipt_allowance_pct') then
            return private.setting_number_ok(v, 100, false);
        when k in ('minimum_wage_monthly', 'advance_approval_above', 'advance_limit_per_worker') then
            return private.setting_number_ok(v, null, false);
        when k = 'overtime_rate_factor' then return private.setting_number_ok(v, null, true);
        when k in ('sizing_open_alert_days', 'processing_alert_days', 'awaiting_dispatch_alert_days') then
            return private.setting_whole_ok(v, 0, 3650);
        when k = 'earning_split_method' then return v in ('"shift_meters"'::jsonb, '"equal"'::jsonb, '"manual"'::jsonb);
        when k = 'earning_event' then return v in ('"doffing"'::jsonb, '"production"'::jsonb);
        when k = 'processing_bill_per' then return v in ('"issue"'::jsonb, '"receipt"'::jsonb);
        when k = 'label_language' then return v in ('"en"'::jsonb, '"ur"'::jsonb, '"both"'::jsonb);
        when k = 'help_order' then return v in ('"en_first"'::jsonb, '"ur_first"'::jsonb);
        when k = 'rounding' then
            if jsonb_typeof(v) <> 'object' then
                return false;
            end if;
            return v ?& array['money', 'lbs', 'meters', 'pieces']
               and (select count(*) = 4 and bool_and(private.setting_whole_ok(r.value, 0, 6)) from jsonb_each(v) r);
        else return private.setting_ok_p6(k, v);
    end case;
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;
