# Local database

## Settings of every connection

`infrastructure/db/connection.py` opens every connection in the same way:

| Setting | Why |
| --- | --- |
| `journal_mode = WAL` | Reading and writing do not block each other. A local disk is required |
| `synchronous = FULL` | A saved entry survives a power cut |
| `foreign_keys = ON` | A line cannot point to a record that does not exist |
| `busy_timeout = 5000` | A second connection waits 5 seconds instead of failing |
| `BEGIN IMMEDIATE` in `transaction()` | One save is one unit: all or nothing |

Money and quantities are Python `Decimal` values stored as text (`DECTEXT`), so no cents are lost by rounding. In SQL use
`dsum(column)` to add them; plain `SUM` would use inexact numbers. One thread uses one connection.

## The design in short

- A **document** is any entry: a bora, a doffing, an invoice, a payment. All are rows of one table, `document`. The typed values
  are JSON in its `data` column. `uses` and `creates` list what it depends on and what it makes, such as lots and beams.
- The **four books** are lists of lines that are only added to, never changed. Stock and balances are always the sum of lines.
- An **edit** adds opposite lines for the old version and new lines for the new version. A **cancel** adds only the opposite lines.

```mermaid
erDiagram
    document ||--o{ stock_movement : "stock book"
    document ||--o{ ledger_line : "party book"
    document ||--o{ cash_line : "cash and bank book"
    document ||--o{ worker_line : "worker book"
    document ||--o{ bill : "raises"
    bill ||--o{ bill_allocation : "paid by"
    party ||--o{ ledger_line : ""
    account ||--o{ cash_line : ""
    employee ||--o{ worker_line : ""
    document ||--o{ outbox : "queued as"
    document ||--o{ attachment : "photos"
    document ||--o{ document : "parent of"
```

The lines show how records belong together by their ids. Not every one is enforced as a foreign key.

## Tables

A new database (schema version 59) has 42 tables and 30 views.

| Group | Tables | Holds |
| --- | --- | --- |
| Entries | `document` | Every entry, its number, state, version and sync state |
| Four books | `stock_movement`, `ledger_line`, `cash_line`, `worker_line` | Quantity by place; party debit and credit; money in and out; what a worker earned and got |
| Bills | `bill`, `bill_allocation`, `bill_void` | Bills to pay or receive, what was paid against them, cancelled bills |
| Masters | `party`, `quality`, `loom`, `employee`, `employee_pay`, `account`, `expense_head`, `process_type`, `design`, `packing_spec`, `rate_card`, `list_item` | Lists that entries choose from. Pay is kept apart from the employee |
| Control | `setting`, `feature_switch`, `field_rule`, `field_help`, `month_lock` | What the Owner configures for the factory |
| Payment authorization | `payment_invoice` | Payment invoices and their approval |
| Old gatepasses | `gatepass`, `gatepass_event` | **Retired** inward and outward passes, still readable |
| Sync | `outbox`, `attachment`, `sync_cursor`, `server_copy`, `confirmed_line`, `superseded_line` | See [How sync works in detail](../offline-sync/details.md) |
| People on this PC | `session_profile`, `perm_cache`, `flag_cache` | Who has signed in here and what they may do, for offline use |
| This PC | `app_setting`, `number_counter` | PC code, backup folder, last sync, server address; the last number used |
| History | `audit_log`, `integrity_run` | What was done on this PC; server check results |
| Unused | `device` | Created by the first migration. No code reads it |

### Useful views

A *view* is a saved question that looks like a table.

| View | Gives |
| --- | --- |
| `stock_movement_live`, `ledger_line_live`, `cash_line_live`, `worker_line_live`, `bill_live` | The books **as they count**. Lines of refused entries and lines replaced by the server's figures are left out. Reports must read these, not the tables |
| `document_live` | Active documents that count |
| `refused_doc` | Queue entries whose lines must not count |
| `yarn_lot`, `beam`, `than`, `processed_lot`, `job_order`, `sizing_order` | Items worked out from documents |
| `contract_sheet`, `salary_sheet`, `pay_worker` | Payroll documents as tables |

The tables in the server have the same names for the shared data. Server-only tables are on the [Server](server.md) page.

## Source and verification

- `src/stockflow/infrastructure/db/connection.py`: `connect()`, `transaction()`
- `src/stockflow/infrastructure/db/migrations.py`: `migrate()`
- `src/stockflow/infrastructure/db/migrations/0019_documents.sql`, `0016_live_books.sql`, `0056_superseded_line.sql`
- **Verified by running**: all migrations were applied to an empty database in memory, and the tables, views and columns
  were listed from it on 29 December 2026.
