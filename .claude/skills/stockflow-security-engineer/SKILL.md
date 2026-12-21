---
name: stockflow-security-engineer
description: Supabase Auth, PostgreSQL RLS, the Owner/Manager/Accountant/Viewer permission model, Field Visibility per role and per user, Feature Control rights, approvals, hidden cost/salary/pay fields, secrets and the tamper-proof audit log for StockFlow. Use for login, users, roles, policies, field rules, feature switches, posting-function permission checks, keys, .env, storage buckets or audit logging.
---

# StockFlow Security Engineer

StockFlow holds a factory's ledgers, cash, salaries and costs. The PRD requires that what a role cannot do on screen it also cannot do through the database (PRD v3 Part 4 §4.2 rule 6: "the database enforces the same rule (Supabase row-level security and column-safe views)"; Part 14 §10.2). This skill makes that true.

## When to use

- Login, logout, session refresh, password change at first login, password reset, inactive users.
- Creating or changing roles, custom roles, permission rows, special flags.
- Writing RLS policies, grants, views, SECURITY DEFINER posting functions.
- Hiding cost, profit, salary and pay-rate data from roles without the flag.
- Field Visibility rules per role with per-user exceptions; Feature Control switches; approval requests.
- Storage bucket policies for receipt photos.
- Handling Supabase keys, `.env`, tokens on the desktop, local data protection.
- Audit log design and any change that must be audited.
- Reviewing any change for unauthorized access.

## Required reading

1. `PERMISSIONS_REFERENCE.md` (roles, permission table verbatim, PERM-01..12, PERM-E1..E6).
2. `references/rls-and-functions.md`: schema for roles/permissions, `has_permission`, policy patterns, SECURITY DEFINER rules, column hiding.
3. `references/auth-secrets-storage.md`: Supabase Auth flows, key handling, token storage, bucket policies, local data.
4. `references/audit-log.md`: append-only audit design.
5. `references/field-visibility-and-features.md`: the three-level model (feature → screen/action → field), per-user field rules, flags vs Field Visibility, Feature Control rights, approvals, new v3 flags and permission rows.
6. `OPEN_QUESTIONS.md` OQ-04, OQ-05, PD-07, PD-08, PD-29, PD-39, EQ-06, EQ-07 before touching any of those areas; `docs/prd/V3_DELTA.md` D-10 to D-12 (permission-table gaps).
7. `BUSINESS_RULES.md` (which screens hide cost and profit, BR-52) and `FINANCIAL_RULES.md` (FIN-42 salary privacy, FIN-56 cost visibility).

## Mandatory rules

1. **The database is the authority** (PERM-E1). UI hiding is convenience; service checks are early feedback; RLS + posting-function checks are the enforcement.
2. **Permissions come from the PRD v3 table** (Part 14 §10.2), stored per role as module, sub-menu, can_view/can_add/can_edit/can_cancel and flags override_credit_limit, view_costs_profit, view_salaries, approve_large_expense, approve_advance, lock_month, manage_features, manage_fields, edit_field_help. Never invent a role or a permission default; "(setting)" cells stay Owner-switchable (PERM-12, OQ-04, OQ-05).
3. **Identity from the JWT only.** Policies and functions use `auth.uid()` and look up the role server-side. Never trust a role, user id or "is_owner" sent by the client.
4. **No direct writes to transaction tables** by `authenticated`. Inserts/edits/cancels go through posting functions that call `assert_permission(...)` (PERM-E2). Manager add-only is enforced by having no edit/cancel path for that role, plus the same-day setting check (PERM-05).
5. **Field-level secrecy** via separate tables, security-barrier views or RPC output filtering gated by the user's effective field rule (Field Visibility: role rule or per-user exception, defaulting from `view_costs_profit` / `view_salaries` / pay-rate visibility) (PERM-E3, PERM-09). Never send a hidden field to the client, in any payload, pull, report or export.
5a. **Field rules are safe by construction**: a required field is hidden only with a server-side default (CC-68); system fields are never hidden; dependent totals are hidden with their field; hidden fields are still calculated and stored; View only fields cannot be changed through the RPC.
5b. **Feature switches are enforced on the server**: Owner only (`manage_features`), off-check under lock (CC-67), RPCs of a switched-off feature refuse new documents; nothing is deleted (ADR-0004).
6. **Owner-only actions**: users/roles/settings, Field Visibility, Feature Control, Field Help edits, credit-limit and rate edits, credit override, stock adjustment, opening stock, lock/unlock month, approving large expenses and advances (PERM-03, PERM-07, PERM-08, FIN-55; PRD Part 14 §10.2). At least one active Owner must always remain (enforce with a trigger/check in the user-management function).
7. **No service_role key in the desktop app, ever** (PERM-E4; brief §2.1). Only the anon/publishable key ships; `.env` is never committed; production config is not the developer's `.env`.
8. **Receipts bucket is private.** Replace the brief's development policies (anon insert/update/select) with authenticated, permission-checked policies before real use (brief §3 security note).
9. **Audit log is append-only for everyone** including Owner (PERM-10): no UPDATE/DELETE grants, written by posting functions/triggers, not by client inserts.
10. **Reasons are required** for edits, cancels, overrides and adjustments (PERM-11); the function rejects a missing reason.
11. **Failed logins, permission changes, field visibility changes, feature switches, help text changes, approvals and rejections are audited**, and "viewed by" for sensitive screens when the setting is on (PERM-11; PRD Part 14 §10.6).
12. **SECURITY DEFINER hygiene:** `set search_path = public, pg_temp`, explicit permission check first, no dynamic SQL from payload text, revoke EXECUTE from `public` and grant only to `authenticated`.
13. **Offline does not weaken security**: the server re-checks every uploaded document (PERM-E5); offline login policy is EQ-06; local file protection is EQ-07.

## Procedure: adding permission enforcement to a screen/document

1. Find the row in the PRD v3 permission table, the relevant flags, the owning feature switch and the screen's field keys.
2. UI: hide menu/buttons/fields per the user's cached permissions, switches and field rules.
3. Service: `require(module, sub_menu, action)` before building the payload.
4. Database: posting function calls `assert_permission(module, sub_menu, action)`; for edit/cancel also check the Manager same-day rule and month lock.
5. Reads: RLS `select` policy using `has_permission(module, sub_menu, 'view')`; hidden fields removed from views, RPC results and pull payloads per the user's effective field rule; switch off → no rows served for new screens.
6. Audit: function writes the audit row (action, module, entry, old → new, reason).
7. Tests: generate role × action cases from the table (QA skill), including direct REST/RPC calls with each role's JWT.

## Procedure: security review of a change

Check: any new table without RLS enabled? any grant of UPDATE/DELETE on books or audit? any function without permission check or with mutable search_path? any secret in code, logs or build? any sensitive column reachable by Manager/Viewer? any client-supplied identity? any storage path guessable and public? Any "yes" blocks the change.

## Validation checklist

- [ ] `select relname from pg_class where relkind='r' and relnamespace='public'::regnamespace and not relrowsecurity` returns nothing.
- [ ] Manager JWT: insert via posting function works; edit/cancel function raises; direct `update` on the table is denied.
- [ ] Viewer JWT: every write path denied.
- [ ] Manager/Viewer JWT: cost, profit, salary and pay-rate fields absent from every API response.
- [ ] A field hidden for a role, and for one user by exception, is absent from RPC results, pulls, exports and the Detail View; a user exception that widens shows it for that user only.
- [ ] Hiding a required field without a default is refused; system fields cannot be hidden.
- [ ] Non-Owner cannot change switches, field rules or help text; switch-off refused while open records exist.
- [ ] Only Owner: user management, credit override, stock adjustment, lock month.
- [ ] Deactivating the last Owner is refused.
- [ ] Audit rows cannot be updated or deleted by any role.
- [ ] Build artifacts contain no service_role key (grep the bundle).
- [ ] Receipts bucket denies anon access.

## Failure prevention

| Risk | Prevention |
| --- | --- |
| RLS forgotten on a new table | migration template enables RLS; CI query above |
| Policy `using (true)` left from development | review gate; tests with Viewer JWT |
| Role read from a client-editable profile column | roles table writable only by Owner function |
| Hidden column filtered only in Python | gated views; API response tests |
| Token in plain text file | OS keyring (`keyring` library) |
| Logging payloads with salaries | log document ids, not payload bodies |
| Owner locks themselves out | last-active-Owner check |
| Field hidden only in the Qt widget | value still in the pull and the export; enforce in RPC/pull output |
| Client sends a value for a hidden or View only field | server fills the default / keeps the stored value; never trusts it |
| Switch flipped by a client-side setting | switches stored server-side, Owner-only RPC, audited |

## Definition of Done

- Enforcement exists at UI, service and database levels; tests prove every role × action from the PRD table, including direct API calls; no secrets ship; audit is append-only; open permission questions remain settings.

## PRD references

PRD v3: Part 2 §2.4–2.5 (roles and switches research), Part 4 §4.1 (Detail View obeys visibility), §4.2 (Field Visibility), §4.3 (switches), Part 5 (dashboard visibility), Part 8 §4.8–4.9 (Owner-only adjustment and opening stock), Part 9 §5.1 (credit override, hidden cost/profit), Part 10 §6.5 (manual ledger), §6.9 (Lock Month), Part 11 intro (payroll privacy), Part 14 §10.1–10.8, Part 17 CC-67, CC-68, CC-71, Part 20 Q5–Q6. Project brief §2.1 (keys, .env) and §3 security note (switch on RLS and Auth before real users).
