# 11. Workers and Pay

Contract workers already earned money while you wove and packed. Now you add attendance, advances and corrections, make the two pay sheets and pay. Read [how to read the tables](01-start.md#how-to-read-the-tables) first if you have not done so.

## Exercise 1: Attendance

**Goal.** Mark two days for the salary workers.

**Where.** Workers and Payroll > Attendance.

**Fill the form.**

<!-- demo:attendance -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Day** |  |  |
| Date (Auto) | `10-11-2026` | The day you are marking. |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Worker | leave Hamid Demo | leave Naveed Demo | Worker whose attendance this is |
| Status | leave Present | leave Present | Every salary worker starts as Present. |
| In (HH:MM) | `08:00` | empty | Time the worker came in (optional) |
| Out (HH:MM) | `18:00` | empty | Time the worker left (optional) |
| Overtime Hours | `2` | empty | Extra hours that are paid. |

After you press **Save** the message is `Saved ATT-2026-11-10`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

![Attendance](screenshots/demo/attendance.png)

The next day:

<!-- demo:attendance2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Day** |  |  |
| Date (Auto) | `11-11-2026` | The next day. |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Worker | leave Hamid Demo | leave Naveed Demo | Worker whose attendance this is |
| Status | leave Present | `Half day` | Present, absent, leave, half day or holiday |
| In (HH:MM) | empty | empty | Time the worker came in (optional) |
| Out (HH:MM) | empty | empty | Time the worker left (optional) |
| Overtime Hours | empty | empty | Overtime hours worked that day |

After you press **Save** the message is `Saved ATT-2026-11-11`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

**What else changes.** The Salary Sheet counts these days.

**Check it.** Contract workers are not listed. They are paid by work, not by day.

**Next.** Give advances.

## Exercise 2: Advances and loans

**Goal.** Give one worker an advance and one a loan. An **advance** is taken back from the next pay; a **loan** is taken back in parts.

**Where.** Workers and Payroll > Advances and Loans.

**Fill the form.**

<!-- demo:advance1 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Advance** |  |  |
| Date (Auto) | `15-11-2026` | The day the worker got the money. |
| Worker (required) | `Bashir Demo` | Who got it. |
| Type | leave `Advance` | Advance against coming pay, or a larger loan repaid in instalments |
| Amount (required) | `2000` | How much. |
| Paid From (required) | `Demo Cash` | The cash box. |
| **Recovery** |  |  |
| Recovery Plan (blank = by type) (Auto) | `Full at next pay` | Take all of it back from the next pay. |
| Instalment (for instalments) | leave empty | Amount taken back at each pay |
| Reason / Notes | leave empty | Why the money was given |

After you press **Save** the message is `Saved ADV-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Cash | Out 2,000.00 |
| Worker Ledger | Bashir Demo | Advance -2,000.00 |

<!-- /demo -->

![Advances and loans](screenshots/demo/advance1.png)

The loan:

<!-- demo:advance2 -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Advance** |  |  |
| Date (Auto) | `15-11-2026` | The day the worker got the money. |
| Worker (required) | `Naveed Demo` | Who got it. |
| Type | `Loan` | A bigger amount, paid back in parts. |
| Amount (required) | `6000` | How much. |
| Paid From (required) | `Demo Cash` | The cash box. |
| **Recovery** |  |  |
| Recovery Plan (blank = by type) (Auto) | leave empty: the program fills it | How the money is taken back from pay |
| Instalment (for instalments) | `2000` | Taken back every month. |
| Reason / Notes | leave empty | Why the money was given |

After you press **Save** the message is `Saved ADV-002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Cash | Out 6,000.00 |
| Worker Ledger | Naveed Demo | Loan -6,000.00 |

<!-- /demo -->

**What else changes.** Cash falls. The worker's balance falls by the same amount.

**Check it.** Bashir's balance was 7,300. Now it is 5,300.

**Next.** Correct an earning.

## Exercise 3: Earning Adjustment

**Goal.** Pay Tariq something extra.

**Where.** Workers and Payroll > Contract Earnings, tab **Earning Adjustment**.

**Fill the form.**

<!-- demo:earning_adjustment -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Adjustment** |  |  |
| Date (Auto) | `16-11-2026` | The day you decide it. |
| Worker (required) | `Tariq Demo` | The worker. |
| Amount (+ / −) (required) | `300` | Plus pays more, minus pays less. |
| Reason (required) | `Cleaned the hall` | It is shown on the Worker Ledger. |
| Linked entry | leave empty | Entry this adjustment is about, if any |
| Notes | leave empty | Any remark you want to keep |

After you press **Save** the message is `Saved EA-001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Worker Ledger | Tariq Demo | Adjustment 300.00 |

<!-- /demo -->

**What else changes.** Tariq's balance rises to 1,500.

**Check it.** The reason is shown on the Worker Ledger.

**Next.** Make the contract sheet.

## Exercise 4: Contract Pay Sheet

**Goal.** See on one page what every contract worker should get.

**Where.** Workers and Payroll > Contract Pay Sheet.

Type the dates and press **Create Pay Sheet**. The program fills the list. You need not change it. Then press **Post Sheet**.

<!-- demo:contract_sheet -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Sheet** |  |  |
| Date (Auto) | `30-11-2026` | The day of the sheet. |
| From (required) | `01-11-2026` | First day of work to pay. |
| To (required) | `30-11-2026` | Last day of work to pay. |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Line 2 | Line 3 | Line 4 | Line 5 | Why |
| --- | --- | --- | --- | --- | --- | --- |
| Worker | leave Bashir Demo | leave Imran Demo | leave Kamal Demo | leave Tariq Demo | leave Yusuf Demo | Contract worker of this row |
| Meters / Pieces | 30×30 / 76×68 / 63" A 320 m · 30×30 / 76×68 / 63" B 60 m | 30×30 / 76×68 / 63" A 280 m · 30×30 / 76×68 / 63" B 40 m | empty | 20×20 / 60×60 / 63" A 100 m | beams: 3 | Calculated or copied by the program. Cloth woven by quality and grade, beams and days of the period |
| Earnings | 7,300.00 | 6,200.00 | 1,170.00 | 1,200.00 | 1,500.00 | Calculated or copied by the program. Earned in the period |
| Adjustments | 0.00 | 0.00 | 0.00 | 300.00 | 0.00 | Calculated or copied by the program. Corrections and bonuses of the period, + or − |
| Earlier Balance | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | Calculated or copied by the program. Payable from before, less anything already paid |
| Advances Outstanding | 2,000.00 | 0.00 | 0.00 | 0.00 | 0.00 | Calculated or copied by the program. Advances and loans still receivable |
| Suggested Deduction | leave 2,000.00 | leave 0.00 | leave 0.00 | leave 0.00 | leave 0.00 | Advance taken back now; follows the recovery plan unless typed |
| Other Deduction | leave 0.00 | leave 0.00 | leave 0.00 | leave 0.00 | leave 0.00 | Any other amount cut, with a reason |
| Deduction Reason | empty | empty | empty | empty | empty | Why the other amount is cut |
| Net Payable | 5,300.00 | 6,200.00 | 1,170.00 | 1,500.00 | 1,500.00 | Calculated or copied by the program. Payable to the worker after deductions |
| Pay Now | leave 5,300.00 | leave 6,200.00 | leave 1,170.00 | leave 1,500.00 | leave 1,500.00 | Money to hand over now |
| Carry Forward | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | Calculated or copied by the program. Left for later |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Total Earnings | 17,370.00 |
| Total Net Payable | 15,670.00 |
| Total Pay Now | 15,670.00 |

The program asks **Save anyway?** with this text; choose **Yes**: `Bashir Demo earned 7,300.00 in Nov 2026, below the minimum wage`; `Imran Demo earned 6,200.00 in Nov 2026, below the minimum wage`; `Kamal Demo earned 1,170.00 in Nov 2026, below the minimum wage`; `Tariq Demo earned 1,500.00 in Nov 2026, below the minimum wage`; `Yusuf Demo earned 1,500.00 in Nov 2026, below the minimum wage`

After you press **Post Sheet** the message is `Saved CPS-0001`. The program recorded:

Nothing in the stock or money books; only the entry itself.

<!-- /demo -->

![The Contract Pay Sheet](screenshots/demo/contract_sheet.png)

Bashir: 320 m × 20 + 60 m × 15 = 7,300 earned, − 2,000 advance = 5,300 **net payable**.

The warning about the minimum wage is right: the demo workers worked only a few days.

**What else changes.** Nothing in the books. The earnings were recorded on the day of the work; the sheet fixes what will be deducted and paid.

**Next.** The salaries.

## Exercise 5: Salary Sheet

**Goal.** Record the salaries of November.

**Where.** Workers and Payroll > Salary Sheet. Choose the month and press **Create Salary Sheet**. At first the program shows only the days you marked:

<!-- demo:salary_sheet.first -->

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Worker | leave Hamid Demo | leave Naveed Demo | Salary worker of this row |
| Monthly Salary | 45,000.00 | 42,000.00 | Calculated or copied by the program. Salary valid in the month, pro-rata if it changed |
| Working Days | 30.00 | 30.00 | Calculated or copied by the program. Days in a full month of salary |
| Days Present | leave 2.00 | leave 1.50 | Days worked; from Attendance, or typed |
| Earned | 3,000.00 | 2,100.00 | Calculated or copied by the program. Salary earned for the days present |
| Overtime Hours | leave 2.00 | leave 0.00 | Overtime hours of the month |
| Overtime Amount | 375.00 | 0.00 | Calculated or copied by the program. Money for overtime |
| Bonus | leave 0.00 | leave 0.00 | Extra amount given this month |
| Gross | 3,375.00 | 2,100.00 | Calculated or copied by the program. Everything earned this month; posted to the Worker Ledger |
| Advances Outstanding | 0.00 | 6,000.00 | Calculated or copied by the program. Advances and loans still receivable |
| Advance Deduction | leave 0.00 | leave 2,000.00 | Advance taken back from this salary; follows the recovery plan unless typed |
| Other Deduction | leave 0.00 | leave 0.00 | Any other amount cut, with a reason |
| Deduction Reason | empty | empty | Why the other amount is cut |
| Net Salary | 3,375.00 | 100.00 | Calculated or copied by the program. Salary to hand over |

<!-- /demo -->

In a real month you mark every day. In the course, type the days by hand in **Days Present**, then press **Post Sheet**:

<!-- demo:salary_sheet -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Sheet** |  |  |
| Month (required) | `Nov 2026` | The month to pay. |

The lines (the program fills them; check them and type only what the table shows):

| Column | Line 1 | Line 2 | Why |
| --- | --- | --- | --- |
| Worker | leave Hamid Demo | leave Naveed Demo | Salary worker of this row |
| Monthly Salary | 45,000.00 | 42,000.00 | Calculated or copied by the program. Salary valid in the month, pro-rata if it changed |
| Working Days | 30.00 | 30.00 | Calculated or copied by the program. Days in a full month of salary |
| Days Present | `30` | `28` | Type the real days, because the course marked only two days in Attendance. |
| Earned | 45,000.00 | 39,200.00 | Calculated or copied by the program. Salary earned for the days present |
| Overtime Hours | leave 2.00 | leave 0.00 | Overtime hours of the month |
| Overtime Amount | 375.00 | 0.00 | Calculated or copied by the program. Money for overtime |
| Bonus | leave 0.00 | leave 0.00 | Extra amount given this month |
| Gross | 45,375.00 | 39,200.00 | Calculated or copied by the program. Everything earned this month; posted to the Worker Ledger |
| Advances Outstanding | 0.00 | 6,000.00 | Calculated or copied by the program. Advances and loans still receivable |
| Advance Deduction | leave 0.00 | leave 2,000.00 | Advance taken back from this salary; follows the recovery plan unless typed |
| Other Deduction | leave 0.00 | leave 0.00 | Any other amount cut, with a reason |
| Deduction Reason | empty | empty | Why the other amount is cut |
| Net Salary | 45,375.00 | 37,200.00 | Calculated or copied by the program. Salary to hand over |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Total Gross | 84,575.00 |
| Total Net Salary | 82,575.00 |

After you press **Post Sheet** the message is `Saved SAL-2026-11`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Worker Ledger | Hamid Demo | Earned 45,375.00 |
| Worker Ledger | Naveed Demo | Earned 39,200.00 |

<!-- /demo -->

![The Salary Sheet](screenshots/demo/salary_sheet.png)

Naveed: 42,000 ÷ 30 × 28 = 39,200. Hamid: 45,000 + 2 hours overtime (375).

**What else changes.** The salaries are now owed to the workers and are a cost of the month.

**Next.** Pay.

## Exercise 6: Pay Worker

**Goal.** Pay three workers. **Net payable** is what you owe after advances and deductions.

**Where.** Workers and Payroll > Pay Worker.

**Fill the form.**

<!-- demo:pay_bashir -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Payment** |  |  |
| Date (Auto) | `30-11-2026` | The day of the pay. |
| Worker (required) | `Bashir Demo` | Who is paid. |
| From Account (required) | `Demo Cash` | Where the money comes from. |
| Pay Amount (blank = net payable) (Auto) | leave empty: the program fills it | Money handed over. Blank = the whole net payable. Less: the rest stays payable. More: kept as advance |
| **Deduction** |  |  |
| Other Deduction | leave empty | Taken off before paying, with a reason |
| Deduction Reason (if deducted) | leave empty | Why it is deducted |
| Notes | leave empty | Anything to remember about this payment |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Unpaid Earnings | 5,300.00 |
| Advances Outstanding | 0.00 |
| Net Payable | 5,300.00 |
| Advance Recovered | 0.00 |
| New Advance | 0.00 |
| Balance after payment | 0.00 |

Under the form: `11-11-2026  TH-0003  Earned  1,200.00`; `11-11-2026  TH-0004  Earned  1,200.00`; `11-11-2026  TH-0005  Earned  900.00`; `12-11-2026  TH-0006  Earned  1,000.00`; `12-11-2026  TH-0007  Earned  1,000.00`

After you press **Pay** the message is `Saved PW-0001`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Cash | Out 5,300.00 |
| Worker Ledger | Bashir Demo | Paid -5,300.00 |

<!-- /demo -->

![Pay Worker](screenshots/demo/pay_bashir.png)

Imran gets only a part:

<!-- demo:pay_imran -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Payment** |  |  |
| Date (Auto) | `30-11-2026` | The day of the pay. |
| Worker (required) | `Imran Demo` | Who is paid. |
| From Account (required) | `Demo Cash` | Where the money comes from. |
| Pay Amount (blank = net payable) (Auto) | `3000` | Less than the net payable: a part payment. |
| **Deduction** |  |  |
| Other Deduction | leave empty | Taken off before paying, with a reason |
| Deduction Reason (if deducted) | leave empty | Why it is deducted |
| Notes | leave empty | Anything to remember about this payment |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Unpaid Earnings | 6,200.00 |
| Advances Outstanding | 0.00 |
| Net Payable | 6,200.00 |
| Advance Recovered | 0.00 |
| New Advance | 0.00 |
| Balance after payment | 3,200.00 |

Under the form: `10-11-2026  TH-0001  Earned  1,000.00`; `10-11-2026  TH-0002  Earned  1,000.00`; `11-11-2026  TH-0003  Earned  800.00`; `11-11-2026  TH-0004  Earned  800.00`; `11-11-2026  TH-0005  Earned  600.00`; `12-11-2026  TH-0006  Earned  1,000.00`; `12-11-2026  TH-0007  Earned  1,000.00`

After you press **Pay** the message is `Saved PW-0002`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Cash | Out 3,000.00 |
| Worker Ledger | Imran Demo | Paid -3,000.00 |

<!-- /demo -->

Hamid is paid from the bank:

<!-- demo:pay_hamid -->

| Field | What to type or select | Why |
| --- | --- | --- |
| **Payment** |  |  |
| Date (Auto) | `30-11-2026` | The day of the pay. |
| Worker (required) | `Hamid Demo` | Who is paid. |
| From Account (required) | `Demo Bank` | Where the money comes from. |
| Pay Amount (blank = net payable) (Auto) | leave empty: the program fills it | Money handed over. Blank = the whole net payable. Less: the rest stays payable. More: kept as advance |
| **Deduction** |  |  |
| Other Deduction | leave empty | Taken off before paying, with a reason |
| Deduction Reason (if deducted) | leave empty | Why it is deducted |
| Notes | leave empty | Anything to remember about this payment |

Before you save, the form shows:

| Calculated (automatic) | You must see |
| --- | --- |
| Unpaid Earnings | 45,375.00 |
| Advances Outstanding | 0.00 |
| Net Payable | 45,375.00 |
| Advance Recovered | 0.00 |
| New Advance | 0.00 |
| Balance after payment | 0.00 |

Under the form: `30-11-2026  SAL-2026-11  Earned  45,375.00`

After you press **Pay** the message is `Saved PW-0003`. The program recorded:

| Book | Item | Change |
| --- | --- | --- |
| Cash and Bank Book | Demo Bank | Out 45,375.00 |
| Worker Ledger | Hamid Demo | Paid -45,375.00 |

<!-- /demo -->

**What else changes.** Cash falls and Bashir's balance is zero.

**Check it.** The list under the form shows which work is paid.

**Next.** Pay two more.

## Two ways to pay, two amounts

Do not pay Naveed in this course. The figures for a worker with a loan need care:

- The Salary Sheet says **Net Salary 37,200**: 39,200 minus one instalment of 2,000. The buttons **Pay** and **Pay all** on the sheet pay from this sheet, with today's date.
- **Pay Worker** offers **Net Payable 33,200** for the same worker: 37,200 minus the 4,000 that are left of the loan. If you leave Pay Amount empty, the whole loan is taken back at once.

If the worker should pay the loan back in parts, type the amount of the sheet, or pay from the sheet.

## Check the page

<!-- demo:payroll.verify -->

| Open | Look for | You must see |
| --- | --- | --- |
| Workers and Payroll > Worker Ledger | Bashir Demo | **0.00** |
| Workers and Payroll > Worker Ledger | Imran Demo | **3,200.00** |
| Workers and Payroll > Worker Ledger | Tariq Demo | **1,500.00** |
| Workers and Payroll > Worker Ledger | Yusuf Demo | **1,500.00** |
| Workers and Payroll > Worker Ledger | Kamal Demo | **1,170.00** |
| Workers and Payroll > Worker Ledger | Hamid Demo | **0.00** |
| Workers and Payroll > Worker Ledger | Naveed Demo | **33,200.00** |
| Finance > Cash and Bank Book | Demo Cash | **153,520.00** |
| Finance > Cash and Bank Book | Demo Bank | **789,625.00** |

<!-- /demo -->

## Next

Go to [12. Mistakes, cash count and results](12-results.md).

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form on this page was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- The figures 37,200, 4,000 and 33,200 of Naveed were read from both forms in the same run. **Not verified**: a payment with the buttons Pay and Pay all of a sheet.
- `src/stockflow/ui/pages/pay_worker.py`, `salary_sheet.py`, `contract_sheet.py`.
- Screen chapters: [Salary Sheet](../../payroll/9-6-salary-sheet.md), [Contract Pay Sheet](../../payroll/9-7-contract-pay-sheet.md), [Pay Worker](../../payroll/9-8-pay-worker.md), [Worker Ledger](../../payroll/9-9-worker-ledger.md).
