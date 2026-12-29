# Training Course

This course teaches StockFlow by doing. You run a small invented weaving factory, **Demo Loom House**, for one month: November 2026. You buy yarn, weave cloth, print and pack it, sell it, pay everybody, and read the results.

All names, numbers and papers are invented **DEMO DATA**. You work in a separate folder, so nothing you do can touch real records.

## The order of the pages

Do the pages in this order. Each page uses the entries of the pages before it.

| Page | You learn |
| --- | --- |
| [1. Start the training copy](01-start.md) | Open an empty program, read the tables of the course, start again |
| [2. Set up the factory](02-setup.md) | Accounts, parties, cloth qualities, workers, rates, looms, designs, expense heads |
| [3. Buy yarn](03-yarn.md) | Bora Entry with a part payment, Yarn Purchase Return |
| [4. Sizing and beams](04-sizing.md) | Sizing Input, Sizing Output, Direct Beam Receipt |
| [5. Weaving](05-weaving.md) | Beam Loading, Daily Production, Doffing, Beam Finished, Loom Status |
| [6. Job work](06-job-work.md) | Weaving a client's yarn for a fee |
| [7. Printing and packing](07-processing.md) | Send and receive cloth, in-house packing, unpacking |
| [8. Selling](08-sales.md) | Sales Invoice, Dispatch Gatepass, Left Gate, Sales Return, Other Sales |
| [9. Correcting stock](09-inventory.md) | Than Tools, Yarn Use Change, Stock Adjustment, Waste Disposal |
| [10. Money](10-money.md) | Receipts, payments, cheques, expenses with a photo, transfer |
| [11. Workers and pay](11-payroll.md) | Attendance, advances, both pay sheets, Pay Worker |
| [12. Mistakes, cash count and results](12-results.md) | Edit, cancel, cash closing, month lock, dashboard, ledgers, reports, Integrity Check |
| [13. The complete demo data](13-dataset.md) | All records and final figures on one page; how to reset |

## The story in one picture

```mermaid
flowchart LR
  A[Buy yarn] --> B[Sizing: yarn becomes beams]
  B --> C[Weaving: beam and bana become cloth]
  C --> D[Printing]
  D --> E[Packing]
  C --> F[Sale]
  E --> F
  F --> G[Gatepass]
  F --> H[Buyer pays]
  A --> I[You pay the supplier]
  C --> J[Weavers earn, then are paid]
```

## Before you start

- You need a PC on which the program can be started **from its source folder**. The installed program always asks for a sign-in to a server. See [what you cannot do without a server](01-start.md#what-you-cannot-do-without-a-server).
- You do not need to know weaving. New words are explained at first use. The [glossary](../glossary/index.md) has all of them.

## Source and verification

- **Verified** by running `tools/docs_demo.py`: every form of the course was filled through the real screen and saved with its own button on an empty throw-away database. The tables were written from that run.
- Order of work: `docs/prd/StockFlow-PRD-v3.md`, Part 15 (golden scenario), with other names, quantities and rates.
- `src/stockflow/app.py`, `dev_session`: the start without a server works only from source.
