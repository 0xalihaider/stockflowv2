# StockFlow Permissions Reference

**Source:** `docs/prd/StockFlow-PRD-v3.md` Part 14 §10.1 to §10.6 (permission table copied unchanged), Part 4 §4.1 to §4.4, Part 5, Part 11 intro, Part 17 (CC-66 to CC-71). Engineering enforcement rules are marked **[ENG]**. IDs from v2 keep their meaning; new rules continue the numbering.

## 1. Roles (PRD Part 14 §10.2)

| Role | In plain words |
| --- | --- |
| **Owner** | Everything: add, edit, cancel, approve, see costs, profit and salaries, manage users, features, fields and settings |
| **Manager** | Adds and views entries; cannot edit or cancel saved entries; cannot see salaries, costs or profit unless allowed in Field Visibility |
| **Accountant** | Adds and edits finance and payroll entries; views everything else; cannot change stock entries or users |
| **Viewer** | Read only, on the screens allowed |

Custom roles: the Owner copies a role and ticks or unticks each permission (e.g. a **Guard** role that can only add Dispatch Gatepasses and tick Left Gate).

## 2. Permission table (PRD Part 14 §10.2, verbatim)

A = Add · V = View · E = Edit · C = Cancel · — = no access. "(setting)" = switchable by the Owner (PERM-12).

| Module / sub-menu | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| Dashboard: operations cards | V | V | V | V |
| Dashboard: money cards | V | V (setting) | V | V (setting) |
| Dashboard: cost, salary, worker cards | V | — | V | — |
| Operations: all sub-menus | A V E C | A V | V | V |
| Processing: all sub-menus | A V E C | A V | V | V |
| Inventory: views | V | V | V | V |
| Inventory: Than Tools, Yarn Use Change | A V E C | A V | V | — |
| Inventory: Stock Adjustment, Opening Stock | A V E C | — | V | — |
| Inventory: Waste Disposal | A V E C | A V | A V E | V |
| Sales: Invoice, Return, Job Work Delivery, Other Sales | A V E C | A V | V | V |
| Sales: Dispatch Gatepass | A V E C | A V | V | V |
| Sales: override credit limit | Yes | No | No | No |
| Finance: Payables, Receivables, Ledger (view) | V | V (setting) | V | V (setting) |
| Finance: Make / Receive Payment | A V E C | A V (setting) | A V E | — |
| Finance: Cheques, Cash and Bank, Expenses, Cost Sheet, Manual ledger | as v2 | as v2 | as v2 | as v2 |
| Payroll: Employees (names, jobs, looms) | A V E | V | A V E | — |
| Payroll: pay rates, earnings, advances, sheets, Pay Worker, Worker Ledger | A V E C | — (setting) | A V E | — |
| Payroll: Contract Rate Card | A V E | — | V | — |
| Masters: Parties, Qualities, Looms, Process Types, Designs | A V E | A V | V | V |
| Masters: credit limits, rates | E | — | — | — |
| Reports: production, stock, wastage, processing | V | V | V | V |
| Reports: finance | V | — (setting) | V | — (setting) |
| Reports: payroll, cost and profit | V | — | V | — |
| Admin: Users, Roles, Field Visibility, Feature Control, Field Help, Settings | A V E | — | — | — |
| Admin: Audit Log, Integrity Check | V | — | V | — |

## 3. Rows v3 leaves "as v2" or does not cover

v3 says "as v2" for five Finance rows (PD-51). Until the PRD owner confirms, these are the v2 values (PRD v2 Part 12 §9.2, archived). The two Payment rows are not v2: they belong to PERM-20 (PD-100):

| v2 row | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| Finance: Cheque Register status | A V E | V | A V E | V |
| Finance: Payment Invoices | A V E C | A V | A V E | — |
| Finance: Payment Approval | V E | — | — | — |
| Finance: Cash and Bank Book | A V E C | — | A V E C | — |
| Finance: Daily Expenses | A V E C | A V | A V E | V |
| Finance: Monthly Cost Sheet | A V | — | V | — |
| Finance: Purchase Bill | A V E C | — | A V E C | — |
| Finance: Manual ledger entry | A V E C | — | A V | — |
| Masters: Expense Heads, Accounts (dropped from v3) | A V E | — | A V E | — |

Changed from the v2 values by Phase 8 (23 Dec, PD-26 default "Owner and Accountant"): Cash and Bank Book gained A, E, C; Purchase Bill is a new row that adds to the Payables view row; the Cost Sheet "Lock" is the Owner's A (plus the month-lock flag).

No row in either table for: Lists, Packing Specs, Gatepass Register, Attendance, Earning Adjustment (Part 11 §7.4: Owner or Accountant only), approval requests, Account Transfer / Daily Cash Closing (they use the Cash and Bank Book row, PD-26). Which "rates" the "credit limits, rates" row covers is PD-52. Built defaults are listed in ROADMAP "Flexible options".

## 4. Storage model (PRD Part 14 §10.2, §10.3)

Permissions are stored per role as `module, sub_menu, can_view, can_add, can_edit, can_cancel`, plus special flags: `override_credit_limit`, `view_costs_profit`, `view_salaries`, `approve_large_expense`, `approve_advance`, `lock_month`, `manage_features`, `manage_fields`, `edit_field_help` (v3 added `approve_advance`, `manage_features`, `manage_fields`, `edit_field_help`). Field Visibility is stored per screen field × role (Editable / View only / Hidden, default if hidden) with per-user exceptions.

Three levels, each narrowing the one above (Part 4 §4.2): Feature (company, Feature Control) → Screen and action (role, Roles and Permissions) → Field (role, with per-user exceptions, Field Visibility).

## 5. Rules

| ID | Rule | PRD |
| --- | --- | --- |
| PERM-01 | Menus a role cannot view are hidden; buttons it cannot use (Edit, Cancel, Pay, Receive, Print) are not shown, also in the Detail View; fields Hidden by Field Visibility are absent from forms, Detail Views, lists, reports, prints, exports and dashboard cards. | §10.2; Part 4 §4.1, §4.2 |
| PERM-02 | The same checks are enforced in the database (Supabase RLS, column-safe views, checks in posting functions), so a hidden button or field cannot be bypassed. | §10.2; Part 4 §4.2 rule 6 |
| PERM-03 | Only the Owner creates users, changes roles, resets passwords and manages users (answers PD-30). At least one active Owner always exists. Users have Linked Employee and Language (labels English / Urdu / both; help order). | §10.1 |
| PERM-04 | Users are never deleted; inactive users cannot log in; their history stays. Password set by the Owner, changed by the user at first login, stored as a hash. | §10.1 |
| PERM-05 | Manager cannot edit or cancel saved entries. Exception only if the Owner turns on "Manager can edit own entries same day" (default Off), and then only their own entry on the same day. | §10.2; §10.8 |
| PERM-06 | Edit = Owner, or Accountant for finance and payroll entries. Cancel = Owner (and roles with C). Locked months need the Owner to unlock first (CC-66). | §10.2 |
| PERM-07 | Credit limit override = Owner only (flag override_credit_limit), with reason, audited. Credit limit and rate edits = Owner only (PD-52). | Part 9 §5.1; §10.2 |
| PERM-08 | Stock Adjustment and Opening Stock = Owner only (Approved By must be the Owner). | Part 8 §4.8, §4.9 |
| PERM-09 | Payroll and salary data need view_salaries; cost of goods, gross profit, cost per meter, Cost Sent and lot cost need view_costs_profit; Managers see a worker's name, job and loom only. Field Visibility may widen this per role or user (which wins: PD-53). Personal Rate Override is Owner only. | Part 11 intro, §7.1; Part 9 §5.1; Part 7 §3.1, §3.2 |
| PERM-10 | Audit Log is read-only for everyone (viewable by Owner and Accountant); never edited or deleted. | §10.6 |
| PERM-11 | Audit actions: Created, Edited, Cancelled, Approved, Rejected, Login, Failed login, Permission change, Field visibility change, Feature switch, Help text change, Viewed sensitive. Reason required for edits, cancels, overrides, rejections, adjustments. Edits keep old → new values. | §10.6 |
| PERM-12 | "(setting)" cells are switchable by the Owner: Manager and Viewer money cards, Manager payments (OQ-04, v3 default off), Manager/Viewer finance views and reports (OQ-05, v3 default no), Manager payroll pay data (default no access). | §10.2; Part 20 Q5, Q6 |
| PERM-13 | **Field Visibility** levels: Editable (if the screen permission allows editing), View only, Hidden; per role with per-user exceptions; every change audited; a preview shows the form as that role/user sees it. | Part 4 §4.2; §10.3 |
| PERM-14 | Hidden fields are still calculated and saved. A required Input field can be hidden only with a safe default chosen by the Owner, otherwise the option is disabled with the reason (CC-68). System fields (Entry No, Date, Status, Created By) cannot be hidden from anyone who can open the screen; some fields can never be hidden from the Owner. | Part 4 §4.2 rules 1–3 |
| PERM-15 | Totals that reveal a hidden value are hidden too (Rate hidden → Amount and Invoice Total hidden) unless the Owner explicitly allows them. Help for a hidden field is never shown. | Part 4 §4.2 rule 4; §4.4 rule 5 |
| PERM-16 | Feature Control, Field Visibility and Field Help are Owner-only (flags manage_features, manage_fields, edit_field_help) and audited. | Part 4 §4.3; §10.3 to §10.5 |
| PERM-17 | **Approval requests**: large expense by a Manager (approve_large_expense), large advance (approve_advance), processor over-receipt above the allowance, credit override (override_credit_limit) go to an Owner queue on the dashboard (PD-55); approve or reject with reason; both audited; the requested entry does not post until approved. | §10.2 "Approvals"; Part 10 §6.8; Part 11 §7.5; Part 7 §3.2; CC-71 |
| PERM-18 | Opening a Detail View is read-only and not audited, except "viewed by" on sensitive screens (salary sheets, cost sheet) when the setting is on. | Part 4 §4.1 |
| PERM-19 | Earning Adjustments by hand: Owner or Accountant only. Than Tools and Yarn Use Change: Manager may Add. Loom Status (Stopped/Repair) and Beam Finished: Manager or Owner (answers PD-16). | Part 11 §7.4; §10.2; Part 6 §2.9 |
| PERM-20 | Payment authorization (switch, off by default; PD-100): money leaves only against an approved payment invoice. Payment Approval permission decides; an accountant or a role copied from it never approves directly nor decides their own. See `docs/PAYMENT_AUTHORIZATION.md`. | Not in PRD v3 |

## 6. Engineering enforcement **[ENG]**

| ID | Rule |
| --- | --- |
| PERM-E1 | The permission check runs in three places: UI (hide), service layer (raise before any write), database (RLS policies and checks inside SECURITY DEFINER posting functions). The database is the authority. Feature switches are checked the same way: a switched-off feature's writes are refused by the server. |
| PERM-E2 | Base tables for transactions grant no direct UPDATE/DELETE to the `authenticated` role. All posting, editing and cancelling go through PostgreSQL functions that check `has_permission(module, sub_menu, action)` from the caller's JWT (`auth.uid()`), never from a client-supplied role. |
| PERM-E3 | Column hiding (cost, profit, salary, pay rates, and any field Hidden by Field Visibility) is done with separate tables, security-barrier views or server-side stripping filtered by flags and the field-visibility map, because RLS filters rows, not columns. Never ship a hidden column to the client and hide it only in the UI. The built `cost_fields` setting (PD-39) becomes one input to this map. |
| PERM-E4 | The service_role key never ships in the desktop app. The app uses the publishable key plus the user's session. |
| PERM-E5 | Offline, the local app enforces the last synced permissions, field visibility and feature switches; the server re-checks every queued write at sync and rejects unauthorized ones into Sync Conflicts (SYNC-12). Changes take effect at next sync/login. |
| PERM-E6 | Permission tests are generated from the table in §2 and the rows in §3 (every role × row × action) plus the flags, at both service and RLS level; Field Visibility tests cover hidden, view-only, per-user exception and "totals hidden too". |
| PERM-E7 | A field that becomes Hidden for a role after data reached that role's PC is removed or not re-sent at the next sync; data already in the local file is covered by EQ-07. |

## 7. Temporary money visibility policy (owner, 29 December 2026; PD-91)

No Field Visibility rule hides money from the **Manager** or **Accountant** roles, or from a user of those roles.

- Why: a hidden amount kept that entry's bill, ledger and cash lines off the user's PC, so balances, credit checks and
  bill allocation used partial data.
- Money means amounts, rates, costs, pay, balances, discounts, charges and credit terms. The list is `MONEY_NAMES` in
  `domain/fields.py`, with the same list in `private.money_key` (migration 20270203).
- The app refuses a new rule of this kind. A rule already saved is kept but ignored.
- Shipped defaults (owner, 29 December 2026, later the same day): the amounts and rates a Manager or Accountant types
  or checks on an entry are not hidden by the cost default, and the Owner's cost-field list cannot hide them. The list
  is `TRANSACTION_MONEY` in `domain/fields.py`, with the same list in `private.transaction_key` (migration 20270205).
  Cost, profit, stock value and pay figures still follow their permission flags. Viewer is unchanged.
- Other fields, the Viewer role, the permission table (section 2) and the shipped cost and pay defaults are unchanged.
- It takes full effect on a server only after migration 20270203 is applied there. Until then the server still holds
  lines back for a saved rule, and the app keeps its warning.
- To end it: the owner decides; then `private.money_visible_role` returns false in a new migration and
  `MONEY_VISIBLE_ROLES` is emptied in the app.
