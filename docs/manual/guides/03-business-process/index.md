# Business Process

This section follows one factory from its first setup to the monthly report. For every step it says why the step exists, where
its figures come from, what **Save** writes, and what happens when you change it later.

| Page | Stage |
| --- | --- |
| [1. Setup and opening](1-setup-and-opening.md) | Masters, opening stock, opening balances |
| [2. Yarn and sizing](2-yarn-and-sizing.md) | Buying yarn, sizing, receiving beams |
| [3. Weaving](3-weaving.md) | Beam loading, daily production, doffing, beam finished |
| [4. Printing and packing](4-printing-and-packing.md) | Outside processors and in-house packing |
| [5. Sales and dispatch](5-sales-and-dispatch.md) | Invoice, gatepass, return, other sales |
| [6. Money](6-money.md) | Bills, payments, cheques, expenses |
| [7. Workers and pay](7-workers-and-pay.md) | Earnings, advances, pay sheets, settlement |
| [8. Job work](8-job-work.md) | Weaving a client's yarn |
| [9. Month end](9-month-end.md) | Reports, cost sheet, month lock, checks |
| [Record statuses](record-statuses.md) | Every status that a record can have |

## How the modules connect

Solid arrows are goods. Dotted arrows are money and information.

```mermaid
flowchart TD
    MS["Masters<br/>parties, qualities, looms, workers, accounts"]
    OS["Opening Stock"]
    BE["Bora Entry<br/>yarn received"]
    SI["Sizing Input"]
    SO["Sizing Output<br/>beams received"]
    DB["Direct Beam Receipt"]
    BL["Beam Loading"]
    DP["Daily Production"]
    DO["Doffing<br/>grey cloth"]
    PI["Send for Processing"]
    PR["Receive from Processing<br/>printed or packed"]
    IP["In-house Packing"]
    SA["Sales Invoice"]
    GP["Dispatch Gatepass"]
    WS["Waste stock"]
    WD["Waste Disposal"]
    FI["Finance<br/>bills, ledger, cash, cheques"]
    PY["Workers and Payroll<br/>earnings, advances, pay"]
    CS["Month lock and Cost Sheet"]
    RP["Dashboard and Reports"]

    MS -.-> BE
    OS --> BL
    OS --> SA
    BE --> SI --> SO --> BL
    DB --> BL
    BE -- "bana yarn" --> DP
    BL --> DP --> DO
    DO --> PI --> PR
    DO --> IP
    PR --> IP
    DO --> SA
    PR --> SA
    IP --> SA
    SA --> GP
    SO --> WS
    BL -- "Beam Finished" --> WS
    WS --> WD
    BE -. "bill" .-> FI
    SO -. "bill" .-> FI
    DB -. "bill" .-> FI
    PR -. "bill" .-> FI
    SA -. "invoice" .-> FI
    WD -. "sale" .-> FI
    DO -. "weaver earns" .-> PY
    IP -. "packer earns" .-> PY
    PY -. "wages paid" .-> FI
    FI -.-> CS
    PY -.-> CS
    DO -.-> CS
    CS -.-> RP
    FI -.-> RP
```

## The short version

1. **Yarn** is bought. Tana (warp) goes to a sizing unit. Bana (weft) stays in the store.
2. The **sizing unit** returns beams. Each beam holds the warp for one long cloth.
3. A beam is **loaded** on a loom. The weavers' **production** is recorded for each shift.
4. Finished cloth is cut off and weighed: **doffing**. Each piece is a **than**. The weavers earn at this moment.
5. The grey cloth is **sold** as it is, or sent for **printing** and **packing** first.
6. The invoice makes the buyer's bill. The **gatepass** lets the goods leave.
7. Suppliers and workers are **paid**. Buyers pay us.
8. The month is checked and **locked**, and the cost of one metre is known.

## What must exist first

If a drop-down list is empty, this table usually tells you why.

| To do this | You first need |
| --- | --- |
| Sign in | A server, and a user that the Owner made |
| Bora Entry (own yarn) | A party with the role Supplier; a yarn rate |
| Bora Entry (client yarn) | A Job Work Client, and an open Job Work Order if you use orders |
| Yarn Purchase Return | A Bora Entry with yarn still in the store |
| Sizing Input | A Sizing Unit party; a quality; tana yarn in the store |
| Sizing Output | An open Sizing Input |
| Direct Beam Receipt | A Supplier, Sizing Unit or Job Work Client; a quality |
| Beam Loading | A beam with status Ready; a loom with room that is not in Repair; weavers if you want earnings |
| Daily Production | A beam on the loom; bana yarn in the store |
| Doffing | A beam on the loom; a grade; weavers and a rate card for earnings |
| Beam Finished | A loaded beam whose cloth has all been doffed |
| Send for Processing | A Printer, Packer or Other Processor; a process type; cloth in stock |
| Receive from Processing | An open Send for Processing entry; a design for printing or a packing size for packing |
| In-house Packing | Grey or printed cloth; a packing size; a packer with a rate for piece earnings |
| Sales Invoice | A Buyer; own cloth in stock; a credit limit above 0 if the sale is on credit |
| Dispatch Gatepass | A sale or delivery that awaits dispatch; a vehicle number |
| Sales Return | An invoice whose goods have left |
| Job Work Delivery | A Job Work Order and the client's cloth in stock |
| Make Payment, Receive Payment | The party; a cash or bank account |
| Expense | An expense head; an account, or a party if it is on credit |
| Contract earnings | An employee with pay type Contract; a rate for the job, valid on that date |
| Salary Sheet | Employees with pay type Salary; attendance if you use the register |
| Pay Worker | A worker and an account |
| Monthly Cost Sheet | Expenses, earnings and doffing of that month |
| Month Lock | A month that has ended |

## How to read the stage pages

Each step has the same table.

| Row | Meaning |
| --- | --- |
| Problem | The question in the factory that this entry answers |
| Input | What you type, and which earlier entry it is taken from |
| Save writes | The books and tables that change |
| Next | What becomes possible afterwards |
| Edit or cancel | What happens to the books, and what can block it |
| Seen in | Balances and reports that change |

These things are true for **every** step and are not repeated: the entry itself is a row in the table `document`, the save adds a row to
`audit_log` and one to the upload queue `outbox`, and nothing can be dated in a locked month.

The figures are **DEMO DATA**. To type a complete example yourself, use [Training](../training/index.md).

## Source and verification

- **Verified** (source read): `src/stockflow/services/ops/` (all document types), `src/stockflow/services/masters.py`.
- **Verified** (run, 29-12-2026): 370 automated tests on temporary databases, among them `tests/test_golden.py`, which goes
  from yarn purchase to payment. While they ran, the book lines written by each save were recorded. The "Save writes" rows agree
  with that record.
- **Not verified**: the same steps against a real server.
