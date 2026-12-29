# Worker pay

There are two kinds of workers. A **salary** worker earns by the month. A **contract** worker earns by the work done.

## Rates by quality

The [Contract Rate Card](../../payroll/9-2-contract-rate-card.md) holds a rate for a job and a basis (meter, piece, beam or
day). A rate can also name a quality, a grade and a loom type. A blank means "all".

**How one rate is chosen:**

1. Take the rates of this job and basis that are valid on the date.
2. Drop those that name another quality, grade or loom type.
3. The most exact one wins. Quality counts most (4 points), then grade (2), then loom type (1).
4. If two are equal, the later start date wins.

Example: Weaver 20 per meter for all, and Weaver 22 for one quality. A than of that quality is paid 22; all others 20. A
rate for quality only (4) beats a rate for grade and loom type (2 + 1 = 3).

No rate, no doffing: a contract weaver's than cannot be saved until a rate exists.

## Contract earnings

| Job | Formula | Example |
|---|---|---|
| Weaver, per meter (F-38) | than meters × share × rate | 100 × 55% × 20 = **1,100** |
| Packer, per piece (F-40) | pieces × rate | 78 × 15 = **1,170** |
| Beam fitter, per beam | beams × rate | |
| Per day | one rate for each day worked | |

**The share (F-39).** If two weavers wove a than, the share is the meters of each since the last doffing ÷ all these
meters: 55 ÷ 100 = 55%. The setting can also be *equal* or *manual*.

Example (DEMO DATA): two weavers wove 500 m each on one loom. Ten thans of 100 m were doffed. Each than gives each weaver
100 × 50% × 20 = 1,000. After ten thans each has earned **10,000**.

**When:** at doffing, dated the doffing. A setting can move this to Daily Production.

**Corrections.** An earning is never taken out of the ledger. If the than is edited, regraded or cancelled, the difference
is added as an *Adjustment*. A worker who was already paid is then shown as owing the difference.

## Salary

DEMO DATA: monthly salary 45,000; 30 working days; 26 days present; 10 overtime hours; bonus 1,000; advance 5,000; other
deduction 500.

| No | Step | Formula | Result |
|---|---|---|---|
| F-30 | Earned salary | 45,000 × 26 ÷ 30 | **39,000** |
| | Overtime | hours × salary × factor ÷ (days × 8) = 10 × 45,000 × 1 ÷ 240 | **1,875** |
| | Gross | 39,000 + 1,875 + 1,000 | **41,875** |
| F-31 | Net | 41,875 − 5,000 − 500 | **36,375** |

- Days present come from Attendance: Present 1, Half day 0.5, Holiday 1, Leave 0, Absent 0. These values are settings.
- If nothing is marked, all working days are proposed. You can type another number.
- If the salary changed in the month, the program uses the average over the days.
- Posting the sheet moves **no money**. It only adds the earning. [Pay Worker](../../payroll/9-8-pay-worker.md) pays.

## Contract pay sheet

**Formula:** net = everything unpaid up to the period end − advance deduction − other deduction.

"Everything unpaid" is earnings of the period + adjustments + the earlier balance. The earnings are already in the ledger
from the doffing, so the sheet does not add them again. You can pay less than the net; the rest is carried on.

## Advances and loans

**Formula:** outstanding = advance − Σ recovered − written off (F-43). 2,000 − 1,500 = **500**.

- An advance is **not an expense**. It lowers the worker balance and the account.
- Recovery plans: full, by instalment, or manual. The oldest advance is taken first.
- Taking an advance back on a sheet adds **no ledger line**. The advance already lowered the balance on the day it was
  given.

The ledger of the salary worker above:

| Line | Amount | Balance |
|---|---|---|
| Advance | −5,000 | −5,000 |
| Earned (gross) | +41,875 | 36,875 |
| Deduction (other) | −500 | **36,375** |
| Paid | −20,000 | 16,375 |
| Paid | −16,375 | 0 |
| Advance (paid too much) | −3,625 | **−3,625** |

The balance after the sheet, 36,375, is the net of the sheet. This is the best check of a sheet.

## Paying

Net payable = the balance, or 0 if the balance is below zero (F-42). If you pay more than is unpaid, the program asks. The
extra becomes a **new advance**: above, 20,000 was paid when 16,375 was due, so 3,625 is a new advance.

A payment cannot be edited. Cancel it and enter it again.

## Final settlement

Used when a worker leaves. Net = balance + salary of the last month up to the day − other deduction. A plus is paid. A
minus can be received in cash, and the Owner may write off the rest as the expense "Bad debts – workers".

## Pay in the cost figures

| Payment | In the cost per meter? |
|---|---|
| Contract earnings | Yes, in the month of the work |
| Gross salary on a sheet | Yes, in the month of the sheet |
| Advance, loan | No |
| Money paid by Pay Worker | No. The earning was counted already |

## Source and verification

- `domain/pay.py`: `pick_rate`, `pay_on`; `services/ops/earnings.py`; `services/ops/salary_sheet.py`;
  `contract_sheet.py`; `worker_advances.py`; `pay_worker.py`; `final_settlement.py`; `attendance.py`.
- **Verified:** weavers, packer, salary sheet, advance and overpayment were saved on demo databases. The rate choice was run too. **Read in the source,
  not run:** contract pay sheet, attendance values, final settlement and fitter and day rates.
