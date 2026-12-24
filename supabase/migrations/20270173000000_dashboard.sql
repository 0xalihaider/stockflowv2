-- Phase 10 (PRD v3 Part 5): the Dashboard is read from data each PC already holds; the server only needs the card
-- field keys and two settings. Keep in step with domain/fields.py and domain/settings.py. Never run yet.

insert into public.field_def (key, required, has_default, flag, system) values
    ('dashboard.they_owe', false, false, null, false),
    ('dashboard.we_owe', false, false, null, false),
    ('dashboard.due_this_week', false, false, null, false),
    ('dashboard.overdue_buyers', false, false, null, false),
    ('dashboard.cash_in_hand', false, false, null, false),
    ('dashboard.bank_balance', false, false, null, false),
    ('dashboard.pending_cheques', false, false, null, false),
    ('dashboard.over_limit', false, false, null, false),
    ('dashboard.sales_month', false, false, null, false),
    ('dashboard.expenses_month', false, false, 'view_salaries', false),
    ('dashboard.meters_month', false, false, null, false),
    ('dashboard.cost_per_meter', false, false, 'view_costs_profit', false),
    ('dashboard.where_is', false, false, null, false),
    ('dashboard.too_long', false, false, null, false),
    ('dashboard.owed_workers', false, false, 'view_salaries', false),
    ('dashboard.advances_out', false, false, 'view_salaries', false),
    ('dashboard.pending_boras', false, false, null, false),
    ('dashboard.pending_sizings', false, false, null, false),
    ('dashboard.looms', false, false, null, false),
    ('dashboard.unsold', false, false, null, false),
    ('dashboard.awaiting_dispatch', false, false, null, false),
    ('dashboard.pending_exits', false, false, null, false),
    ('dashboard.integrity_alerts', false, false, null, false),
    ('dashboard.approvals', false, false, null, false)
on conflict (key) do nothing;

alter function private.setting_ok(text, jsonb) rename to setting_ok_p10;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'dashboard_pending_exits' then
        return v is not null and jsonb_typeof(v) = 'boolean';
    elsif k = 'unsold_stock_days' then
        return v is not null and (v #>> '{}') ~ '^[0-9]{1,4}$' and (v #>> '{}')::integer between 1 and 3650;
    end if;
    return private.setting_ok_p10(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

insert into public.app_setting (key, value) values ('unsold_stock_days', '30'), ('dashboard_pending_exits', 'false')
on conflict (key) do nothing;
