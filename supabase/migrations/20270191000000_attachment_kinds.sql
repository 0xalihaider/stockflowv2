-- P7-27, P8 (PRD Part 4 §4.1): photos of Other Sales, Dispatch Gatepasses and Receipts were refused on upload.
insert into private.attachment_kind values
    ('other_sale', 'sales.other_sales'), ('dispatch_gatepass', 'sales.dispatch_gatepass'),
    ('receipt', 'finance.receive_payment')
on conflict (entity) do nothing;
