-- IV-01 to IV-05 (PRD v3 Part 8 §4.1 to §4.4): the field keys of the new stock columns and cloth views.

insert into public.field_def (key, required, has_default, flag, system) values
    ('yarn_stock.purchase_return', false, false, null, false),
    ('yarn_stock.use_change', false, false, null, false),
    ('beam_stock.source', false, false, null, false),
    ('grey_cloth_stock.design', false, false, null, false),
    ('grey_cloth_stock.lots', false, false, null, false),
    ('grey_cloth_stock.quantity', false, false, null, false),
    ('grey_cloth_stock.unit', false, false, null, false),
    ('grey_cloth_stock.item_no', false, false, null, false),
    ('grey_cloth_stock.source', false, false, null, false),
    ('grey_cloth_stock.made_on', false, false, null, false),
    ('grey_cloth_stock.grey', false, false, null, false),
    ('grey_cloth_stock.grey_out', false, false, null, false),
    ('grey_cloth_stock.printed', false, false, null, false),
    ('grey_cloth_stock.printed_out', false, false, null, false),
    ('grey_cloth_stock.packed', false, false, null, false),
    ('grey_cloth_stock.fents', false, false, null, false),
    ('grey_cloth_stock.sold', false, false, null, false)
on conflict (key) do nothing;
