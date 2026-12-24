-- MS-01 (PRD v3 Part 12 §8.1): processor roles, a default rate per type, delivery addresses. Rates are Owner-edit
-- by default (PD-52); a Field Visibility rule "editable" opens one rate to a role. Cloth Held is worked out on the PC.

alter table public.party
    add column rate_grey_m numeric check (rate_grey_m >= 0 and rate_grey_m < 'Infinity'),
    add column rate_printed_m numeric check (rate_printed_m >= 0 and rate_printed_m < 'Infinity'),
    add column rate_packed_m numeric check (rate_packed_m >= 0 and rate_packed_m < 'Infinity'),
    add column rate_printing_m numeric check (rate_printing_m >= 0 and rate_printing_m < 'Infinity'),
    add column rate_packing_pc numeric check (rate_packing_pc >= 0 and rate_packing_pc < 'Infinity'),
    add column rate_conversion_pick numeric check (rate_conversion_pick >= 0 and rate_conversion_pick < 'Infinity'),
    add column delivery_addresses text[] not null default '{}',
    drop constraint party_roles_check,
    add constraint party_roles_check check (cardinality(roles) > 0 and roles <@ array['Supplier', 'Buyer', 'Sizing Unit', 'Job Work Client', 'Printer', 'Packer',
        'Other Processor', 'Transporter', 'Waste Buyer', 'Other']);

insert into public.field_def (key, required, has_default, flag, system) values
    ('party.rate_grey_m', false, false, null, false),
    ('party.rate_printed_m', false, false, null, false),
    ('party.rate_packed_m', false, false, null, false),
    ('party.rate_printing_m', false, false, null, false),
    ('party.rate_packing_pc', false, false, null, false),
    ('party.rate_conversion_pick', false, false, null, false),
    ('party.delivery_addresses', false, false, null, false),
    ('party.cloth_held', false, false, null, false);

create or replace function private.party_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_rate text;
begin
    if coalesce((coalesce(old, '{}') || payload ->> 'credit_limit')::numeric, 0)
           <> coalesce((old ->> 'credit_limit')::numeric, 0)
       and not private.has_perm('masters.credit_limits', 'edit') then
        return 'PERM: only the Owner edits credit limits';
    end if;
    foreach v_rate in array array['default_rate', 'rate_grey_m', 'rate_printed_m', 'rate_packed_m', 'rate_printing_m', 'rate_packing_pc', 'rate_conversion_pick'] loop
        if payload ? v_rate and (payload ->> v_rate)::numeric is distinct from (old ->> v_rate)::numeric
           and not private.has_perm('masters.credit_limits', 'edit')
           and not (select s.ruled and s.level = 'editable' from private.field_state('party.' || v_rate) s) then
            return 'PERM: only the Owner edits rates';
        end if;
    end loop;
    if private.opening_changed(payload, old) then
        if not private.has_perm('finance.manual_ledger', 'add') then
            return 'PERM: role may not set opening balances';
        end if;
        if private.signed_opening(coalesce(old, '{}')) <> 0 and coalesce(btrim(payload ->> 'opening_reason'), '') = '' then
            return 'a reason is required to change the opening balance';
        end if;
    end if;
    return null;
end $$;

create or replace function public.sf_upsert_party(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('party', 'masters.parties', array['party_name', 'party_type', 'roles',
        'contact_person', 'phone', 'address', 'city', 'ntn', 'strn', 'cnic', 'opening_balance', 'opening_side',
        'opening_date', 'credit_limit', 'credit_days', 'over_limit_action', 'overdue_block_days', 'default_rate',
        'rate_grey_m', 'rate_printed_m', 'rate_packed_m', 'rate_printing_m', 'rate_packing_pc',
        'rate_conversion_pick', 'delivery_addresses', 'active'], 'party_code', 'party_before', 'party_after', payload)
$$;

create or replace function public.sf_pull_parties(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('party');
begin
    if private.current_app_role() is null or not private.has_perm('masters.parties', 'view') then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object(
            'credit_limit', t.credit_limit::text,
            'opening_balance', t.opening_balance::text,
            'default_rate', t.default_rate::text,
            'rate_grey_m', t.rate_grey_m::text,
            'rate_printed_m', t.rate_printed_m::text,
            'rate_packed_m', t.rate_packed_m::text,
            'rate_printing_m', t.rate_printing_m::text,
            'rate_packing_pc', t.rate_packing_pc::text,
            'rate_conversion_pick', t.rate_conversion_pick::text)) - v_hidden
        from public.party t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;
