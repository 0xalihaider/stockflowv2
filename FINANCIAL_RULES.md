# StockFlow Financial Rules

**Source:** `docs/prd/StockFlow-PRD-v3.md` Part 3 §3.4, Part 5, Part 6, Part 7, Part 9, Part 10, Part 11, Part 14, Part 15, Part 17, Part 18. Engineering rules are marked **[ENG]**. IDs from v2 keep their meaning; dropped rules are **Retired in v3** and never reused. Payroll (Part 11) lives here because it writes money and the worker ledger.

## 1. The money ideas (PRD Part 10 §10.0)

1. A **bill** (we owe) or **invoice** (they owe us) is a promise; a **payment** or **receipt** moves money.
2. Bills are paid in full or in parts; payments are allocated to bills, oldest first.
3. Each party has one running ledger balance; each cash/bank account has one running balance; each worker has one running khata balance.

## 2. Sign conventions

| Event | Party ledger | Cash / bank |
| --- | --- | --- |
| We sell (Sales Invoice, Conversion Bill, Other Sale) | **Debit** party | — |
| Buyer pays us (Receive Payment, Received Now) | **Credit** party | **In** (cheque: only when Cleared, into Deposited To) |
| We buy on credit (Bora Entry Own, Sizing bill, bought beams, Processor bill, Purchase Bill, expense On credit) | **Credit** party | — |
| We pay a party (Make Payment, Paid Now) | **Debit** party | **Out** (cheque: only when Cleared) |
| Debit note (short weight, excess process loss, defect claim) | **Debit** supplier / processor | — |
| Yarn Purchase Return | **Debit** supplier | — |
| Sales Return | **Credit** buyer | — |
| Received cheque Bounced | **Debit** party (they owe again) | — |
| Issued cheque Bounced | **Credit** supplier (we owe again) | — |

**Party Balance = Σ Debit − Σ Credit** (F-25). Positive = they owe us.

**Worker Ledger** (opposite orientation): Earned and positive Adjustments add; Advance, Loan, Paid, Deduction and negative Adjustments subtract. **Worker Balance** (F-41) positive = we owe the worker; negative = the worker owes us (PD-47).

| Event | Worker ledger | Cash / bank |
| --- | --- | --- |
| Doffing, In-house Packing, Beam Loading, per-day earning; Salary Sheet posted | Earned + | — |
| Advance or Loan given | Advance / Loan − | **Out** |
| Pay Worker, Salary/Contract Pay Sheet payment | Paid − | **Out** |
| Other deduction; sales return charged to the weaver | Deduction − | — |
| Earning Adjustment | Adjustment ± | — |
| Advance written off (Owner) | Write-off (clears the advance; expense "Bad debts – workers"; sign not in F-41, PD-80) | — |

## 3. Bills, payments, ledger

| ID | Rule | PRD |
| --- | --- | --- |
| FIN-01 | Supplier bill only when Bora Entry Owner = Own; amount = Σ line amounts at **Bill lbs** (F-12); Due Date F-23; lot cost per lb = bill amount ÷ weighed lbs when weights differ. | Part 6 §2.1 |
| FIN-02 | Sizing bill is created by Sizing Output; defaults to Expected Sizing Bill; Bill Difference ≠ 0 warns. | Part 6 §2.4 |
| FIN-03 | Purchase Bill (PB-): Expense Head, **For Month** (default month of Date) decides the Cost Sheet month; ledger Credit; Payables. | Part 10 §6.1 |
| FIN-04 | Bill fields: Total, Paid = Σ allocated payments, Balance = Total − Paid (F-24); derived, never typed. Debit notes show in Payables as negative lines. | Part 10 §6.1 |
| FIN-05 | Status: Unpaid (Paid = 0), Partly Paid (0 < Paid < Total), Paid (Paid = Total); Overdue tag when Balance > 0 and today > Due Date. Invoices the same. | Part 10 §10.0(4) |
| FIN-06 | Allocation default: oldest bill first; the user may tick bills and type amounts. Allocated ≤ Amount (block if more). | Part 10 §6.2, §6.4 |
| FIN-07 | Unallocated money (F-28) is kept as an **advance** to/from the party and used on the next bill. | Part 10 §10.0(3) |
| FIN-08 | Make Payment: modes Cash, Bank transfer, Cheque, Online. Block Amount ≤ 0, Allocated > Amount; warn if the account goes below 0; warn if paying more than owed (extra becomes advance). | Part 10 §6.2 |
| FIN-09 | Make Payment after submit: ledger Debit; bills' Paid/Balance/Status; money out (cheque: Cheque Register Issued, Pending); audit. | Part 10 §6.2 |
| FIN-10 | Receive Payment after submit: ledger Credit immediately; invoices updated; cash/transfer money in now; a cheque moves money only when Cleared, into **Deposited To** (answers PD-18). Receivables sources: Sales Invoices (all types), Conversion Bills, Other Sales. | Part 10 §6.3, §6.4 |
| FIN-11 | Paid Now (Bora) and Received Now (invoice, Other Sale) create a real payment/receipt allocated to that document; they need payment permission (answers PD-07). Block Paid Now > Bill Amount. | Part 6 §2.1; Part 9 §5.1 |
| FIN-12 | Cheques (switch "Cheques"; switch-off only when no cheque is Pending): statuses Pending, Deposited, Cleared, Bounced, Cancelled. Cleared received → money in to Deposited To; cleared issued → money out; bounced received → ledger Debit back, invoice balance and status restored (CC-72), optional bounce charge (PD-27); bounced issued → ledger Credit back. Switch off hides the Cheque mode. | Part 10 §6.6; Part 4 §4.3 |
| FIN-13 | Cash and Bank Book: Date, Account, Source (Payment, Receipt, Expense, Salary, Contract pay, Advance, Transfer, Cheque cleared), Reference, Party / Head / Worker; Balance = Previous + In − Out. | Part 10 §6.7 |
| FIN-14 | Account Transfer: one Out and one In, same amount, one document. | Part 10 §6.7 |
| FIN-15 | Daily Cash Closing: expected closing = opening + in − out; counted cash typed; difference shown and logged. | Part 10 §6.7 |
| FIN-16 | Daily Expense (EX-): block Amount ≤ 0; Paid From an account (money out) or On credit (Payables bill + ledger Credit); For Month decides the Cost Sheet month. A Manager's expense above the large-expense limit is **Pending approval** (not posted) until the Owner approves; rejected → cancelled with reason (answers PD-17, CC-71; PERM-17). Suggested heads include Packing material. | Part 10 §6.8 |
| FIN-17 | Manual ledger entry (opening balances, corrections): Owner/Accountant; reason required; audited. | Part 10 §6.5 |
| FIN-18 | Party Ledger running balance = Previous + Debit − Credit. Types: Opening, Yarn bill, Sizing bill, Processing bill, Purchase bill, Debit note, Purchase return, Sales invoice, Sales return, Conversion bill, Other sale, Payment made, Payment received, Cheque bounced, Adjustment. Header: opening, credit limit, credit days, available credit, advance held. | Part 10 §6.5 |
| FIN-19 | **Debit note**: a claim against a supplier or processor (Bora short weight × rate when "Claim from supplier" is ticked; process loss above the allowance when "Claim from Processor" is ticked); ledger Debit; reduces what we owe. Form, series and allocation: PD-50, PD-76. | Part 6 §2.1; Part 7 §3.2; Part 10 §6.1 |
| FIN-20 | **Yarn Purchase Return** amount (F-37) is a ledger Debit that reduces the bill balance; if the bill is fully paid it becomes an advance from the supplier, used on the next bill or refunded through Receive Payment. | Part 6 §2.2; CC-02 |
| FIN-21 | **Processor bill** from Process Receipt: default rate × basis quantity; once per issue (default) or per receipt (Settings); ledger Credit; warn when it differs from rate × quantity; amount as on the processor's bill (CC-29). | Part 7 §3.2 |
| FIN-22 | **Bought beams** (Direct Beam Receipt): Rate per beam / Amount creates a supplier bill (Payables, ledger Credit). | Part 6 §2.5; Part 10 §6.1 |
| FIN-23 | **Sales Return on a fully paid invoice**: the return amount becomes a buyer advance (used on the next invoice) or is refunded through Make Payment; the user chooses each time (answers PD-14, CC-46). | Part 9 §5.4 |
| FIN-24 | **Other Sales** and Waste Disposal → Sell: ledger Debit to the buyer, Receivables, optional Received Now; income is Other income in the Cost Sheet. | Part 9 §5.6; Part 8 §4.5 |

## 4. Credit limits (PRD Part 9 §5.1, Part 10 §10.0(5), Part 12 §8.1; switch "Credit limits")

| ID | Rule |
| --- | --- |
| FIN-30 | Credit check before Save of a Sales Invoice: New Balance = Current Balance + Invoice Total − Received Now (F-27). Switch off → no credit check. |
| FIN-31 | New Balance ≤ Credit Limit → save normally. |
| FIN-32 | Over limit and party Over-limit Action = Warn → yellow message with amounts; user may save. |
| FIN-33 | Over limit and action = Block → Save disabled. Only a user with **override_credit_limit** (Owner) can approve, with a reason; audited; raised as an approval request (PERM-17). |
| FIN-34 | Buyer with an invoice overdue more than N days → same Warn/Block rule even under the limit. N = party value; Settings value (60) if the party has none (answers PD-12, CC-50). |
| FIN-35 | Credit Limit = 0 → cash only: Received Now must equal Invoice Total. |
| FIN-36 | Supplier limits record what the supplier allows us; Bora Entry warns when the supplier balance would exceed it (Part 6 §2.1; PD-13 for a 0 limit). |
| FIN-37 | Default Warn vs Block for new parties: v3 default Warn, still a client question (OQ-06). |

## 5. Workers and Payroll (PRD Part 11)

| ID | Rule | PRD |
| --- | --- | --- |
| FIN-40 | **Salary Sheet** (SAL-YYYY-MM, PD-32): Create Salary Sheet makes one row per active salary worker for the month; Monthly Salary valid in the month, pro-rata if changed mid-month; Earned F-30; Overtime = hours × (salary ÷ working days ÷ 8) × the employee's OT factor (default 1.0, answers PD-20); Bonus; Gross; Advance Deduction defaults to the recovery plan, max = Gross (PD-72); Other Deduction with reason; Net F-31. Days Present and overtime come from Attendance when on (FIN-71). | §7.6 |
| FIN-41 | **Post Sheet** writes Gross as Earned to each Worker Ledger and to the month's Cost Sheet (staff salaries). Payment at once or in parts; each payment is a Paid line and money out; status Unpaid / Partly paid / Paid. | §7.6 |
| FIN-42 | Payroll screens, pay data and salary/cost cards need **view_salaries** (Owner, Accountant by default). A Manager sees a worker's name, job and loom only, unless Field Visibility allows more (PD-53). | Part 11 intro; Part 14 §10.2 |
| FIN-43 | **Retired in v3.** Weaver wages computed from Daily Production picks (v2 Weaver Wages, WG-). Replaced by contract earnings at Doffing (FIN-62). Production-based earning remains a Settings option "Contract earning event" (OQ-11); the per-pick basis (F-20) remains an optional rate-card basis. | §2.7; §7.2; Part 16 F-20 |
| FIN-44 | **Advances and Loans** (ADV-): Type Advance or Loan; Worker Ledger Advance/Loan line and money out; **not an expense**, never in the Cost Sheet. Outstanding F-43, recovered oldest first. Write-off (worker left owing): Owner only, with reason; it becomes expense "Bad debts – workers". | §7.5; CC-57 |
| FIN-60 | **Worker Ledger** is a book: every earning, adjustment, advance, loan, payment, deduction and write-off is an append-only line with its source entry; Balance F-41; types Opening, Earned, Adjustment, Advance, Loan, Paid, Deduction, Write-off; printable in English or Urdu. Integrity: Worker balance = Σ Earned + Σ Adjustments − Σ Advances − Σ Paid − Σ Deductions; every advance is recovered, outstanding or written off (Part 18). | Part 3 §3.4; §7.9; Part 18 |
| FIN-61 | **Pay Type** Salary or Contract; exactly one pay type on any date; a change takes an effective date, closes the old one and pays salary pro-rata to the day before (CC-56); pay-type history kept. A worker with a non-zero balance cannot be made inactive until Final Settlement (CC-58). Employee Opening Balance posts to the Worker Ledger at go-live (PD-58). | §7.1 |
| FIN-62 | **Contract earnings at Doffing**: Earning = Than Meters × Share × Rate (F-38); share by shift meters since last doff (F-39, default), Equal or Manual %; rate from the Rate Card for the than's quality, grade, loom type and the worker's job, valid on the **doffing date**; posted as Earned linked to the than. Block a missing rate (CC-55) or shares ≠ 100% (CC-13). | §2.8; §7.4 |
| FIN-63 | Other earning sources (F-40): In-house Packing per piece (packers), Beam Loading per beam (fitter on contract), per day (Daily Production / Attendance). | §7.4; §3.3; §2.6; CC-63 |
| FIN-64 | **An earning is never edited.** Corrections are Earning Adjustments (+/−, reason required): automatic when a than is edited, cancelled or regraded after its earning was posted (CC-17, CC-20) or a sales return is charged to the weaver; manual for rate corrections or bonuses, by Owner or Accountant only. A paid earning's payment is never changed; the adjustment moves the next payment. | §2.8; §7.4 |
| FIN-65 | **Contract Rate Card** (RC-, switch "Contract pay"): Job, Basis (per meter of cloth / per piece packed / per beam fitted / per day), Quality, Grade, Loom Type, Rate, Effective From/To. The most specific row valid on the earning date wins; changing a rate never rewrites old earnings (CC-54); past corrections by adjustment. Personal Rate Override per worker: Owner only. | §7.2; §7.1 |
| FIN-66 | Advance checks: Owner approval above the Settings amount (Rs 20,000; PD-73); warn above the per-worker outstanding limit (Rs 50,000) or above the worker's average earnings for the pay cycle; block an inactive worker. Recovery Plan: Full at next pay / Fixed instalment / Manual (defaults: Full for Advance, Instalment for Loan; OQ-14). | §7.5 |
| FIN-67 | **Pay Worker** (PW-): Net payable = max(0, Worker Balance) (F-42); pay less → the rest stays owed; pay more → the extra becomes a new advance (CC-53); nothing negative is ever paid (CC-52); payment without a pay sheet allowed (CC-61); a wrong payment is cancelled with reason and re-entered (CC-62). Pay slip English/Urdu. | §7.0; §7.8 |
| FIN-68 | **Contract Pay Sheet** (CPS-) for any period: per contract worker with unpaid earnings, Earnings + Adjustments + Earlier owed − Suggested deduction (recovery plan) − Other = Net payable; Pay now; Carry forward = Net − Pay now; signature column. | §7.7 |
| FIN-69 | **Final Settlement** when a worker leaves: unpaid earnings, pro-rata salary to the leaving date, outstanding advances; pay the worker, or recover / Owner write-off; inactive only at balance 0 (CC-57, CC-58). | §7.8 |
| FIN-70 | **Minimum wage check** (switch): warns when a full-month contract worker's earnings are below the Settings minimum (Rs 40,000); information only; any top-up is an Owner adjustment (CC-60). | §7.7 |
| FIN-71 | **Attendance** (switch): daily grid feeds Days Present and Overtime; off → typed on the Salary Sheet; contract pay never depends on attendance. | §7.3 |
| FIN-72 | Contract earnings belong to the month of the **doffing date** for cost, whatever the pay date (answers PD-10, CC-59). | §6.9; CC-59 |
| FIN-73 | Sales return charged to the weaver: optional, weaving faults on grey only, Settings default off (OQ-19); recovered from the weaver who made the than (§5.4 says a Worker Ledger deduction, §7.4 an earning adjustment: PD-81). | Part 9 §5.4; CC-47 |

## 6. Monthly Cost Sheet (PRD Part 10 §6.9)

| ID | Rule |
| --- | --- |
| FIN-50 | Built automatically from other modules; the user only picks the month and adds notes. |
| FIN-51 | Meters Produced = Σ **doffed** meters (own); job-work meters shown separately. |
| FIN-52 | Lines: Yarn = Σ tana used × cost + Σ bana consumed incl. bana wastage × cost (actual movements, PD-03); Sizing = Σ (tana meters used ÷ beam length × beam's sizing charge); Weaving labour = Σ per-meter contract earnings with doffing date in the month; Salaries = Σ earned salaries of the month; Expense heads with Include in Cost per Meter = Yes by For Month. Grey cost per meter = Total ÷ Meters (F-32). Gaps: PD-71. |
| FIN-53 | Other Income = conversion income + waste and other sales. Sales by Type (Grey / Printed / Packed) = Σ invoices − returns. **Profit Estimate = Sales − Cost of goods sold + Other income** (F-33). |
| FIN-54 | Cost per meter by quality: yarn and sizing from that quality's production; other costs shared by meters or picks (Settings; OQ-07). |
| FIN-55 | **Lock Month** (Owner, flag lock_month, switch "Month lock"): freezes the month; later edits need the Owner to unlock; provisional than costs become final; processed-lot costs are recalculated from the final grey cost (PD-78). |
| FIN-56 | Cost, profit and margin figures need **view_costs_profit** and follow Field Visibility. |
| FIN-57 | **Processing section**: printed cost per meter and packed cost per piece from processed lots (F-46), month average shown. |
| FIN-58 | **Cost of goods sold** = Σ item cost of dispatched sales in the month (not meters × cost per meter). |

## 7. Dashboard money and worker cards (PRD Part 5)

They Owe Us = Σ positive party balances. We Owe = Σ negative party balances shown positive (suppliers, sizing units, printers, packers). Due This Week = Σ Balance of bills with Due Date ≤ today + 7. Overdue From Buyers = Σ Balance of invoices with Due Date < today. Cash in Hand / Bank Balance = account balances. Sales This Month by type = Σ invoice totals − returns. Expenses This Month = Σ expenses + salaries + contract earnings (view_salaries). Cost per Meter (view_costs_profit). Owed to Workers = Σ worker balances > 0; Advances Outstanding = Σ worker balances < 0 shown positive (both view_salaries). Pending Cheques (Cheques switch). Buyers Over Credit Limit (Credit limits switch). Money cards for Manager and Viewer are "(setting)" (PERM-12; OQ-05); cards follow Field Visibility and Feature Control.

## 8. Engineering rules

| ID | Rule |
| --- | --- |
| FIN-E1 **[ENG]** | A financial save writes the document, its ledger lines, allocations, cash/bank lines and worker-ledger lines in **one** transaction. |
| FIN-E2 **[ENG]** | Ledger lines, worker-ledger lines, cash/bank lines and allocations are append-only. Edits and cancellations write reversing lines (Part 4 §4.6), never UPDATE/DELETE. |
| FIN-E3 **[ENG]** | Money uses exact decimals (`numeric(14,2)` or as decided in EQ-01). Never float. Full precision stored; rounding only at display and final totals (BR-18). |
| FIN-E4 **[ENG]** | Bill Paid/Balance/Status, party, account and worker balances are derived (query or same-transaction projection) and reconciled by the Integrity Check: Σ ledger lines per party = displayed balance = Σ open bill/invoice balances − Σ advances; Σ allocations per bill = Paid; Σ cash lines per account + opening = balance; Σ worker-ledger lines = worker balance; Σ per-meter earnings per than = than meters × rate with shares totalling 100% (Part 18). |
| FIN-E5 **[ENG]** | Allocation of one payment across bills locks those bills (`FOR UPDATE`) so two payments cannot over-pay the same bill concurrently. |
| FIN-E6 **[ENG]** | Every document has a client-generated idempotency key (UUID). Re-submitting the same key returns the original result and never creates a second payment, bill, receipt, earning or advance. |
| FIN-E7 **[ENG]** | Cheque status changes are their own documents (dated, user, reason where needed), so a bounce after clearing reverses cleanly. |
| FIN-E8 **[ENG]** | Writes into a locked month are rejected by the database, not only by the UI (CC-66). |
| FIN-E9 **[ENG]** | Paying a worker or recovering advances locks that worker's open advances (`FOR UPDATE`) so two payments cannot recover the same advance twice; an earning is unique per (than, worker, version). |
