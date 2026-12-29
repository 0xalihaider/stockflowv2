# 8. Job work

In **job work** (also called conversion) a client brings the yarn, you weave it, and the client pays for the weaving. The yarn, the beams, the cloth and the waste
stay the client's property.

```mermaid
flowchart LR
    O["Job Work Order"] --> Y["Client yarn<br/>Bora Entry"]
    Y --> Z["Sizing"] --> W["Weaving and doffing"]
    W --> D["Job Work Delivery<br/>and conversion bill"]
    D --> G["Dispatch Gatepass"]
    Y -- "unused yarn" --> R["Client Yarn Return"]
    D -.-> M["Client owes us"]
```

The steps are the same as for own yarn. These are the differences.

| Step | Own | Client |
| --- | --- | --- |
| Bora Entry | Rate, bill, ledger line | No rate, no bill |
| Stock | Counted in stock value | Counted separately, never in stock value |
| Sizing Input | One owner per entry | The same: own and client yarn are not mixed |
| Selling | Sales Invoice | Not possible. Use Job Work Delivery. |
| Processing | Always | Only if the order allows it |
| Waste | Sell, reuse, give away, write off | Return to the client, or write off |
| Weavers | Earn as usual | Earn as usual |

## Job Work Order

| | |
| --- | --- |
| Problem | What did we promise: quality, metres, rate and allowed wastage? |
| Input | Client, quality, metres, rate and its basis, whether processing is allowed |
| Save writes | Nothing in the books |
| Next | The order can be chosen in the later entries. |
| Edit or cancel | Can be edited while in use, but the client and quality are then fixed |
| Seen in | Job Work Orders, Job Work Reconciliation |

Closing an order is refused while you still hold the client's yarn or cloth. A closed order takes no new entries.

## Job Work Delivery and Conversion Bill

| | |
| --- | --- |
| Problem | The cloth goes back, and the client pays for the work. |
| Input | The order, the thans or lots, the rate, extra processing charges |
| Save writes | `stock_movement`: − client cloth, + sold awaiting dispatch. `bill` (receivable) and `ledger_line` (debit). |
| Next | Dispatch Gatepass, Receive Payment |
| Edit or cancel | As for a Sales Invoice |
| Seen in | Receivables, Party Ledger, Job Work Reconciliation |

The rate is per metre, or per pick. A **pick** is one weft thread.

> Conversion charge per metre = picks per inch × rate per pick

Example (DEMO DATA): 68 picks at Rs 0.30 is 68 × 0.30 = **Rs 20.40** per metre. For 1,000 metres the charge is Rs 20,400.

## Client Yarn Return

Yarn that was not used goes back with this entry (in the Job Work Orders screen). It writes `stock_movement`: − store. No money changes.

## The reconciliation

The Job Work Reconciliation compares what came in with what went out: yarn received = yarn in delivered cloth + yarn returned + waste + yarn and cloth still here. Use it before you close an
order.

Screens: [Job Work Orders](../../operations/4-10-job-work-orders.md),
[Job Work Delivery and Conversion Bill](../../sales/7-5-job-work-delivery-and-conversion-bill.md),
[Wastage reports](../../reports/11-3-wastage.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/weaving.py` (`job_order`), `sales.py`, `client_return.py`, `waste.py`, `queries.py`.
- **Verified** (run): `tests/test_job_work_v3.py`; the recorded lines of 34 orders, 13 deliveries and 2 yarn returns. Orders wrote nothing in the books.
