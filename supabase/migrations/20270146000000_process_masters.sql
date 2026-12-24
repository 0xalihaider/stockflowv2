-- MS-08, MS-09 (PRD v3 Part 12 §8.4, Part 7 §7.0, BR-89): Process Types, Designs and Packing Specs. Written through
-- private.upsert_master like every master; downloads leave hidden fields out (PF-06). Loss % and rates are
-- Owner-edit by default (PD-52).
create table public.process_type (
    id               uuid primary key,
    name             text not null check (length(btrim(name)) > 0),
    input_stages     text[] not null check (cardinality(input_stages) > 0
                                            and input_stages <@ array['Grey', 'Printed']),
    output_stage     text not null check (length(btrim(output_stage)) > 0),
    output_unit      text not null check (output_unit in ('m', 'pcs', 'pack', 'carton', 'bale')),
    allowed_loss_pct numeric check (allowed_loss_pct between 0 and 100),
    normal_days      integer check (normal_days >= 0),
    charge_basis     text not null check (charge_basis in ('Per meter received', 'Per meter sent', 'Per piece',
                                                           'Lump sum')),
    bill_on          text not null check (bill_on in ('Receipt', 'Issue'))
);

create table public.design (
    id              uuid primary key,
    design_no       text not null check (length(btrim(design_no)) > 0),
    name            text not null check (length(btrim(name)) > 0),
    process_type_id uuid not null references public.process_type (id),
    colour_ways     text[] not null default '{}',
    standard_rate   numeric check (standard_rate >= 0 and standard_rate < 'Infinity')
);

create table public.packing_spec (
    id                      uuid primary key,
    name                    text not null check (length(btrim(name)) > 0),
    piece_length_m          numeric not null check (piece_length_m > 0 and piece_length_m < 'Infinity'),
    pieces_per_pack         integer not null check (pieces_per_pack > 0),
    packs_per_carton        integer check (packs_per_carton > 0),
    material_cost_per_piece numeric check (material_cost_per_piece >= 0 and material_cost_per_piece < 'Infinity')
);

do $$
declare
    t text;
begin
    foreach t in array array['process_type', 'design', 'packing_spec'] loop
        execute format('alter table public.%I add column active boolean not null default true, '
            'add column version integer not null default 1, '
            'add column change_id bigint not null default nextval(''public.change_seq''), '
            'add column created_by uuid, '
            'add column created_at timestamptz not null default now(), '
            'add column updated_at timestamptz not null default now()', t);
        execute format('create trigger %1$s_change_id before insert or update on public.%1$I '
            'for each row execute function private.stamp_change_id()', t);
        execute format('create index %1$s_change_id_idx on public.%1$I (change_id)', t);
        execute format('alter table public.%I enable row level security', t);
        execute format('revoke all on public.%I from anon, authenticated', t);
        execute format('grant select on public.%I to authenticated', t);
        execute format('create policy %I on public.%I for select to authenticated '
            'using ((select private.has_perm(''masters.process_types'', ''view'')))', t || '_read', t);
        -- a table cannot leave columns out for one user; the pull can
        execute format('create policy %I on public.%I as restrictive for select to authenticated '
            'using ((select cardinality(private.hidden_names(%L)) = 0))', t || '_nothing_hidden', t, t);
    end loop;
end $$;

create unique index process_type_name_unique on public.process_type (lower(name)) where active;
create unique index design_no_unique on public.design (lower(design_no)) where active;
create unique index packing_spec_name_unique on public.packing_spec (lower(name)) where active;
create index design_process_type_idx on public.design (process_type_id);

insert into public.process_type (id, name, input_stages, output_stage, output_unit, allowed_loss_pct, charge_basis,
                                 bill_on) values
    ('5f000008-0000-4000-8000-000000000001', 'Printing', '{Grey}', 'Printed', 'm', 6, 'Per meter received', 'Receipt'),
    ('5f000008-0000-4000-8000-000000000002', 'Packing', '{Grey,Printed}', 'Packed', 'pcs', 1, 'Per piece', 'Receipt');

insert into public.field_def (key, required, has_default, flag, system) values
    ('process_type.name', true, false, null, false),
    ('process_type.input_stages', true, false, null, false),
    ('process_type.output_stage', true, false, null, false),
    ('process_type.output_unit', true, false, null, false),
    ('process_type.allowed_loss_pct', false, false, null, false),
    ('process_type.normal_days', false, false, null, false),
    ('process_type.charge_basis', true, false, null, false),
    ('process_type.bill_on', true, false, null, false),
    ('process_type.active', false, false, null, false),
    ('design.design_no', true, false, null, false),
    ('design.name', true, false, null, false),
    ('design.process_type_id', true, false, null, false),
    ('design.colour_ways', false, false, null, false),
    ('design.standard_rate', false, false, null, false),
    ('design.active', false, false, null, false),
    ('packing_spec.name', true, false, null, false),
    ('packing_spec.piece_length_m', true, false, null, false),
    ('packing_spec.pieces_per_pack', true, false, null, false),
    ('packing_spec.packs_per_carton', false, false, null, false),
    ('packing_spec.material_cost_per_piece', false, false, null, false),
    ('packing_spec.active', false, false, null, false);

-- the Owner-only value of each table (PD-52); a Field Visibility rule "Editable" opens it to a role
create function private.rate_refused(p_key text, p_new numeric, p_old numeric) returns text
language sql stable security definer set search_path = '' as $$
    select case when p_new is distinct from p_old and not private.has_perm('masters.credit_limits', 'edit')
                 and not (select s.ruled and s.level = 'editable' from private.field_state(p_key) s)
                then 'PERM: only the Owner edits rates' end
$$;

create function private.process_type_before(payload jsonb, old jsonb) returns text
language sql security definer set search_path = '' as $$
    select case when payload ? 'allowed_loss_pct' then private.rate_refused('process_type.allowed_loss_pct',
        (payload ->> 'allowed_loss_pct')::numeric, (old ->> 'allowed_loss_pct')::numeric) end
$$;

create function private.design_before(payload jsonb, old jsonb) returns text
language sql security definer set search_path = '' as $$
    select case when payload ? 'standard_rate' then private.rate_refused('design.standard_rate',
        (payload ->> 'standard_rate')::numeric, (old ->> 'standard_rate')::numeric) end
$$;

create function private.packing_spec_before(payload jsonb, old jsonb) returns text
language sql security definer set search_path = '' as $$
    select case when payload ? 'material_cost_per_piece' then private.rate_refused('packing_spec.material_cost_per_piece',
        (payload ->> 'material_cost_per_piece')::numeric, (old ->> 'material_cost_per_piece')::numeric) end
$$;

create function public.sf_upsert_process_type(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('process_type', 'masters.process_types', array['name', 'input_stages', 'output_stage', 'output_unit', 'allowed_loss_pct', 'normal_days', 'charge_basis', 'bill_on', 'active'], null,
        'process_type_before', null, payload)
$$;

create function public.sf_pull_process_types(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('process_type');
begin
    if private.current_app_role() is null or not private.has_perm('masters.process_types', 'view') then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object('allowed_loss_pct', t.allowed_loss_pct::text)) - v_hidden
        from public.process_type t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

revoke all on function private.process_type_before(jsonb, jsonb) from public, anon, authenticated;
revoke all on function public.sf_upsert_process_type(jsonb), public.sf_pull_process_types(bigint, integer) from public, anon;
grant execute on function public.sf_upsert_process_type(jsonb), public.sf_pull_process_types(bigint, integer) to authenticated;

create function public.sf_upsert_design(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('design', 'masters.process_types', array['design_no', 'name', 'process_type_id', 'colour_ways', 'standard_rate', 'active'], null,
        'design_before', null, payload)
$$;

create function public.sf_pull_designs(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('design');
begin
    if private.current_app_role() is null or not private.has_perm('masters.process_types', 'view') then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object('standard_rate', t.standard_rate::text)) - v_hidden
        from public.design t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

revoke all on function private.design_before(jsonb, jsonb) from public, anon, authenticated;
revoke all on function public.sf_upsert_design(jsonb), public.sf_pull_designs(bigint, integer) from public, anon;
grant execute on function public.sf_upsert_design(jsonb), public.sf_pull_designs(bigint, integer) to authenticated;

create function public.sf_upsert_packing_spec(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('packing_spec', 'masters.process_types', array['name', 'piece_length_m', 'pieces_per_pack', 'packs_per_carton', 'material_cost_per_piece', 'active'], null,
        'packing_spec_before', null, payload)
$$;

create function public.sf_pull_packing_specs(since bigint, max_rows integer default 500)
returns setof jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    v_hidden text[] := private.hidden_names('packing_spec');
begin
    if private.current_app_role() is null or not private.has_perm('masters.process_types', 'view') then
        return;
    end if;
    return query select (to_jsonb(t) || jsonb_build_object('piece_length_m', t.piece_length_m::text, 'material_cost_per_piece', t.material_cost_per_piece::text)) - v_hidden
        from public.packing_spec t where t.change_id > since order by t.change_id limit least(max_rows, 2000);
end $$;

revoke all on function private.packing_spec_before(jsonb, jsonb) from public, anon, authenticated;
revoke all on function public.sf_upsert_packing_spec(jsonb), public.sf_pull_packing_specs(bigint, integer) from public, anon;
grant execute on function public.sf_upsert_packing_spec(jsonb), public.sf_pull_packing_specs(bigint, integer) to authenticated;
revoke all on function private.rate_refused(text, numeric, numeric) from public, anon, authenticated;

-- a design's sample photo (SYNC-15)
insert into private.attachment_kind values ('design', 'masters.process_types');

-- orphaned entries can be approved like the others (SYNC-22)
create or replace function public.sf_approve_entry(p_rpc text, p_author uuid, p_reason text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
    v_result jsonb;
begin
    if private.current_app_role() is distinct from 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner approves entries');
    end if;
    if coalesce(btrim(p_reason), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'a reason is required');
    end if;
    -- one branch per posting function; never build a function name from input
    case p_rpc
        when 'sf_upsert_party' then v_result := public.sf_upsert_party(payload);
        when 'sf_upsert_setting' then v_result := public.sf_upsert_setting(payload);
        when 'sf_set_feature_switch' then v_result := public.sf_set_feature_switch(payload);
        when 'sf_upsert_quality' then v_result := public.sf_upsert_quality(payload);
        when 'sf_upsert_employee' then v_result := public.sf_upsert_employee(payload);
        when 'sf_upsert_loom' then v_result := public.sf_upsert_loom(payload);
        when 'sf_upsert_expense_head' then v_result := public.sf_upsert_expense_head(payload);
        when 'sf_upsert_account' then v_result := public.sf_upsert_account(payload);
        when 'sf_upsert_list_item' then v_result := public.sf_upsert_list_item(payload);
        when 'sf_upsert_process_type' then v_result := public.sf_upsert_process_type(payload);
        when 'sf_upsert_design' then v_result := public.sf_upsert_design(payload);
        when 'sf_upsert_packing_spec' then v_result := public.sf_upsert_packing_spec(payload);
        when 'sf_set_field_rule' then v_result := public.sf_set_field_rule(payload);
        when 'sf_set_field_help' then v_result := public.sf_set_field_help(payload);
        when 'sf_save_document' then v_result := public.sf_save_document(payload);
        -- in the name of whoever looked, never the Owner's
        when 'sf_record_view' then v_result := private.record_view(p_author, payload);
        else return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end case;
    if v_result ->> 'status' <> 'duplicate' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Approve entry', p_rpc, coalesce(payload ->> 'id', payload ->> 'key', ''), jsonb_build_object(
            'client_doc_id', payload ->> 'client_doc_id', 'reason', btrim(p_reason), 'outcome', v_result ->> 'status',
            'author_id', p_author,
            'author_name', (select full_name from public.app_user where user_id = p_author),
            'approved_by_name', (select full_name from public.app_user where user_id = v_uid)));
    end if;
    return v_result;
end $$;
