# Dashboard and reports

This guide explains every card on the Dashboard and every report: what the number means, how it is worked out, which
records it comes from, who can see it, and why it can be zero or differ from another screen.

## Words used here

| Word | Meaning |
|---|---|
| Card | One tile on the Dashboard: a title and a figure |
| Report | A list for a date or a period, with filters, totals, export and print |
| Book | A table of lines that are added up: stock, party ledger, cash and bank, worker ledger |
| Live | Worked out from the saved entries each time you open it |
| Bill | One amount to pay (payable) or to receive (receivable), with a due date |
| Allocation | The part of a payment that is set against a bill |

## Pages

| Page | Read it to |
|---|---|
| [Dashboard cards](1-dashboard-cards.md) | Understand each card |
| [How reports work](2-how-reports-work.md) | Choose dates, filter, export, and know who sees what |
| [Production, wastage and processing reports](3-production-wastage-processing-reports.md) | Read factory reports |
| [Stock and gate reports](4-stock-reports.md) | Read stock reports |
| [Finance and payroll reports](5-finance-payroll-reports.md) | Read money and pay reports |
| [Cost and profit reports](6-cost-profit-reports.md) | Read cost, sales and profit reports |
| [Investigate a mismatch](7-investigate-a-mismatch.md) | Find out why two figures differ |

## Where a figure comes from

```mermaid
flowchart LR
    E[Saved entry] --> S[Stock book]
    E --> L[Party ledger]
    E --> C[Cash and bank book]
    E --> W[Worker ledger]
    E --> B[Bills and allocations]
    S --> D[Dashboard and reports]
    L --> D
    C --> D
    W --> D
    B --> D
    E --> D
```

No total is stored. The program adds the lines when you open the page. Two pages can still show different figures,
because they add different lines. The last page of this guide shows how to find the reason.

## Source and verification

- Verified against `services/dashboard.py`, `services/reports/`, `ui/pages/dashboard.py`, `ui/pages/reports.py`.
- The figures in this guide were produced by running the real services on throw-away databases with DEMO DATA.
- Not verified here: the screens by eye, and the same figures on a PC joined to a server.
