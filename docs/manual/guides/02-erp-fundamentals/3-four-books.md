# The four books

A **book** is a list of lines that only grows. Each line says: on this date, because of this document, this much came in or
went out. StockFlow keeps four books.

| Book | Counts | Where to look | Table |
| --- | --- | --- | --- |
| Stock | Pounds, metres, pieces and beams at each place | [Stock Movement History](../../inventory/6-10-stock-movement-history.md) | `stock_movement` |
| Party ledger | Money between you and each party | [Party Ledger](../../finance/8-7-party-ledger.md) | `ledger_line` |
| Cash and bank | Money in each of your accounts | [Cash and Bank Book](../../finance/8-9-cash-and-bank-book.md) | `cash_line` |
| Worker ledger | Money between you and each worker | [Worker Ledger](../../payroll/9-9-worker-ledger.md) | `worker_line` |

The database refuses any change or deletion of a line in these tables. To correct a line, StockFlow adds an opposite one.

## 1. Stock

> Stock at a place = everything that came in − everything that went out

A **place** is a stage, not always a room.

| Place | What is there | Unit |
| --- | --- | --- |
| Tana store, Bana store | Yarn in the factory | Pounds |
| At sizing | Yarn at the sizing unit | Pounds |
| Beams ready | Sized beams that are not on a loom | Beams |
| On loom | The rest of the warp on the loom | Metres |
| On loom (bana) | Weft yarn given to the loom | Pounds |
| Grey cloth | Woven, unprinted cloth in the factory | Metres |
| At processor | Your cloth at a printer or packer | Metres |
| Printed | Printed cloth back in the factory | Metres |
| Packed | Finished packs | Pieces, packs, cartons or bales |
| Fents | Short pieces | Metres |
| Sold, awaiting dispatch | Sold goods that have not left the gate | As sold |
| Waste | Waste yarn, by type | Pounds |

Moving goods takes them from one place and adds them to the next. Stock can never go below zero: StockFlow refuses such an
entry.

## 2. Party ledger

Each line is a **debit** or a **credit**.

- **Debit (DR)**: the party owes us more, or we owe them less. Example: we sell cloth; we pay a supplier.
- **Credit (CR)**: we owe the party more, or they owe us less. Example: we buy yarn; a buyer pays us.

> Party balance = total debit − total credit

A **positive** balance means they owe us. A **negative** balance means we owe them.

Example (DEMO DATA), a supplier:

| Date | Event | Debit | Credit | Balance |
| --- | --- | --- | --- | --- |
| 05-01-2027 | Yarn bought | | 350,000 | −350,000 |
| 12-01-2027 | We pay part | 100,000 | | −250,000 |

We still owe Rs 250,000.

### Bills and allocation

A **bill** follows one purchase or sale until it is paid. Matching a payment to a bill is called **allocation**. Here Rs 100,000
is allocated to the bill, which becomes **Partly Paid**. Money that is not matched to any bill is an **advance**.
StockFlow uses it for the next bill of that party.

The ledger answers "how much in total?". Bills answer "for which purchase, and is it late?".

## 3. Cash and bank

> Account balance = opening balance + money in − money out

A cheque changes this book only when it is marked **Cleared**. The party ledger changes on the date of the payment.

## 4. Worker ledger

> Worker balance = opening + earned ± adjustments − advances − paid − deductions + write-offs

A **positive** balance means that we owe the worker. Note that this is the other way round from the party ledger.

Example (DEMO DATA), a contract weaver:

| Event | Amount | Balance |
| --- | --- | --- |
| Earned from doffing | +15,000 | 15,000 |
| Advance given | −5,000 | 10,000 |
| Paid | −8,000 | 2,000 |

Rs 2,000 is payable to the worker.

An advance reduces the balance on the day it is given. When it is later "recovered" from pay, the balance is not reduced a
second time.

## Why the figures agree

Every screen reads the same lines. The [Integrity Check](../../admin/12-7-integrity-check.md) also compares the books with each
other: for example that no stock is below zero, that a bill agrees with the ledger, and that cancelled entries add to
zero.

Entries that the server has refused are left out of all totals until the Owner settles them.

The [Accounting guide](../accounting/index.md) and the [Inventory guide](../inventory/index.md) go deeper.

## Source and verification

- **Verified** (source read): `src/stockflow/services/books.py`, `posting.py`, `reconciliation.py`; migrations
  `0012_ledger_cash.sql`, `0016_live_books.sql`, `0021_worker_ledger.sql`, `0051_client_yarn_return.sql`,
  `0053_process_receipt.sql` in `src/stockflow/infrastructure/db/migrations/`.
- **Verified** (run): `tests/test_worker_ledger.py`, `tests/test_golden.py`.
