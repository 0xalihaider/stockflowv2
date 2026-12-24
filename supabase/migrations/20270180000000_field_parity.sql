-- The server's field list had fallen behind domain/fields.py (PERM-13): hiding a cost on In-house Packing, Unpack or
-- Receivables left the figure that gives it away. Also the two required flags that differed, and Cost Basis.

update public.field_def set reveals = '{inhouse_packing.cloth_cost}' where key = 'inhouse_packing.cost';
update public.field_def set reveals = '{inhouse_packing.cost_per_meter,inhouse_packing.cost_per_unit}' where key = 'inhouse_packing.cloth_cost';
update public.field_def set reveals = '{inhouse_packing.cloth_cost,inhouse_packing.cost_per_meter}' where key = 'inhouse_packing.cost_per_unit';
update public.field_def set reveals = '{inhouse_packing.cloth_cost,inhouse_packing.cost_per_unit}' where key = 'inhouse_packing.cost_per_meter';
update public.field_def set reveals = '{unpack.cost_per_meter}' where key = 'unpack.cost_per_unit';
update public.field_def set reveals = '{unpack.cost_per_unit}' where key = 'unpack.cost_per_meter';
update public.field_def set reveals = '{receivables.balance}' where key = 'receivables.total';

update public.field_def set required = true, has_default = true where key = 'waste_disposal.owner';
update public.field_def set required = true, system = false where key = 'cheque_status.status';

insert into public.field_def (key, required, has_default, flag, system) values
    ('sales_invoice.cost_note', false, false, 'view_costs_profit', false),
    ('other_sale.cost_note', false, false, 'view_costs_profit', false)
on conflict (key) do nothing;
