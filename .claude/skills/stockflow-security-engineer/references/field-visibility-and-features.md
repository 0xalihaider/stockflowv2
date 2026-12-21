# Field Visibility, Feature Control and Approvals (PRD v3)

Source: PRD v3 Part 4 §4.2 (Field Visibility), §4.3 (feature switches), §4.4 rule 5 (help for hidden fields), Part 14 §10.2 (permission table, flags, approvals), §10.3 (Field Visibility screen), §10.4 (Feature Control), §10.6 (audit actions), Part 17 CC-67, CC-68, CC-71. Decision record: `docs/adr/ADR-0004-prd-v3-adoption.md`. Delta rows 5, 6, 10, 117, 118, 120 and contradictions D-10 to D-12 in `docs/prd/V3_DELTA.md`.

## Three levels, each only narrows the one above

| Level | Who sets it | Stored as | Enforced by |
| --- | --- | --- | --- |
| Feature (whole company) | Owner (flag `manage_features`) | one row per switch: key, on/off, parent, changed by/at | menu, service, RPC guard (`feature_on(key)`) and the pull function |
| Screen and action (per role) | Owner | `role_permission` rows (module, sub-menu, can_view/add/edit/cancel) and role flags | `private.has_perm(...)` in RLS and RPCs (PERM-02) |
| Field (per role, per-user exception) | Owner (flag `manage_fields`) | rows (screen, field key, role or user, Editable / View only / Hidden, default if hidden) | service output, RPC result, pull function, column-safe views; UI only mirrors it |

Effective field state for a user = the most restrictive of: feature off → hidden; no view on the screen → no access; field rule for the user's **user exception** if one exists, else the role's rule. A per-user exception may **widen** the role's field rule ("trusted manager sees costs", §4.2 rule 5) but never beyond the screen permission or a switched-off feature.

## Rules to enforce (§4.2)

1. **Hidden fields never leave the server for that user**: not in RPC results, pull payloads, reports, exports, prints, Detail View or dashboard cards (PERM-E3). Filtering in Python or Qt alone is not enforcement.
2. **Calculated and saved anyway.** Hiding Gross Profit from a Manager does not stop the RPC from computing and storing it for the Owner.
3. **Required field hidden needs a safe default** recorded in the rule (e.g. Rate → quality's standard sale rate for the Sale Type). The Field Visibility RPC refuses to hide a required field without one (CC-68). The posting RPC fills the default server-side; it never trusts a hidden field sent by the client.
4. **Never hidden**: some fields from the Owner; system fields (Entry No, Date, Status, Created By) from anyone who can open the screen. The RPC refuses such a rule.
5. **Dependent totals are hidden with their field** (Rate hidden → Amount and Invoice Total hidden) unless the Owner explicitly allows them. Keep the dependency list with the field key; test it.
6. **View only** fields are sent but refused on write: the RPC rejects a changed value for a View only field (or ignores it and keeps the stored value; pick one and record it in ROADMAP "Flexible options").
7. **Every change is audited** as "Field visibility change" with old → new.
8. **Help for a hidden field is never shown** (§4.4 rule 5): the help lookup applies the same rule.
9. **Offline**: the PC holds only what its signed-in users may see. When a rule tightens, the next pull must remove the newly hidden values from the local copy (re-pull or redact), not just hide them in the UI. Values already on disk before the change are an EQ-07 local-protection risk; say so in the review.

## Flags vs Field Visibility (D-12)

v3 keeps the flags `view_costs_profit` and `view_salaries` and also says a Manager cannot see salaries, costs or profit "unless allowed in Field Visibility". Built today: tags `cost` / `salary` / `pay_rate` → flags (`src/stockflow/ui/columns.py`), the setting `cost_fields` (PD-39) and the server's removal of cost fields before sending (P5-44), and the separate pay-rate table (P4-09). Treat the flags as the **default field rules** for tagged fields; an explicit field rule (role or user) overrides them. This is a flexible choice, not a PRD decision: keep it switchable and listed in ROADMAP "Flexible options" until the client answers.

## Feature Control (§4.3, §10.4)

- Owner only (flag `manage_features`), audited as "Feature switch".
- Switching off runs the off-check server-side under lock and refuses while blocking records exist, returning the list (CC-67). The client's check is advisory only.
- Parent off turns children off; child on requires the parent on.
- A switched-off feature's RPCs refuse new documents (`rejected`, reason `FEATURE_OFF`) but keep cancel paths for existing documents where the PRD keeps them readable. Data is never deleted (ADR-0004).
- Retired v2 features (inward/returnable gatepass, Waste Sale) are switches defaulting off; their existing rows stay readable under the old permission rows.

## New flags and permission rows (§10.2)

Flags: override_credit_limit, view_costs_profit, view_salaries, approve_large_expense, **approve_advance**, lock_month, **manage_features**, **manage_fields**, **edit_field_help**. Owner holds all by default (PD-29 records the default policy; the root `PERMISSIONS_REFERENCE.md` holds the verbatim v3 table). New rows to seed: Processing, Than Tools + Yarn Use Change, Opening Stock, Waste Disposal, Other Sales, Dispatch Gatepass, the Payroll rows (Employees; pay data "— (setting)" for Manager; Contract Rate Card: Accountant V only), Masters "credit limits, rates" (Owner edit only), Reports processing and payroll, Admin Field Visibility / Feature Control / Field Help / Integrity Check. The "as v2" row for cheques, cash and bank, expenses, cost sheet and manual ledger points at the archived table (D-10): keep the built v2 values until the client confirms.

**Payroll privacy:** payroll screens need `view_salaries`; a Manager sees name, job and loom only unless Field Visibility allows more. Worker ledger, earnings, rates, advances and pay sheets are pay data.

## Approvals (§10.2 "Approvals", CC-71)

Large expense (§6.8), large advance (§7.5), processor over-receipt (§3.2) and credit override (§5.1) create an approval request for the Owner. The request and the decision (approve / reject with reason) are audited ("Approved" / "Rejected"). The pending document moves no money or stock until approved; approval runs in an Owner-only RPC that re-checks everything under lock. The built `approval` tables (P2-16) are for entries of inactive authors, a different purpose (delta row 10).

## Tests (with QA)

- For one screen: role rule Hidden, View only, Editable; one user exception widening and one narrowing; hidden field absent from RPC result, pull, export and Detail View; dependent total hidden.
- Hiding a required field without a default is refused (CC-68); system field cannot be hidden.
- Feature off: RPC refuses new documents; off refused while records are open (CC-67); data intact after off → on.
- Each new flag checked server-side; non-Owner cannot change switches, field rules or help text.
