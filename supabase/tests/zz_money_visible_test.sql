-- PD-91 temporary policy (20270203): no rule hides money from Manager or Accountant.
begin;
insert into auth.users (id) values ('1b000000-0000-0000-0000-000000000001'),
    ('1b000000-0000-0000-0000-000000000002'), ('1b000000-0000-0000-0000-000000000003') on conflict do nothing;
insert into public.app_user (user_id, full_name, role) values
    ('1b000000-0000-0000-0000-000000000001', 'MoneyM', 'manager'),
    ('1b000000-0000-0000-0000-000000000002', 'MoneyA', 'accountant'),
    ('1b000000-0000-0000-0000-000000000003', 'MoneyV', 'viewer');
delete from public.field_rule where field_key in ('bora_entry.amount', 'bora_entry.vehicle_no');
insert into public.field_rule (id, field_key, role, user_id, level)
select k || '|role:' || r, k, r, null, 'hidden'
from unnest(array['bora_entry.amount', 'bora_entry.vehicle_no']) k, unnest(array['manager', 'accountant', 'viewer']) r;
-- a user's own exception is ignored the same way
insert into public.field_rule (id, field_key, role, user_id, level) values
    ('party.credit_limit|user:1b000000-0000-0000-0000-000000000001', 'party.credit_limit', null,
     '1b000000-0000-0000-0000-000000000001', 'hidden');
do $$
declare
    v_user text;
begin
    foreach v_user in array array['1b000000-0000-0000-0000-000000000001', '1b000000-0000-0000-0000-000000000002'] loop
        perform set_config('request.jwt.claim.sub', v_user, true);
        assert not (select s.ruled from private.field_state('bora_entry.amount') s), 'money rule still applies';
        assert private.money_blind() = '{}', 'book lines would still be held back';
        assert (select s.level from private.field_state('bora_entry.vehicle_no') s) = 'hidden', 'other rules are kept';
    end loop;
    perform set_config('request.jwt.claim.sub', '1b000000-0000-0000-0000-000000000001', true);
    assert not (select s.ruled from private.field_state('party.credit_limit') s), 'user money exception applies';
    perform set_config('request.jwt.claim.sub', '1b000000-0000-0000-0000-000000000003', true);
    assert (select s.level from private.field_state('bora_entry.amount') s) = 'hidden', 'viewer rule must stay';
    assert (select count(*) from public.field_rule where field_key = 'bora_entry.amount') = 3, 'no rule is removed';
    raise notice 'Money visibility checks passed';
end $$;
rollback;
