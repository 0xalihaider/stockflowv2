# 7. Workers and pay

A worker is paid in one of two ways.

| Pay type | Earns by | Comes from |
| --- | --- | --- |
| **Salary** | The month | Salary Sheet, using attendance |
| **Contract** | The work done | Doffing, In-house Packing, Beam Loading and similar entries, using the rate card |

```mermaid
flowchart LR
    D["Doffing, packing,<br/>beam loading"] -- "contract" --> E["Earned"]
    A["Attendance"] --> SS["Salary Sheet"] -- "salary" --> E
    E --> WL["Worker ledger"]
    ADV["Advance or loan"] --> WL
    WL --> CP["Contract Pay Sheet"]
    CP --> PW["Pay Worker"]
    WL --> PW
    PW --> CB["Cash and bank"]
```

## Rate card

A rate says: this job, on this basis (metre, piece or beam), for this quality or all, earns this much **from this date**. A new rate does not change old
earnings. Rates are kept in `rate_card`. See [Contract Rate Card](../../payroll/9-2-contract-rate-card.md).

## Contract earnings

Nobody types an earning. It is written by the entry that proves the work (`worker_line`, kind "earned").

If a Doffing is edited, regraded or cancelled, the difference is written as an **adjustment**. The Owner and the Accountant can also type an
adjustment with a reason in [Contract Earnings](../../payroll/9-4-contract-earnings.md).

## Attendance and Salary Sheet

| | |
| --- | --- |
| Problem | What does each salaried worker get for this month? |
| Input | Attendance (Present, Absent, Leave, Half day, Holiday), monthly salary, overtime, deductions |
| Save writes | Attendance writes no book. **Post Sheet** writes `worker_line`: earned, and any deduction. No cash. |
| Next | Pay Worker |
| Edit or cancel | **Unpost** reverses the sheet. A worker can be on one sheet per month. |
| Seen in | Worker Ledger, Salary Register, Monthly Cost Sheet |

## Advances and loans

| | |
| --- | --- |
| Problem | A worker needs money before pay day. |
| Input | Worker, amount, account, how it is recovered |
| Save writes | `cash_line` out and `worker_line` (advance or loan, minus) |
| Next | It is recovered from later pay, the oldest first. |
| Edit or cancel | Blocked once part of it has been recovered |
| Seen in | Worker Ledger, Advances Outstanding and Ageing, Cash and Bank Book |

An amount above the limit (it starts at Rs 20,000) waits for approval. An advance that will never come back is **written off** by the Owner.

## Contract Pay Sheet

The [Contract Pay Sheet](../../payroll/9-7-contract-pay-sheet.md) lists what each contract worker earned in a period, with advances and deductions. The earnings are
already in the ledger, so the sheet writes only new **deductions**.

## Pay Worker

| | |
| --- | --- |
| Problem | Pay day: who gets how much, and what is left? |
| Input | Worker, amount, account; the balance and open advances are shown |
| Save writes | `cash_line` out and `worker_line` (paid, minus). Open advances are marked as recovered. If you pay more than is owed, the rest becomes a new Advance. |
| Edit or cancel | Never edited. Cancel it and enter it again. |
| Seen in | Worker Ledger, Pay Register, Cash and Bank Book, "Payable to Workers" card |

Example (DEMO DATA): a weaver earned Rs 15,000 and has an advance of Rs 5,000. The ledger shows 15,000 − 5,000 = **Rs 10,000** payable. You pay Rs 10,000. The balance is 0
and the advance is Recovered.

## A worker leaves

**Final Settlement** brings the balance to zero: it pays what is owed, or writes off what will not be repaid (Owner only). After that the worker can be
deactivated. StockFlow refuses to deactivate a worker whose balance is not zero.

Screens: [Employees](../../payroll/9-1-employees.md), [Attendance](../../payroll/9-3-attendance.md),
[Advances and Loans](../../payroll/9-5-advances-and-loans.md), [Salary Sheet](../../payroll/9-6-salary-sheet.md),
[Pay Worker](../../payroll/9-8-pay-worker.md), [Worker Ledger](../../payroll/9-9-worker-ledger.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/earnings.py`, `salary_sheet.py`, `contract_sheet.py`, `worker_advances.py`,
  `pay_worker.py`, `final_settlement.py`, `attendance.py`; `src/stockflow/domain/settings.py`.
- **Verified** (run): the recorded lines of 13 advances, 7 salary sheets, 7 payments to workers, 6 adjustments and 2 final settlements made by the tests.
