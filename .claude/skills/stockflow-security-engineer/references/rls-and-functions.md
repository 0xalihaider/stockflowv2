# RLS and Posting-Function Patterns

Patterns for Supabase PostgreSQL. Adapt names after inspecting the real schema; add as new numbered migration files (brief rule 7).

## 1. Role and permission tables

```sql
create table roles (
  id bigint generated always as identity primary key,
  name text not null unique,                 -- Owner, Manager, Accountant, Viewer, custom
  is_builtin boolean not null default false
);

create table role_permissions (
  role_id bigint not null references roles(id),
  module text not null,                      -- 'operations','inventory','sales','finance','gate','masters','reports','admin','dashboard'
  sub_menu text not null,                    -- e.g. 'bora_entry', '*' for whole module
  can_view boolean not null default false,
  can_add boolean not null default false,
  can_edit boolean not null default false,
  can_cancel boolean not null default false,
  primary key (role_id, module, sub_menu)
);

create table role_flags (
  role_id bigint primary key references roles(id),
  override_credit_limit boolean not null default false,
  view_costs_profit boolean not null default false,
  view_salaries boolean not null default false,
  approve_large_expense boolean not null default false,
  lock_month boolean not null default false
);

create table app_users (
  user_id uuid primary key references auth.users(id),
  user_name text not null unique,
  full_name text,
  role_id bigint not null references roles(id),
  linked_employee_id bigint,
  is_active boolean not null default true,
  must_change_password boolean not null default true,
  last_login_at timestamptz
);
```

Seed the four built-in roles **exactly** from the PRD table. Cells marked "(setting)" are seeded from the Owner's explicit choice at setup (OQ-04, OQ-05), not from a guessed default.

## 2. Helper functions

```sql
create or replace function current_role_id() returns bigint
language sql stable security definer set search_path = public, pg_temp as $$
  select role_id from app_users where user_id = auth.uid() and is_active
$$;

create or replace function has_permission(p_module text, p_sub text, p_action text) returns boolean
language sql stable security definer set search_path = public, pg_temp as $$
  select coalesce(bool_or(case p_action
            when 'view' then can_view when 'add' then can_add
            when 'edit' then can_edit when 'cancel' then can_cancel end), false)
  from role_permissions
  where role_id = current_role_id() and module = p_module and sub_menu in (p_sub, '*')
$$;

create or replace function has_flag(p_flag text) returns boolean
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare v boolean;
begin
  execute format('select %I from role_flags where role_id = $1', p_flag) into v using current_role_id();
  return coalesce(v, false);
end $$;
-- p_flag must come from code constants only, never from client payloads.

create or replace function assert_permission(p_module text, p_sub text, p_action text) returns void
language plpgsql security definer set search_path = public, pg_temp as $$
begin
  if not has_permission(p_module, p_sub, p_action) then
    insert into audit_log(user_id, action, module, detail) values (auth.uid(), 'Denied', p_module, p_sub || ':' || p_action);
    raise exception 'BLOCK: permission denied (% % %)', p_module, p_sub, p_action using errcode = '42501';
  end if;
end $$;
```

(Whether denied attempts are audited is an engineering addition; the PRD lists Failed login and Permission change. Keep it if the client agrees; it does not change any PRD behaviour.)

## 3. Policies

```sql
alter table sales_invoices enable row level security;
create policy si_select on sales_invoices for select to authenticated
  using (has_permission('sales', 'sales_invoice', 'view'));
-- no insert/update/delete policies: writes only through posting functions
revoke insert, update, delete on sales_invoices from authenticated, anon;
```

For the books (stock_movements, ledger_lines, cash_lines, allocations, audit_log): select policies per module view permission; no write grants at all.

Cash and Bank Book: select only where `has_permission('finance','cash_bank_book','view')` (Manager and Viewer have none per the table).

## 4. Hidden columns (cost, profit, salary, pay rates)

RLS cannot hide columns. Options:

1. **Split tables**: `sales_invoice_costs(invoice_id, cost_of_cloth, gross_profit)` with select policy `has_flag('view_costs_profit')`.
2. **Gated view**: `create view v_employees with (security_barrier=true, security_invoker=true) as select id, name, job, case when has_flag('view_salaries') then rate end as rate …` and revoke select on the base table.

Apply to: Sales Invoice Cost of Cloth and Gross Profit; than cost; stock value; Cost Sheet; profit reports; salary sheets; employee pay rates ("V (no pay rates)" for Manager); dashboard Cost per Meter card (PD-08).

## 5. Manager add-only and same-day edit

```sql
-- inside edit_<doc>() and cancel_<doc>()
if not has_permission(v_module, v_sub, 'edit') then
  if not (setting_bool('manager_edit_own_same_day')
          and v_doc.created_by = auth.uid()
          and v_doc.created_at::date = (now() at time zone 'Asia/Karachi')::date) then
    raise exception 'BLOCK: you can add entries but not change saved ones' using errcode = '42501';
  end if;
end if;
```

The timezone for "same day" is EQ-10.

## 6. SECURITY DEFINER checklist

- `set search_path = public, pg_temp`.
- First statement after idempotency lookup: permission check.
- `revoke execute on function f(jsonb) from public; grant execute on function f(jsonb) to authenticated;`
- No `execute` of payload text.
- Function owner is a dedicated role, not `postgres` superuser, where the platform allows.
