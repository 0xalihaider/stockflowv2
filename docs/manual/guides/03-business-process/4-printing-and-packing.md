# 4. Printing and packing

Grey cloth can be sold as it is, or it can be printed, packed, or both. The work is done by an outside **processor** or in your own factory.

```mermaid
flowchart LR
    G["Grey cloth"] -- "Send for Processing" --> P["At processor"]
    P -- "good" --> PL["Printed lot (PL-)"]
    P -- "good, packed" --> PK["Packed lot (PK-)"]
    P -- "not processed" --> G
    P -- "short pieces" --> F["Fents"]
    P -- "lost" --> L["Processing loss<br/>(no stock)"]
    PL -- "Send for Processing" --> P
    G -- "In-house Packing" --> PK
    PL -- "In-house Packing" --> PK
    PK -- "Unpack" --> G
    PK -- "Unpack" --> PL
```

## Send for Processing

| | |
| --- | --- |
| Problem | Our cloth is in somebody else's building. How much, since when, and what will it cost? |
| Input | Processor, process type, thans or printed lots, rate, expected return date |
| Save writes | `stock_movement`: − grey cloth or − printed, + at processor. No money yet; an expected bill is shown. |
| Next | Receive from Processing |
| Edit or cancel | Blocked once something has been received |
| Seen in | Stock at Processors, Cloth at Processors (aged), "At Processor Too Long" card |

StockFlow warns when the processor still holds old cloth. The limit starts at 15 days.

## Receive from Processing

| | |
| --- | --- |
| Problem | What came back, what is missing, and what do we owe? |
| Input | The issue; metres or packs that are good, rejected, returned unprocessed and fents; whether the issue is finished |
| Save writes | `stock_movement`: − at processor; + printed or + packed; + grey cloth for returned cloth; + fents. A bill: `bill` (payable) and `ledger_line` (credit). |
| Children | A claim for too much loss makes a Debit Note. |
| Next | Sale, a second process, In-house Packing |
| Edit or cancel | Blocked once the new lots are used, or the bill is paid |
| Seen in | Cloth Stock, Payables, Issue vs Receipt, Loss % by Processor and Design, Processing Cost per Meter |

> Processing loss = sent − good − rejected − returned − fents

Example (DEMO DATA): 1,000 metres sent; 950 good, 20 rejected, 10 returned, 8 fents. Loss = 1,000 − 950 − 20 − 10 − 8 = **12 metres**, or 1.2 %.

- The loss is known only when the issue is **closed**. Until then the rest is still at the processor.
- Rejected cloth is kept as a printed lot of a lower grade, with its own number.
- Processing loss is a figure in the report. It does not go into Waste Stock.
- Receiving clearly more than was sent (above the allowance, which starts at 3 %) needs the Owner's approval.
- The bill is made once for the whole issue when it closes, or at every receipt. This is a setting.

## In-house Packing

| | |
| --- | --- |
| Problem | Our own packers turn metres into packs. What did we get, and what do they earn? |
| Input | Grey thans or printed lots, a packing size, the number of packs, fents, packers |
| Save writes | `stock_movement`: − grey cloth or − printed; + packed; + fents. `worker_line`: earned, for contract packers. |
| Next | Sale |
| Edit or cancel | Blocked once the packed lot is used |
| Seen in | Cloth Stock, Contract Earnings, Printed / Packed Cost |

## Unpack or re-process

[Unpack / Re-process](../../processing/5-4-unpack-re-process.md) takes packs from stock and puts the cloth back as grey thans or a printed lot, or
packs it again in another size. It writes − packed and + the new stage.

## Tracing back

Each lot remembers its sources. Open a packed lot, then use the links in the Detail View to go back to the thans, the beam, the yarn lot and
the supplier.

Screens: [Send for Processing](../../processing/5-1-send-for-processing.md),
[Receive from Processing](../../processing/5-2-receive-from-processing.md),
[In-house Packing](../../processing/5-3-in-house-packing.md),
[Stock at Processors](../../processing/5-5-stock-at-processors-and-reconciliation.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/processing.py`, `receipt.py`, `packing.py`, `unpack.py`,
  `processor_stock.py`; the limits in `src/stockflow/domain/settings.py`.
- **Verified** (run): the recorded lines of 27 issues, 24 receipts, 11 packings and 4 unpackings;
  `test_p13_04_the_trace_links_from_the_packed_piece_back_to_the_purchase` in `tests/test_golden.py`.
