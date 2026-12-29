# Learning path

You do not have to read everything. Follow the steps in order, and stop where your work stops.

```mermaid
flowchart TD
    A["1. Getting started"] --> B["2. ERP fundamentals"]
    B --> C["3. Business process"]
    C --> D["4. Training with demo data"]
    D --> E["5. Your own module"]
    E --> F["6. Reports and accounts"]
    F --> G["7. Offline work and problems"]
    G --> H["8. Owner and administrator guides"]
```

## Everybody

| Step | Read | Why now |
| --- | --- | --- |
| 1 | [Getting started](index.md) | You must be able to sign in, find a screen and read a list. |
| 2 | [ERP fundamentals](../erp-fundamentals/index.md) | Saving, cancelling and the four books work the same on every screen. Learn them once. |
| 3 | [Business process](../business-process/index.md) | You see how your entry depends on somebody else's, and who depends on yours. |
| 4 | [Training](../training/index.md) | Practise the whole journey with invented data before you touch real records. |
| 5 | The chapter of your own screens (table below) | Now the details make sense. |
| 6 | [Offline and sync](../offline-sync/index.md) | You know what is safe when the internet fails. |

Keep the [Glossary](../glossary/index.md) open. Use the [Field reference](../field-reference/index.md) to look something up,
not to read from start to end.

## Then, by job

| Your job | First | Second | Third |
| --- | --- | --- | --- |
| Store and weaving | [Operations](../../operations/index.md) | [Inventory](../../inventory/index.md) | [Inventory guide](../inventory/index.md) |
| Processing | [Processing](../../processing/index.md) | [Inventory](../../inventory/index.md) | [Inventory guide](../inventory/index.md) |
| Sales | [Sales](../../sales/index.md) | [Parties](../../masters/10-1-parties.md) | [Receivables](../../finance/8-5-receivables.md) |
| Accounts | [Accounting guide](../accounting/index.md) | [Finance](../../finance/index.md) | [Reports and dashboards](../reports-dashboards/index.md) |
| Payroll | [Workers and Payroll](../../payroll/index.md) | [Accounting guide](../accounting/index.md) | [Payroll reports](../../reports/11-6-payroll.md) |
| Owner | [Roles and permissions](../roles-permissions/index.md) | [Administration](../administration/index.md) | [Reports and dashboards](../reports-dashboards/index.md) |

The Accounting guide comes first for accounts and payroll because the screens use debit, credit and balance without
explaining them.

## For the person who looks after the system

| Step | Read | Why |
| --- | --- | --- |
| 1 | [Administration](../administration/index.md) | Users, switches and settings |
| 2 | [Backup and restore](../backup-restore/index.md) | Learn to restore **before** you need it |
| 3 | [Troubleshooting](../troubleshooting/index.md) | Common faults and what to check |
| 4 | [Security](../security/index.md) | Who can see what, and how it is enforced |
| 5 | [Deployment](../deployment/index.md) | Setting up a server and an installer |
| 6 | [Maintenance](../maintenance/index.md) | Regular checks and upgrades |

## For developers

Read the business process first: the code follows it. Then read [Architecture](../architecture/index.md),
[Development](../development/index.md) and [Security](../security/index.md). The page
[Verification](../verification/index.md) says which parts of this documentation were checked, and how.

## Are you ready?

You are ready to work alone when you can answer these without looking.

1. What is the difference between editing, cancelling and deleting?
2. Which books does a Sales Invoice change? (Stock and the party ledger. Cash only if money was received now.)
3. A supplier's balance is negative. Who owes whom? (We owe the supplier.)
4. The status bar says "Offline". May you go on entering? (Yes.)
5. Why does StockFlow refuse to cancel yesterday's Bora Entry? (Usually because its yarn has already been used.)

The answers are explained in [ERP fundamentals](../erp-fundamentals/index.md).

## Source and verification

- This page only orders the other guides. The five answers were checked against
  `src/stockflow/services/ops/service.py`, `src/stockflow/services/books.py` and
  `src/stockflow/services/auth_service.py`.
