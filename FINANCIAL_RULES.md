# StockFlow Financial Rules

**Source:** PRD Part 2 §2.2, Part 3 §3.4, Part 4, Part 7, Part 8, Part 12, Part 13. Engineering rules are marked **[ENG]**.

## 1. The three money ideas (PRD Part 8 §8.0)

1. A **bill** (we owe) or **invoice** (they owe us) is a promise; a **payment** or **receipt** moves money.
2. Bills are paid in full or in parts; payments are allocated to bills.
3. Each party has one running ledger balance; each cash/bank account has one running balance.

## 2. Sign convention (one rule, everywhere)

| Event | Party ledger | Cash / bank |
| --- | --- | --- |
| We sell to a buyer (Sales Invoice, Conversion Bill, Waste Sale on credit) | **Debit** party | — |
| Buyer pays us (Receive Payment, Received Now) | **Credit** party | **In** (cheque: only when Cleared) |
| We buy on credit (Bora Entry Own, Sizing bill, Purchase Bill, expense On credit) | **Credit** party | — |
| We pay a party (Make Payment, Paid Now) | **Debit** party | **Out** (cheque: only when Cleared) |
| Sales Return | **Credit** buyer | — |
| Received cheque Bounced | **Debit** party (they owe again) | — |
| Issued cheque Bounced | **Credit** supplier (we owe again) | — |

**Party Balance = Σ Debit − Σ Credit** (F-25). Positive = they owe us. Negative = we owe them.

## 3. Rules

| ID | Rule | PRD |
| --- | --- | --- |
| FIN-01 | Supplier bill is created only when Bora Entry Owner = Own; amount = Σ line amounts (F-12); Due Date = Date + party Credit Days (F-23). | Part 5 §2.1 |
| FIN-02 | Sizing bill is created by Sizing Output; defaults to Expected Sizing Bill; Bill Difference ≠ 0 warns. | Part 5 §2.3 |
| FIN-03 | Purchase Bill (other credit purchases) has an Expense Head and feeds Payables, ledger Credit and the Cost Sheet (For Month gap: PD-09). | Part 8 §5.1 |
| FIN-04 | Bill fields: Total, Paid = Σ allocated payments, Balance = Total − Paid (F-24). Paid and Balance are derived from allocations, never typed. | Part 8 §5.1 |
| FIN-05 | Bill status: Unpaid (Paid = 0), Partly Paid (0 < Paid < Total), Paid (Paid = Total). Overdue tag when Balance > 0 and today > Due Date. Invoices use the same rules. | Part 8 §8.0(4) |
| FIN-06 | Allocation default: oldest bill first. The user may tick bills and type amounts. Allocated ≤ Amount (block if more). | Part 8 §5.2, §5.4 |
| FIN-07 | Unallocated money (F-28) is kept as an **advance** to/from the party and used against the next bill automatically. | Part 8 §8.0(3) |
| FIN-08 | Make Payment: block Amount ≤ 0; block Allocated > Amount; warn if From Account balance would go below 0; warn if paying more than owed (extra becomes advance). | Part 8 §5.2 |
| FIN-09 | Make Payment after submit: ledger Debit; bills' Paid/Balance/Status; cash/bank money out (cheque: Cheque Register Issued, Pending); dashboard; audit. | Part 8 §5.2 |
| FIN-10 | Receive Payment after submit: ledger Credit immediately; invoices' Received/Balance/Status; cash/transfer money in now; cheque money in only when Cleared, shown as Pending Cheques until then. | Part 8 §5.4 |
| FIN-11 | Paid Now on Bora Entry and Received Now on Sales Invoice create a real Make Payment / Receive Payment record allocated to that document (not a field on the bill). Block Paid Now > Bill Amount. Permission question PD-07 / OQ-04. | Part 5 §2.1; Part 7 §4.1 |
| FIN-12 | Cheque statuses: Pending, Deposited, Cleared, Bounced, Cancelled. Cleared received → bank In to Deposited To; Cleared issued → bank Out; Bounced received → ledger Debit back to party, invoice balance back up, optional bounce charge; Bounced issued → ledger Credit back to supplier. | Part 8 §5.6 |
| FIN-13 | Cash and Bank Book: every in/out has Date, Account, Source (Payment, Receipt, Expense, Salary, Wages, Advance, Transfer, Cheque cleared), Reference, Party/Head; Balance = Previous + In − Out. | Part 8 §5.7 |
| FIN-14 | Account Transfer: one Out from the source account and one In to the target account, same amount, one document. | Part 8 §5.7 |
| FIN-15 | Daily Cash Closing (optional): expected closing = opening + in − out; user types counted cash; the difference is shown and logged. | Part 8 §5.7 |
| FIN-16 | Daily Expense: block Amount ≤ 0; Paid From is a cash/bank account (money out) or On credit (Payables bill + ledger Credit); For Month defaults to the month of Date and decides the Cost Sheet month; warn above the large-expense limit when the user is a Manager. | Part 8 §5.8 |
| FIN-17 | Manual ledger entry (opening balances, corrections): Owner/Accountant only; reason required; audited. | Part 8 §5.5 |
| FIN-18 | Party Ledger running balance = Previous + Debit − Credit; header shows Opening, Credit Limit, Credit Days, Available Credit, Advance held; printable/shareable PDF. | Part 8 §5.5 |

## 4. Credit limits (PRD Part 7 §4.1, Part 8 §8.0(5), Part 10 §7.1)

| ID | Rule |
| --- | --- |
| FIN-30 | Credit check runs before Save of a Sales Invoice: New Balance = Current Balance + Invoice Total − Received Now (F-27). |
| FIN-31 | New Balance ≤ Credit Limit → save normally. |
| FIN-32 | Over limit and party Over-limit Action = Warn → yellow message with amounts; user may save. |
| FIN-33 | Over limit and action = Block → Save disabled. Only a user with **override_credit_limit** (Owner) can approve, with a reason; the override is audited. |
| FIN-34 | Buyer with an invoice overdue more than N days → same Warn/Block rule even if under the limit (N source precedence: PD-12). |
| FIN-35 | Credit Limit = 0 → no credit: Received Now must equal Invoice Total. |
| FIN-36 | Supplier limits record what the supplier allows us; StockFlow warns before buying beyond it (threshold detail PD-13). |
| FIN-37 | Default Warn vs Block for new parties is OQ-06. Do not assume. |

## 5. Salaries, wages, advances (PRD Part 8 §5.9–5.11)

| ID | Rule |
| --- | --- |
| FIN-40 | Salary sheet rows are created for every active monthly-paid employee by "Create Salary Sheet" for a month. Earned (F-30), Overtime, Bonus, Advance Deduction (default instalment from 5.11), Other Deduction (reason), Net (F-31). |
| FIN-41 | Posting a salary sheet sends Σ (Earned + Overtime + Bonus) to the Cost Sheet of the month under Staff salaries; each payment writes money out; advance balances are reduced. |
| FIN-42 | Salary data is visible only with **view_salaries** (Owner, Accountant by default). |
| FIN-43 | Weaver wages are computed from Daily Production rows in the period: Picks for Pay (F-19, unit OQ-02), Gross by basis (per pick F-20, per meter, daily), optional B-grade deduction, Advance deduction, Net. Gross goes to the Cost Sheet as Weaver wages (month split PD-10). |
| FIN-44 | An advance is a cash/bank money out and an employee balance; it is **not** an expense and never enters the Cost Sheet. Balance = Amount − Σ deductions. |

## 6. Monthly Cost Sheet (PRD Part 8 §5.12)

| ID | Rule |
| --- | --- |
| FIN-50 | Built automatically from other modules; the user only picks the month and adds notes. |
| FIN-51 | Meters Produced counts own production only; job-work meters are shown separately. |
| FIN-52 | Lines: yarn (actual tana used and bana issued × lot rate; PD-03), sizing (tana meters used ÷ beam length × beam sizing charge), expense heads with Include in Cost per Meter = Yes by For Month, posted salaries and wages. Total ÷ Meters = Cost per Meter (F-32). |
| FIN-53 | Other Income = conversion income + waste sales. Profit Estimate = Sales − Meters sold × cost per meter + Other income (F-33). Sales = Σ invoice totals − returns. |
| FIN-54 | Cost per meter by quality: yarn and sizing from that quality's production; other costs shared by meters or picks (Settings; OQ-07). |
| FIN-55 | **Lock Month** (Owner, flag lock_month): freezes the month; later edits need the Owner to unlock; the cost per meter is copied to thans made that month. |
| FIN-56 | Cost, profit and margin figures are visible only with **view_costs_profit**. |

## 7. Dashboard money cards (PRD Part 4)

They Owe Us = Σ positive party balances. We Owe = Σ negative party balances shown positive. Due This Week = Σ Balance of payable bills with Due Date ≤ today + 7. Overdue From Buyers = Σ Balance of invoices with Due Date < today. Cash in Hand = cash account balance. Bank Balance = Σ bank balances. Sales This Month = Σ invoice totals − returns. Expenses This Month = Σ expenses + salaries + wages posted. Pending Cheques = Σ received cheques with status Pending. Buyers Over Credit Limit = count with Balance > Limit. Visibility: PD-08, OQ-05.

## 8. Engineering rules

| ID | Rule |
| --- | --- |
| FIN-E1 **[ENG]** | A financial save writes the document, its ledger lines, its allocations and its cash/bank lines in **one** transaction. |
| FIN-E2 **[ENG]** | Ledger lines, cash/bank lines and allocations are append-only. Edits and cancellations write reversing lines (PRD Part 12 §9.2), never UPDATE/DELETE. |
| FIN-E3 **[ENG]** | Money uses exact decimals (`numeric(14,2)` or as decided in EQ-01). Never float. |
| FIN-E4 **[ENG]** | Bill Paid/Balance/Status, party balances and account balances are derived (query or same-transaction projection) and reconciled nightly: Σ ledger lines per party = displayed balance; Σ allocations per bill = Paid; Σ cash lines per account + opening = balance. |
| FIN-E5 **[ENG]** | Allocation of one payment across bills locks those bills (`FOR UPDATE`) so two payments cannot over-pay the same bill concurrently. |
| FIN-E6 **[ENG]** | Every document has a client-generated idempotency key (UUID). Re-submitting the same key returns the original result and never creates a second payment, bill or receipt. |
| FIN-E7 **[ENG]** | Cheque status changes are their own documents (dated, user, reason where needed), so a bounce after clearing reverses cleanly. |
| FIN-E8 **[ENG]** | Writes into a locked month are rejected by the database, not only by the UI. |
