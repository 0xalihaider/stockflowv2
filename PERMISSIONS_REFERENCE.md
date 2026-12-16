# StockFlow Permissions Reference

**Source:** PRD Part 12 §9.1–9.3 (permission table copied unchanged), Part 2 §2.2, Part 4, Part 7 §4.1, Part 8 §5.9. Engineering enforcement rules are marked **[ENG]**.

## 1. Roles (PRD Part 12 §9.2)

| Role | In plain words |
| --- | --- |
| **Owner** | Everything: add, edit, cancel, approve; see costs, profit and salaries; manage users and settings. |
| **Manager** | **Add** new entries and **view** them. Cannot edit or cancel saved entries (asks the Owner). Cannot see salaries, costs or profit. Cannot manage users. |
| **Accountant** | Add and edit finance entries (payments, receipts, expenses, salaries, cheques). View everything else. Cannot change stock entries or users. |
| **Viewer** | Read only. Opens screens and reports allowed to the role. Cannot add, edit or delete anything. |

Custom roles: the Owner copies a role and ticks/unticks permissions (e.g. a Guard role that only adds gatepasses and marks Left Gate).

## 2. Permission table (PRD Part 12 §9.2, verbatim)

A = Add · V = View · E = Edit · C = Cancel/Delete · — = no access. "Own day" = may edit their own entry only on the same day (setting, off by default).

| Module / sub-menu | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| Dashboard: operations cards | V | V | V | V |
| Dashboard: money cards | V | V | V | V (setting) |
| Operations: all sub-menus | A V E C | A V | V | V |
| Inventory: views | V | V | V | V |
| Inventory: Stock Adjustment | A V E C | — | V | — |
| Inventory: Waste Sale | A V E C | A V | A V E | V |
| Sales: Sales Invoice, Return, Job Work Delivery | A V E C | A V | V | V |
| Sales: override credit limit | Yes | No | No | No |
| Finance: Payables, Receivables, Ledger (view) | V | V (setting) | V | V (setting) |
| Finance: Make / Receive Payment | A V E C | A V (setting) | A V E | — |
| Finance: Cheque Register status | A V E | V | A V E | V |
| Finance: Cash and Bank Book | V | — | V | — |
| Finance: Daily Expenses | A V E C | A V | A V E | V |
| Finance: Salaries, Wages, Advances | A V E C | — | A V E | — |
| Finance: Monthly Cost Sheet | V, Lock | — | V | — |
| Finance: Manual ledger entry | A V E C | — | A V | — |
| Gate | A V E C | A V | V | V |
| Masters: Parties, Qualities, Looms | A V E | A V | V | V |
| Masters: Credit limits (edit) | E | — | — | — |
| Masters: Employees | A V E | V (no pay rates) | A V E | — |
| Masters: Expense Heads, Accounts | A V E | — | A V E | — |
| Reports: production, stock, wastage | V | V | V | V |
| Reports: finance | V | — (setting) | V | — (setting) |
| Reports: cost and profit | V | — | V | — |
| Admin: Users, Roles, Settings | A V E | — | — | — |
| Admin: Audit Log | V | — | V | — |

## 3. Storage model (PRD Part 12 §9.2)

Permissions are stored per role as: `module, sub_menu, can_view, can_add, can_edit, can_cancel`, plus special flags: `override_credit_limit`, `view_costs_profit`, `view_salaries`, `approve_large_expense`, `lock_month`.

## 4. Rules

| ID | Rule | PRD |
| --- | --- | --- |
| PERM-01 | Menus a role cannot view are hidden; buttons it cannot use (Edit, Cancel, Pay) are not shown; cost, profit and salary columns are hidden in tables and reports. | §9.2 |
| PERM-02 | The same check is enforced in the database (Supabase RLS), so a hidden button cannot be bypassed. | §9.2 |
| PERM-03 | Only the Owner creates users, changes roles or resets passwords. There must always be at least one active Owner. | §9.1 |
| PERM-04 | Users are never deleted; inactive users cannot log in; their history stays. Password is set by Owner and changed by the user at first login. | §9.1 |
| PERM-05 | Manager cannot edit or cancel saved entries. Exception only if the Owner turns on "Manager can edit own entries same day" (default Off), and then only their own entry on the same day. | §9.2; §9.4 |
| PERM-06 | Edit = Owner, or Accountant for finance entries. Cancel = Owner (and roles with C). Locked months need the Owner to unlock first. | §9.2 |
| PERM-07 | Credit limit override = Owner only (flag override_credit_limit), with reason, audited. Credit limit edits = Owner only. | Part 7 §4.1; §9.2 |
| PERM-08 | Stock Adjustment = Owner only (Approved By must be Owner). | Part 6 §3.6 |
| PERM-09 | Salary sheets visible only with view_salaries (Owner, Accountant by default). Cost of Cloth and Gross Profit hidden from Manager and Viewer. | Part 8 §5.9; Part 7 §4.1 |
| PERM-10 | Audit Log is read-only for everyone (viewable by Owner and Accountant); it can never be edited or deleted. | §9.3 |
| PERM-11 | Audit actions: Created, Edited, Cancelled, Approved override, Login, Failed login, Permission change. Reason required for edits, cancels, overrides, adjustments. Edits keep old → new values. | §9.3 |
| PERM-12 | "(setting)" cells (Manager payments, Manager/Viewer finance views, Viewer money cards, Manager finance reports) are switchable by the Owner. Their defaults are open questions OQ-04 and OQ-05. | §9.2; Part 16 |

## 5. Engineering enforcement **[ENG]**

| ID | Rule |
| --- | --- |
| PERM-E1 | The permission check runs in three places: UI (hide), service layer (raise before any write), database (RLS policies and checks inside SECURITY DEFINER posting functions). The database is the authority. |
| PERM-E2 | Base tables for transactions grant no direct UPDATE/DELETE to the `authenticated` role. All posting, editing and cancelling go through PostgreSQL functions that check `has_permission(module, sub_menu, action)` from the caller's JWT (`auth.uid()`), never from a client-supplied role. |
| PERM-E3 | Column hiding (cost, profit, salary, pay rates) is done with separate tables or security-barrier views filtered by the flags, because RLS filters rows, not columns. Never ship a hidden column to the client and hide it only in the UI. |
| PERM-E4 | The service_role key never ships in the desktop app. The app uses the anon/publishable key plus the user's session. |
| PERM-E5 | Offline, the local app enforces the last synced permission set; the server re-checks every queued write at sync and rejects unauthorized ones into the conflict inbox (SYNC-12). Permission changes take effect at next sync/login. |
| PERM-E6 | Permission tests are generated from the table in §2 (every role × row × action), at both service and RLS level. |
