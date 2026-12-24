-- MS-11 (BR-86): "Packing material" and "Bad debts – workers", same ids as the app's local migration 0040. Where an
-- active head of that name exists, the seed is stored inactive: a PC that already made the row then turns it off.
insert into public.expense_head (id, name, cost_group, include_in_cost, active, created_by)
select v.id::uuid, v.name, 'Variable', true,
       not exists (select 1 from public.expense_head h where h.active and lower(h.name) = lower(v.name)), null
from (values ('5f000009-0000-4000-8000-000000000001', 'Packing material'),
             ('5f000009-0000-4000-8000-000000000002', 'Bad debts – workers')) v(id, name)
on conflict (id) do nothing;
