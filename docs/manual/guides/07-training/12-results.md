# 12. Mistakes, Cash Count and Results

You learn to correct an entry, count the cash, close the month and read what the program tells you. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: edit and cancel an entry

**Goal.** Correct a mistake without hiding it. Nothing is ever deleted in StockFlow.

Make this wrong entry in Finance > Daily Expenses:

<!-- demo:mistake -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Expense** |  |  |
| Date (Auto) | `30-11-2026` | The day. |
| Head (required) | `Demo Tea and Food` | The kind of cost. |
| Amount (required) | `900` | A mistake: it should be 90. |
| Paid From (blank = on credit) | `Demo Cash` | The cash box. |
| Description | leave empty | What it was for |
| Paid To | leave empty | Who was paid |
| **On credit** |  |  |
| Party (on credit) (if on credit) | leave empty | Party the amount is payable to, when on credit |
| Credit Days | leave empty | Days allowed to pay |
| **Cost month and loom** (closed group: click it to open) |  |  |
| For Month (YYYY-MM) | leave empty | Month whose cost this belongs to |
| Loom | leave empty | Loom the cost is for |

After you press **Save** the message is `Saved EX-0003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Cash | Out 900.00 |

<!-- /demo -->

Now correct it:

1. Click the entry `EX-0003` in the list. In its Detail View press **Edit**.
2. Change **Amount** to `90`.
3. A new field appears: **Reason for change**. Type `Typed 900 in place of 90`.
4. Press **Save**. The message is <!-- demo:edit_message -->

`Saved EX-0003`

<!-- /demo -->

![An entry that is being edited](screenshots/demo/edit_entry.png)

Then you find that the entry was typed twice, so it must go:

1. Click the entry again and press **Edit**.
2. Type the reason `Entered twice`.
3. Press **Cancel entry**. The message is <!-- demo:cancel_message -->

`Entry cancelled`

<!-- /demo -->

<!-- demo:corrections.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Finance > Cash and Bank Book | Demo Cash after the wrong entry | **152,620.00** |
| Finance > Cash and Bank Book | Demo Cash after the edit | **153,430.00** |
| Finance > Cash and Bank Book | Demo Cash after the cancel | **153,520.00** |

<!-- /demo -->

**What else changes.** The cash book keeps all four lines: the wrong one, its reversal, the right one, its reversal. Admin > Audit Log keeps your reasons.

**Next.** Count the cash.

## Exercise 2: Daily Cash Closing

**Goal.** Count the cash box and compare.

**Where.** Finance > Cash and Bank Book, tab **Daily Cash Closing**.

**Fill the form.**

<!-- demo:closing -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Closing** |  |  |
| Date (Auto) | `30-11-2026` | The day you counted. |
| Account (required) | `Demo Cash` | The cash box. |
| Counted Cash (required) | `153500` | What you really counted. It is Rs 20 short. |
| Notes | `Rs 20 short` | Say what you think happened. |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Expected Closing | 153,520.00 |
| Difference | -20.00 |

The program asks **Save anyway?** with this text; choose **Yes**: `counted cash differs from the book by -20.00`

After you press **Save** the message is `Saved DCC-001`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

![Daily Cash Closing](screenshots/demo/closing.png)

**What else changes.** Nothing in the books. The difference is recorded, but the balance stays 153,520.00.

**Check it.** If the money is really lost, record it as an expense.

**Next.** Close the month.

## Exercise 3: Monthly Cost Sheet and Lock month

**Goal.** See what one meter of cloth costs, and close November.

**Where.** Finance > Monthly Cost Sheet. Choose November 2026.

Before the lock:

<!-- demo:cost_before -->

> This month you made 700.00 meters of cloth (job work apart: 100.00 m).<br>
> Total cost: Rs 236,905.83    Grey cost per meter: Rs 338.44    Printed: Rs - per m    Packed: Rs - per unit<br>
> Last month: 0.00 m, total Rs 0.00, grey Rs - per m, profit Rs 0.00<br>
> Cost per meter by quality:<br>
> 30×30 / 76×68 / 63": 700.00 m at Rs 338.44<br>
> Sales: 110,500.00 (grey 52,000.00, packed 58,500.00)    Cost of goods sold: 0.00    Other income: 3,020.00    Profit estimate: 113,520.00<br>

<!-- /demo -->

<!-- demo:report_monthly_cost_sheet -->

| Cost line | Rs | Per meter | Share |
| --- | --- | --- | --- |
| Tana yarn used | 62,833.88 | 89.76 | 27% |
| Bana yarn used | 43,726.95 | 62.47 | 18% |
| Sizing | 9,600.00 | 13.71 | 4% |
| Weaving labour (contract) | 16,170.00 | 23.10 | 7% |
| Staff salaries | 84,575.00 | 120.82 | 36% |
| Per-beam and per-day pay | 1,500.00 | 2.14 | 1% |
| Demo Electricity | 12,000.00 | 17.14 | 5% |
| Demo Loom Spares | 6,000.00 | 8.57 | 3% |
| Demo Tea and Food | 500.00 | 0.71 | 0% |

<!-- /demo -->

![The same figures as a report](screenshots/demo/report_monthly_cost_sheet.png)

Press **Lock month**. After the lock:

<!-- demo:cost_after -->

> This month you made 700.00 meters of cloth (job work apart: 100.00 m).<br>
> Total cost: Rs 236,905.83    Grey cost per meter: Rs 338.44    Printed: Rs 375.03 per m    Packed: Rs 951.73 per unit    LOCKED<br>
> Last month: 0.00 m, total Rs 0.00, grey Rs - per m, profit Rs 0.00<br>
> Cost per meter by quality:<br>
> 30×30 / 76×68 / 63": 700.00 m at Rs 338.44<br>
> Sales: 110,500.00 (grey 52,000.00, packed 58,500.00)    Cost of goods sold: 0.00    Other income: 3,020.00    Profit estimate: 113,520.00<br>

<!-- /demo -->

![The Monthly Cost Sheet, locked](screenshots/demo/cost_sheet.png)

The cost of 338.44 per meter is more than the sale price of 260. That is normal here: two full salaries are spread over only 700 meters.

!!! warning "The profit of the first month is too high"
    **Cost of goods sold** is 0.00, also after the lock. The program writes the cost on a sale when the sale is saved, and it takes the cost of the latest locked month. In the first month there is no locked month yet. So the "Profit estimate" of 113,520.00 is only sales plus other income. The report Profit by Sale Type shows such sales in the column **Sales without a cost**.

**What else changes.** Nobody can add, edit or cancel an entry of November any more. The Owner can press **Unlock month**.

**Next.** Read the results.

## Exercise 4: the Dashboard

**Where.** Dashboard. Click a card to see the list behind it.

<!-- demo:dashboard.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Dashboard | Receivables | **Rs 42,000.00** |
| Dashboard | Payables | **Rs 211,000.00** |
| Dashboard | Cash in Hand | **Rs 153,520.00** |
| Dashboard | Bank Balance | **Rs 789,625.00** |
| Dashboard | Pending Cheques | **Rs 0.00** |
| Dashboard | Buyers Over Credit Limit | **0** |
| Dashboard | Payable to Workers | **Rs 40,570.00** |
| Dashboard | Advances Outstanding | **Rs 0.00** |
| Dashboard | Looms | **Running: 1 / Stopped: 0 / Idle: 0 / Beam change: 1** |
| Dashboard | Cloth Where-Is | **Grey in factory: 199.00 m / Printed in factory: 95.00 m / Packed: 11.00 pcs / Sold awaiting dispatch: 8.00 Pounds** |

<!-- /demo -->

![The dashboard after the course](screenshots/demo/dashboard.png)

The other cards depend on the day you look. Sales This Month shows the current month, so it is zero when November is over.

- **Payables** 211,000 is 184,000 + 15,000 + 6,000 + 3,700 + the advance of 2,300 that you hold for the job work client.
- **Payable to Workers** 40,570 is the sum of the five unpaid balances.
- **Advances Outstanding** is 0.00, although Naveed still has 4,000 of the loan to pay back. The card counts only workers whose whole balance is below zero. The open loan is on the Salary Sheet and in Pay Worker.
- **Awaiting Dispatch** reminds you of the waste sold on page 8 without a gatepass.

Operations > Loom Status Board shows L-01 running with BM-02, and L-02 waiting for a beam:

![The Loom Status Board](screenshots/demo/loom_board.png)

**Next.** Follow the money in the ledgers.

## Exercise 5: the ledgers

Every entry of the course is a line in a ledger. Read each line and remember which exercise made it. When one entry has several lines, they can stand in another order on your screen; then the balance between them differs too, but the last balance is the same.

Finance > Party Ledger, tab **Statement**, the buyer:

<!-- demo:ledger_buyer -->

| Date | Type | Reference | Description | Debit | Credit | Balance | Dr/Cr |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20-11-2026 | Sales invoice | SA-0001 |  | 116,000.00 |  | 116,000.00 | Dr |
| 22-11-2026 | Sales return | SR-001 |  |  | 4,500.00 | 111,500.00 | Dr |
| 24-11-2026 | Payment received | RCV-0002 |  |  | 50,000.00 | 61,500.00 | Dr |
| 25-11-2026 | Payment received | RCV-0003 |  |  | 20,000.00 | 41,500.00 | Dr |
| 27-11-2026 | Payment received | RCV-0005 |  |  | 10,000.00 | 31,500.00 | Dr |
| 30-11-2026 | Cheque bounced | CS-002 |  | 10,000.00 |  | 41,500.00 | Dr |
| 30-11-2026 | Cheque bounced | CS-002 |  | 500.00 |  | 42,000.00 | Dr |

<!-- /demo -->

![The Party Ledger of the buyer](screenshots/demo/ledger_buyer.png)

The yarn supplier:

<!-- demo:ledger_supplier -->

| Date | Type | Reference | Description | Debit | Credit | Balance | Dr/Cr |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 02-11-2026 | Yarn bill | BE-0001 |  |  | 335,000.00 | 335,000.00 | Cr |
| 02-11-2026 | Payment made | PAY-0001 | Paid now with BE-0001 | 35,000.00 |  | 300,000.00 | Cr |
| 03-11-2026 | Purchase return | YR-001 |  | 16,000.00 |  | 284,000.00 | Cr |
| 25-11-2026 | Payment made | PAY-0002 |  | 100,000.00 |  | 184,000.00 | Cr |

<!-- /demo -->

![The Party Ledger of the supplier](screenshots/demo/ledger_supplier.png)

Finance > Cash and Bank Book, tab **Book**, Demo Cash (opening 100,000):

<!-- demo:book_cash -->

| Date | Source | Reference | Party / Head / Worker | Money In | Money Out | Balance |
| --- | --- | --- | --- | --- | --- | --- |
| 15-11-2026 | Advance | ADV-001 | Bashir Demo |  | 2,000.00 | 98,000.00 |
| 15-11-2026 | Advance | ADV-002 | Naveed Demo |  | 6,000.00 | 92,000.00 |
| 23-11-2026 | Receipt | RCV-0001 | Demo Scrap Buyer | 320.00 |  | 92,320.00 |
| 25-11-2026 | Receipt | RCV-0003 | Demo Cloth Buyer | 20,000.00 |  | 112,320.00 |
| 25-11-2026 | Receipt | RCV-0004 | Demo Job Client | 5,000.00 |  | 117,320.00 |
| 26-11-2026 | Payment | PAY-0004 | Demo Print House |  | 5,000.00 | 112,320.00 |
| 26-11-2026 | Expense | EX-0002 | Demo Tea and Food |  | 500.00 | 111,820.00 |
| 28-11-2026 | Transfer | AT-001 |  | 50,000.00 |  | 161,820.00 |
| 30-11-2026 | Contract pay | PW-0001 | Bashir Demo |  | 5,300.00 | 156,520.00 |
| 30-11-2026 | Contract pay | PW-0002 | Imran Demo |  | 3,000.00 | 153,520.00 |
| 30-11-2026 | Expense | EX-0003 | Demo Tea and Food |  | 900.00 | 152,620.00 |
| 30-11-2026 | Expense | EX-0003 | Demo Tea and Food | 900.00 |  | 153,520.00 |
| 30-11-2026 | Expense | EX-0003 | Demo Tea and Food |  | 90.00 | 153,430.00 |
| 30-11-2026 | Expense | EX-0003 | Demo Tea and Food | 90.00 |  | 153,520.00 |

<!-- /demo -->

![The Cash Book](screenshots/demo/book_cash.png)

Demo Bank (opening 1,000,000):

<!-- demo:book_bank -->

| Date | Source | Reference | Party / Head / Worker | Money In | Money Out | Balance |
| --- | --- | --- | --- | --- | --- | --- |
| 02-11-2026 | Payment | PAY-0001 | Demo Yarn Traders |  | 35,000.00 | 965,000.00 |
| 25-11-2026 | Payment | PAY-0002 | Demo Yarn Traders |  | 100,000.00 | 865,000.00 |
| 26-11-2026 | Cheque cleared | CS-001 | Demo Cloth Buyer | 50,000.00 |  | 915,000.00 |
| 26-11-2026 | Expense | EX-0001 | Demo Electricity |  | 12,000.00 | 903,000.00 |
| 28-11-2026 | Transfer | AT-001 |  |  | 50,000.00 | 853,000.00 |
| 30-11-2026 | Cheque cleared | CS-003 | Demo Sizing Works |  | 18,000.00 | 835,000.00 |
| 30-11-2026 | Contract pay | PW-0003 | Hamid Demo |  | 45,375.00 | 789,625.00 |

<!-- /demo -->

![The Bank Book](screenshots/demo/book_bank.png)

Workers and Payroll > Worker Ledger, Bashir:

<!-- demo:khata_bashir -->

| Date | Type | Reference | Description | Earned (+) | Given / Paid (−) | Balance | Dr / Cr |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10-11-2026 | Earned | TH-0001 | Than | 1,000.00 |  | 1,000.00 | Payable to worker |
| 10-11-2026 | Earned | TH-0002 | Than | 1,000.00 |  | 2,000.00 | Payable to worker |
| 11-11-2026 | Earned | TH-0003 | Than | 1,200.00 |  | 3,200.00 | Payable to worker |
| 11-11-2026 | Earned | TH-0004 | Than | 1,200.00 |  | 4,400.00 | Payable to worker |
| 11-11-2026 | Earned | TH-0005 | Than | 900.00 |  | 5,300.00 | Payable to worker |
| 12-11-2026 | Earned | TH-0006 | Than | 1,000.00 |  | 6,300.00 | Payable to worker |
| 12-11-2026 | Earned | TH-0007 | Than | 1,000.00 |  | 7,300.00 | Payable to worker |
| 15-11-2026 | Advance | ADV-001 | Cash advance |  | 2,000.00 | 5,300.00 | Payable to worker |
| 30-11-2026 | Paid | PW-0001 | Payment |  | 5,300.00 | 0.00 |  |

<!-- /demo -->

![The Worker Ledger of Bashir](screenshots/demo/khata_bashir.png)

Naveed:

<!-- demo:khata_naveed -->

| Date | Type | Reference | Description | Earned (+) | Given / Paid (−) | Balance | Dr / Cr |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 15-11-2026 | Loan | ADV-002 | Cash advance |  | 6,000.00 | -6,000.00 | Receivable from worker |
| 30-11-2026 | Earned | SAL-2026-11 | Salary | 39,200.00 |  | 33,200.00 | Payable to worker |

<!-- /demo -->

![The Worker Ledger of Naveed](screenshots/demo/khata_naveed.png)

Double-click a line to open the entry behind it. This is the Detail View of the sales invoice:

![The Detail View of invoice SA-0001](screenshots/demo/sale_detail.png)

**Next.** The reports.

## Exercise 6: the reports

**Goal.** Find your entries again in the reports. Choose the report, set the dates 01-11-2026 to 30-11-2026 (or 30-11-2026 for a report with one date), press **Show**.

The tables leave out empty columns and the columns that count days up to today.

### Production

Daily Production:

<!-- demo:report_daily_production -->

| Date | Entry | Loom | Shift | Weaver | Meters | Max m | Efficiency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10-11-2026 | PR-0001 | L-01 | Morning | Bashir Demo | 125.00 | 161.37 | 77.46% |
| 10-11-2026 | PR-0002 | L-01 | Night | Imran Demo | 125.00 | 161.37 | 77.46% |
| 11-11-2026 | PR-0003 | L-01 | Morning | Bashir Demo | 150.00 | 161.37 | 92.96% |
| 11-11-2026 | PR-0004 | L-01 | Night | Imran Demo | 100.00 | 161.37 | 61.97% |
| 12-11-2026 | PR-0005 | L-01 | Morning | Bashir Demo | 150.00 | 161.37 | 92.96% |
| 12-11-2026 | PR-0006 | L-01 | Night | Imran Demo | 150.00 | 161.37 | 92.96% |
| 13-11-2026 | PR-0007 | L-02 | Morning | Tariq Demo | 34.00 | 43.89 | 77.46% |
| 14-11-2026 | PR-0008 | L-02 | Morning | Tariq Demo | 33.00 | 43.89 | 75.19% |
| 15-11-2026 | PR-0009 | L-02 | Morning | Tariq Demo | 33.00 | 43.89 | 75.19% |

<!-- /demo -->

![Report Daily Production](screenshots/demo/report_daily_production.png)

Loom Efficiency:

<!-- demo:report_loom_efficiency -->

| Level | Loom / Type | Type | Meters | Max m | Efficiency | Target |
| --- | --- | --- | --- | --- | --- | --- |
| Loom | L-01 | Air Jet | 800.00 | 968.19 | 82.63% | 85% |
| Loom | L-02 | Normal Power Loom | 100.00 | 131.67 | 75.95% |  |
| Loom type | Air Jet | Air Jet | 800.00 | 968.19 | 82.63% |  |
| Loom type | Normal Power Loom | Normal Power Loom | 100.00 | 131.67 | 75.95% |  |

<!-- /demo -->

Weaver Performance:

<!-- demo:report_weaver_performance -->

| Weaver | Meters | Efficiency | Doffed m | B grade | Earnings |
| --- | --- | --- | --- | --- | --- |
| Bashir Demo | 425.00 | 87.79% | 380.00 | 15.79% | 7,300.00 |
| Imran Demo | 375.00 | 77.46% | 320.00 | 12.50% | 6,200.00 |
| Tariq Demo | 100.00 | 75.95% | 100.00 | 0.00% | 1,500.00 |

<!-- /demo -->

Stop Analysis. The 450 minutes are from 22:30 to 06:00:

<!-- demo:report_stop_analysis -->

| Loom | Reason | Recorded in | Minutes |
| --- | --- | --- | --- |
| L-01 | Power cut | Daily Production | 60.00 |
| L-02 | Power cut | Loom Status | 450.00 |

<!-- /demo -->

Beam Report:

<!-- demo:report_beam_report -->

| Beam | Lot | Quality | Loom(s) | Length m | Cloth expected m | Woven m | Thans | Tana used Pounds | Tana expected Pounds | Beam-end Pounds | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | T-01 | 30×30 / 76×68 / 63" | L-01 | 540.00 | 500.00 | 500.00 | 5.00 | 112.20 | 112.20 | 0.00 | Finished |
| BM-02 | T-01 | 30×30 / 76×68 / 63" | L-01 | 540.00 | 500.00 | 200.00 | 2.00 | 67.32 | 44.88 | 0.00 | On loom |
| BM-03 | T-01 | 30×30 / 76×68 / 63" |  | 540.00 | 500.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | Ready |
| DB-01 |  | 30×30 / 76×68 / 63" |  | 216.00 | 200.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | Ready |
| C-01 |  | 20×20 / 60×60 / 63" | L-02 | 108.00 | 100.00 | 100.00 | 1.00 | 26.57 | 26.57 | 0.00 | Finished |

<!-- /demo -->

### Stock

Yarn Stock and Ageing. T-01 is one line here, although it lies in two stores:

<!-- demo:report_yarn_stock_and_ageing -->

| Lot | Owner | Yarn | Count | Use | Balance Pounds | Value Rs |
| --- | --- | --- | --- | --- | --- | --- |
| B-01 | Own | Cotton | 30 | Bana | 287.00 | 91,840.00 |
| T-01 | Own | Cotton | 30 | Tana | 155.00 | 54,250.00 |

<!-- /demo -->

![Report Yarn Stock and Ageing](screenshots/demo/report_yarn_stock_and_ageing.png)

Cloth Stock by Stage:

<!-- demo:report_cloth_stock_by_stage -->

| Stage | Quality | Grade | Owner | Quantity | Unit | Value Rs |
| --- | --- | --- | --- | --- | --- | --- |
| Fents | 30×30 / 76×68 / 63" | Fent | Own | 7.00 | m | 0.00 |
| Grey cloth | 30×30 / 76×68 / 63" | A | Own | 99.00 | m | 33,505.25 |
| Grey cloth | 30×30 / 76×68 / 63" | B | Own | 100.00 | m | 33,843.69 |
| Packed | 30×30 / 76×68 / 63" | A | Own | 11.00 | pcs | 0.00 |
| Printed | 30×30 / 76×68 / 63" | A | Own | 90.00 | m | 0.00 |
| Printed | 30×30 / 76×68 / 63" | B | Own | 5.00 | m | 0.00 |
| Sold, awaiting dispatch |  |  | Own | 8.00 | Pounds | 0.00 |

<!-- /demo -->

Stock Value (Own). Only yarn and grey cloth have a value here:

<!-- demo:report_stock_value_own -->

| Stock | Value Rs | Lots without a cost |
| --- | --- | --- |
| Yarn | 146,090.00 | 0 |
| Fents | 0.00 |  |
| Grey cloth | 67,348.94 |  |
| Packed | 0.00 |  |
| Printed | 0.00 |  |
| Sold, awaiting dispatch | 0.00 |  |

<!-- /demo -->

Gate: Daily Dispatch Register:

<!-- demo:report_gate_daily_dispatch_register -->

| Date | Gatepass | Vehicle | Driver | Packages | Items | Left gate at |
| --- | --- | --- | --- | --- | --- | --- |
| 16-11-2026 | GP-0001 | DEMO-202 |  | 0.00 | 1.00 |  |
| 20-11-2026 | GP-0002 | DEMO-404 | Demo Driver | 0.00 | 3.00 | 15:30 |

<!-- /demo -->

Gate: Awaiting Dispatch:

<!-- demo:report_gate_awaiting_dispatch -->

| Sale date | Invoice | Party | Item | Quantity | Unit |
| --- | --- | --- | --- | --- | --- |
| 23-11-2026 | OS-001 | Demo Scrap Buyer | Sizing | 8.00 | Pounds |

<!-- /demo -->

### Wastage and processing

Sizing Wastage:

<!-- demo:report_sizing_wastage -->

| Closed on | Sizing party | Sizing Input | Sent Pounds | In beams Pounds | Returned Pounds | Wasted Pounds | Wastage |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 06-11-2026 | Demo Sizing Works | SI-001 | 400.00 | 336.61 | 55.00 | 8.39 | 2.10% |

<!-- /demo -->

![Report Sizing Wastage](screenshots/demo/report_sizing_wastage.png)

Bana Wastage per Beam is empty for November, because Beam Finished has the date of the day you pressed it. Set **To** to today to see the two beams.

Job Work Reconciliation:

<!-- demo:report_job_work_reconciliation -->

| Order | Client | Received Pounds | In cloth Pounds | Returned Pounds | Held Pounds | Wasted Pounds | Wastage | Delivered m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| JW-001 | Demo Job Client | 126.57 | 52.41 | 73.50 | 0.00 | 0.66 | 0.52% | 100.00 |

<!-- /demo -->

Issue vs Receipt:

<!-- demo:report_issue_vs_receipt -->

| Processor | Issue | Sent on | Sent m | Good m | Rejected m | Returned m | Fents m | Loss m | Still out m | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Demo Print House | PI-0001 | 13-11-2026 | 300.00 | 285.00 | 5.00 | 0.00 | 4.00 | 6.00 | 0.00 | Closed |

<!-- /demo -->

![Report Issue vs Receipt](screenshots/demo/report_issue_vs_receipt.png)

Processing Cost per Meter. 30.53 is more than the rate of 30, because the rejected meters are also paid:

<!-- demo:report_processing_cost_per_meter -->

| Date | Receipt | Processor | Design | Quality | Good m | Charge Rs | Charge per m |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 17-11-2026 | PR-P-0001 | Demo Print House | D-101 | 30×30 / 76×68 / 63" | 285.00 | 8,700.00 | 30.53 |

<!-- /demo -->

### Finance

Party Balances:

<!-- demo:report_party_balances -->

| Party | Receivable | Payable | Balance | Credit limit | % of limit |
| --- | --- | --- | --- | --- | --- |
| Demo Cloth Buyer | 42,000.00 |  | 42,000.00 | 200,000.00 | 21.00% |
| Demo Job Client |  | 2,300.00 | -2,300.00 |  |  |
| Demo Print House |  | 3,700.00 | -3,700.00 |  |  |
| Demo Sizing Works |  | 15,000.00 | -15,000.00 |  |  |
| Demo Spares Store |  | 6,000.00 | -6,000.00 |  |  |
| Demo Yarn Traders |  | 184,000.00 | -184,000.00 |  |  |

<!-- /demo -->

![Report Party Balances](screenshots/demo/report_party_balances.png)

Cheques:

<!-- demo:report_cheques -->

| Cheque date | Entry | Cheque No | Direction | Party | Bank | Amount | Status | Deposited to |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 26-11-2026 | RCV-0002 | 0051 | Received | Demo Cloth Buyer | Demo Buyer Bank | 50,000.00 | Cleared | Demo Bank |
| 28-11-2026 | RCV-0005 | 0052 | Received | Demo Cloth Buyer |  | 10,000.00 | Bounced |  |
| 30-11-2026 | PAY-0003 | 000101 | Issued | Demo Sizing Works |  | 18,000.00 | Cleared | Demo Bank |

<!-- /demo -->

Cash and Bank:

<!-- demo:report_cash_and_bank -->

| Account | Type | Opening | In | Out | Closing |
| --- | --- | --- | --- | --- | --- |
| Demo Bank | Bank | 1,000,000.00 | 50,000.00 | 260,375.00 | 789,625.00 |
| Demo Cash | Cash | 100,000.00 | 76,310.00 | 22,790.00 | 153,520.00 |

<!-- /demo -->

Expenses by Head:

<!-- demo:report_expenses_by_head -->

| For Month | Head | Entries | Amount |
| --- | --- | --- | --- |
| 11-2026 | Demo Electricity | 1.00 | 12,000.00 |
| 11-2026 | Demo Loom Spares | 1.00 | 6,000.00 |
| 11-2026 | Demo Tea and Food | 1.00 | 500.00 |

<!-- /demo -->

### Payroll

Worker Balances:

<!-- demo:report_worker_balances -->

| Worker | Job | Pay type | Payable | Balance |
| --- | --- | --- | --- | --- |
| Imran Demo | Weaver | Contract | 3,200.00 | 3,200.00 |
| Kamal Demo | Packer | Contract | 1,170.00 | 1,170.00 |
| Naveed Demo | Guard | Salary | 33,200.00 | 33,200.00 |
| Tariq Demo | Weaver | Contract | 1,500.00 | 1,500.00 |
| Yusuf Demo | Fitter | Contract | 1,500.00 | 1,500.00 |

<!-- /demo -->

![Report Worker Balances](screenshots/demo/report_worker_balances.png)

Contract Earnings by Worker, Quality, Grade:

<!-- demo:report_contract_earnings_by_worker_quality_grade -->

| Worker | Quality | Grade | Quantity | Amount |
| --- | --- | --- | --- | --- |
| Bashir Demo | 30×30 / 76×68 / 63" | A | 320.00 | 6,400.00 |
| Bashir Demo | 30×30 / 76×68 / 63" | B | 60.00 | 900.00 |
| Imran Demo | 30×30 / 76×68 / 63" | A | 280.00 | 5,600.00 |
| Imran Demo | 30×30 / 76×68 / 63" | B | 40.00 | 600.00 |
| Kamal Demo | 30×30 / 76×68 / 63" |  | 78.00 | 1,170.00 |
| Tariq Demo |  |  | 0.00 | 300.00 |
| Tariq Demo | 20×20 / 60×60 / 63" | A | 100.00 | 1,200.00 |
| Yusuf Demo | 20×20 / 60×60 / 63" |  | 1.00 | 500.00 |
| Yusuf Demo | 30×30 / 76×68 / 63" |  | 2.00 | 1,000.00 |

<!-- /demo -->

Salary Register:

<!-- demo:report_salary_register -->

| Month | Sheet | Worker | Days present | Gross | Advance | Other deduction | Net |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 11-2026 | SAL-2026-11 | Hamid Demo | 30.00 | 45,375.00 | 0.00 | 0.00 | 45,375.00 |
| 11-2026 | SAL-2026-11 | Naveed Demo | 28.00 | 39,200.00 | 2,000.00 | 0.00 | 37,200.00 |

<!-- /demo -->

Pay Register:

<!-- demo:report_pay_register -->

| Date | Payment | Worker | Paid | Balance now |
| --- | --- | --- | --- | --- |
| 30-11-2026 | PW-0001 | Bashir Demo | 5,300.00 | 0.00 |
| 30-11-2026 | PW-0002 | Imran Demo | 3,000.00 | 3,200.00 |
| 30-11-2026 | PW-0003 | Hamid Demo | 45,375.00 | 0.00 |

<!-- /demo -->

### Cost and profit

Sales by Type, Buyer, Quality:

<!-- demo:report_sales_by_type_buyer_quality -->

| Type | Buyer | Quality | Quantity | Sales less returns |
| --- | --- | --- | --- | --- |
| Grey | Demo Cloth Buyer | 30×30 / 76×68 / 63" | 200.00 | 52,000.00 |
| Packed | Demo Cloth Buyer | 30×30 / 76×68 / 63" | 65.00 | 58,500.00 |

<!-- /demo -->

Profit by Sale Type:

<!-- demo:report_profit_by_sale_type -->

| Type | Sales | Cost of goods | Gross profit | Sales without a cost |
| --- | --- | --- | --- | --- |
| Grey | 52,000.00 | 0.00 | 0.00 | 52,000.00 |
| Packed | 58,500.00 | 0.00 | 0.00 | 58,500.00 |

<!-- /demo -->

**Next.** The last check.

## Exercise 7: Integrity Check

**Goal.** Let the program test its own books.

**Where.** Admin > Integrity Check. Press **Check this PC**. The text says <!-- demo:integrity_said -->

`Pass: local copy (may include entries not yet uploaded)`

<!-- /demo -->

<!-- demo:integrity -->

| Check | Result |
| --- | --- |
| Stock never negative | OK |
| Stock changed only by its own entries | OK |
| Every than is doffed once | OK |
| Beams against their length | OK |
| Grey cloth by place and by than | OK |
| Cancelled and edited entries add to zero | OK |
| Bills paid within their total | OK |
| Payments against bills | OK |
| Account transfers | OK |
| Bills agree with the party ledger | OK |
| Cash and bank accounts | OK |
| Worker balances agree with their entries | OK |
| Earnings agree with doffing | OK |
| Closed sizing orders add up | OK |
| Bana of finished beams is used up | OK |
| Finished beams add up | OK |
| Doffing has Daily Production | OK |
| Cloth sent for processing is all accounted for | OK |
| Packed lots against their entries | OK |
| Moves between places lose nothing | OK |
| Sold against dispatched | OK |

<!-- /demo -->

![The Integrity Check](screenshots/demo/integrity.png)

If a check fails after the course, do not correct the books by hand. See [Integrity Check](../administration/integrity-check.md).

**Next.** Compare everything with [13. The complete demo data](13-dataset.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run. The edit, the cancel, Lock month and the Integrity Check were done with their own buttons.
- Cost on a sale: `src/stockflow/services/ops/sales.py`, `services/ops/finance.py` (`latest_cost`), `services/reports/cost.py`.
- Card Advances Outstanding: `src/stockflow/services/dashboard.py`, `_workers`.
- Screen chapters: [Dashboard](../../dashboard/3-1-dashboard.md), [Monthly Cost Sheet](../../finance/8-11-monthly-cost-sheet.md), [Integrity Check](../../admin/12-7-integrity-check.md).
