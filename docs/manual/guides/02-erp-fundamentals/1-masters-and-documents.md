# Masters and documents

## Masters: the things you work with

A **master** is a list of things that stay the same for a long time. You enter each thing once, then choose it from a
drop-down list everywhere.

| Master | Holds | Used by |
| --- | --- | --- |
| [Parties](../../masters/10-1-parties.md) | Suppliers, buyers, sizing units, printers, packers, job work clients and others | Every purchase, sale and bill |
| [Quality Master](../../masters/10-2-quality-master.md) | The recipe of a cloth: counts, ends, picks, width | Sizing, beams, doffing, sales |
| [Looms](../../masters/10-3-looms.md) | Loom number, type, width, speed, weavers per shift | Beam loading, production, doffing |
| [Process types and designs](../../masters/10-4-process-types-and-designs.md) | Kinds of printing and packing, prints, packing sizes | Processing |
| [Expense heads](../../masters/10-5-expense-heads.md) | Names for costs, such as Electricity | Expenses, bills, cost sheet |
| [Cash and bank accounts](../../masters/10-6-cash-and-bank-accounts.md) | Where your money is kept | Payments, receipts, expenses |
| [Lists](../../masters/10-7-lists.md) | Shifts, grades, stop reasons, yarn types, units, waste types, jobs | Drop-down lists |
| [Employees](../../payroll/9-1-employees.md) | Workers and how they are paid | Attendance, earnings, pay |
| [Contract Rate Card](../../payroll/9-2-contract-rate-card.md) | Pay per metre, piece or beam, with start dates | Contract earnings |

**One party can have several roles.** A company that sells you yarn and buys your cloth is one party with the roles
Supplier and Buyer. It then has one ledger and one balance.

### Masters are deactivated, not deleted

When you stop using a master, press **Deactivate**. It disappears from the drop-down lists, and old entries still show its
name. You can activate it again. StockFlow refuses in some cases:

- a cloth quality that still has stock ("this quality still has stock");
- a worker whose balance is not zero ("do the Final Settlement first");
- the last active item of a list.

## Documents: the events

A **document** records one event on one date. Each has a number, a date, usually a party or a worker, often lines, and a
status.

| Event | Document | Number looks like |
| --- | --- | --- |
| Yarn arrived | Bora Entry | BE-0001 |
| A than was cut from the loom | Doffing | TH-0001 |
| Cloth was sold | Sales Invoice | SA-0001 |
| Money was paid | Payment | PAY-0001 |

The prefix tells you the kind of document. The number is given when you save. If the Owner has set a **PC code**, it is part
of the number (for example `BE-A-0045`), so two PCs that are offline cannot use the same number. The Owner sets the prefixes
in [Settings](../../admin/12-8-settings.md).

!!! note "The prefix PI is used twice"
    Send for Processing and Payment Invoices both start with `PI-` by default. They are separate series, so read the title of
    the screen as well as the number.

Some documents create further records with their own numbers. A Bora Entry creates **yarn lots**, a Sizing Output creates
**beams**, and Receive from Processing creates **printed** or **packed lots**. These numbers let you trace a piece of cloth
back to its yarn.

## Own and client

If [Job Work Orders](../../operations/4-10-job-work-orders.md) are switched on, every quantity also has an **owner**:

- **Own**: it belongs to your factory.
- **Client**: it belongs to a job work client, and you only weave it. It is counted separately. It is never part of your
  stock value, and you cannot sell it.

## Source and verification

- **Verified** (source read): `src/stockflow/services/masters.py`, `party_service.py`, `number_series.py`,
  `payment_auth.py` (`_next_no`), `src/stockflow/domain/settings.py` (prefixes),
  `src/stockflow/infrastructure/db/migrations/0055_opening_stock.sql` (views `yarn_lot`, `beam`, `than`,
  `processed_lot`).
