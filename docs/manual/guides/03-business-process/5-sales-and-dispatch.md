# 5. Sales and dispatch

A sale and a departure are two different events. The invoice says who owns the goods. The gatepass says that they have left.

```mermaid
flowchart LR
    S["Grey, printed,<br/>packed or fents"] -- "Sales Invoice" --> A["Sold,<br/>awaiting dispatch"]
    A -- "Dispatch Gatepass" --> O["Gone"]
    O -- "Sales Return" --> S
    S -. "invoice" .-> L["Buyer owes us"]
    L -. "receipt" .-> C["Cash and bank"]
```

## Sales Invoice

| | |
| --- | --- |
| Problem | What did we sell, for how much, and will the buyer pay? |
| Input | Buyer; thans, lots or metres from stock; rate; discount, freight, tax; money received now |
| Save writes | `stock_movement`: − cloth, + sold awaiting dispatch. `bill` (receivable) and `ledger_line` (debit). Earlier advances of the buyer are used at once. |
| Children | **Received Now** makes a Receipt. |
| Next | Dispatch Gatepass, Receive Payment |
| Edit or cancel | Blocked while a gatepass or return uses it, or when another receipt has paid its bill |
| Seen in | Receivables, Party Ledger, Cloth Stock, Sales by Type, Buyer, Quality, "Sales This Month" card |

If the Dispatch Gatepass is switched off, the goods leave stock at once.

Only your own cloth can be sold here. A client's cloth uses [Job Work Delivery](8-job-work.md).

### Credit check

StockFlow looks at three things before it lets you sell on credit.

1. A credit limit of 0 means **cash only**.
2. The balance after this sale must stay within the limit.
3. Bills that are overdue for too long (the setting starts at 60 days) also count against the buyer.

The party's setting decides what happens: **Warn** asks you to confirm, and **Block** stops the sale. A person with the right to override gives a
reason. For anybody else the sale waits as an [approval request](record-statuses.md).

## Dispatch Gatepass

| | |
| --- | --- |
| Problem | The guard must know what may leave, and the office must know what has left. |
| Input | One or more sales or deliveries, quantities, vehicle number, driver |
| Save writes | `stock_movement`: − sold awaiting dispatch |
| Next | The guard's **Left** tick; a Sales Return becomes possible |
| Edit or cancel | A cancel puts the goods back to "awaiting dispatch". While the gatepass stands, the sale cannot be changed. |
| Seen in | Gatepass Register, Daily Dispatch Register, "Awaiting Dispatch" and "Pending Exits" cards |

One sale can leave in several trips. The **Left** tick records the time at the gate. It writes no book, and only the Owner can cancel it.

There is no gatepass for goods that come in. The Dispatch Gatepass is the only one.

## Sales Return

| | |
| --- | --- |
| Problem | The buyer sent cloth back, and must not pay for it. |
| Input | One invoice, the lines and quantities that came back, a reason |
| Save writes | `stock_movement`: + cloth. `ledger_line`: credit, set against the invoice's bill. What is left over becomes an advance, or is refunded (`cash_line` out). |
| Edit or cancel | The cloth leaves again and the buyer owes again. Blocked if the cloth has been used since. |
| Seen in | Receivables, Cloth Stock; the return is taken off the month's sales |

Only goods that have left the gate can come back. If they have not left, cancel or edit the invoice instead.

## Other Sales and waste

- [Other Sales](../../sales/7-6-other-sales.md) sells fents, yarn or waste. It writes the same books as an invoice.
- [Waste Disposal](../../inventory/6-5-waste-stock-and-waste-disposal.md) empties waste stock in five ways: sell (which makes an Other Sale), reuse as bana yarn, give
  away, write off, or return to the client.

Screens: [Sales Invoice](../../sales/7-1-sales-invoice.md), [Dispatch Gatepass](../../sales/7-2-dispatch-gatepass.md),
[Gatepass Register](../../sales/7-3-gatepass-register.md), [Sales Return](../../sales/7-4-sales-return.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/sales.py`, `waste.py`; `src/stockflow/services/approvals.py`;
  `src/stockflow/domain/settings.py`.
- **Verified** (run): the recorded lines of 44 invoices, 20 gatepasses, 8 returns, 6 other sales and 6 waste disposals.
