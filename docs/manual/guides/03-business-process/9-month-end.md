# 9. Month end

At the end of a month the factory wants to know: are the records complete, and what did one metre cost?

```mermaid
flowchart TD
    A["1. All PCs synced"] --> B["2. Integrity Check"]
    B --> C["3. Late bills and expenses entered"]
    C --> D["4. Salary Sheet posted"]
    D --> E["5. Monthly Cost Sheet"]
    E --> F["6. Reports read and compared"]
    F --> G["7. Month locked"]
```

## The steps

1. **Sync.** On every PC the status bar must say "Not yet synced: 0". The Owner settles any refused entry.
2. **[Integrity Check](../../admin/12-7-integrity-check.md).** It compares the books with each other. Open every finding.
3. **Enter what is missing**: electricity, rent, processor bills. Give each expense the right month.
4. **Post the [Salary Sheet](../../payroll/9-6-salary-sheet.md)**, so that salaries are part of the cost.
5. **Open the [Monthly Cost Sheet](../../finance/8-11-monthly-cost-sheet.md).** It adds yarn, sizing, wages and expenses, and divides them by the metres doffed.
6. **Compare**: count the cash and look at the bank statement.
7. **Lock the month** (Owner).

## Month Lock

| | |
| --- | --- |
| Problem | A figure that was already reported must not change. |
| Input | A month that has ended |
| Save writes | `month_lock`, with the cost per metre of that month. No stock and no money. |
| Next | The month's cost is final. Before, sales used a provisional cost. |
| Edit or cancel | Neither. The Owner can open the month again, and lock it again. |
| Seen in | Every entry form: a date in that month is refused |

!!! warning "The first lock closes Opening Stock"
    After any month has been locked, Opening Stock accepts no more entries. Finish the opening count first.

A mistake that is found later is corrected with an entry dated in the present month. Opening the month again changes figures that people have
already seen.

## Which report answers which question

| Question | Report |
| --- | --- |
| How much did each loom weave? | [Production](../../reports/11-1-production.md): Daily Production, Loom Efficiency |
| Why did looms stand still? | Production: Stop Analysis |
| What do we have, and what is it worth? | [Stock](../../reports/11-2-stock.md): Where-Is, Stock Value (Own) |
| How much yarn was lost, and where? | [Wastage](../../reports/11-3-wastage.md) |
| Which printer loses most cloth? | [Processing](../../reports/11-4-processing.md): Loss % by Processor and Design |
| Who owes us, and for how long? | [Finance](../../reports/11-5-finance.md): Receivable Aging |
| What do we owe the workers? | [Payroll](../../reports/11-6-payroll.md): Worker Balances |
| What did a metre cost, and did we earn on it? | [Cost and Profit](../../reports/11-7-cost-and-profit.md) |

Explanations of the figures are in [Reports and dashboards](../reports-dashboards/index.md).

## Source and verification

- **Verified** (source read): `month_lock` in `src/stockflow/services/ops/finance.py`; `final_cost.py`, `opening.py`;
  `src/stockflow/services/month_lock.py`, `reconciliation.py`; the report titles in `src/stockflow/services/reports/`.
- **Verified** (run): `tests/test_golden.py` ends with the Integrity Check without a difference.
- **Inferred**: the order of the seven steps. The program enforces only that a month must have ended before it is locked.
