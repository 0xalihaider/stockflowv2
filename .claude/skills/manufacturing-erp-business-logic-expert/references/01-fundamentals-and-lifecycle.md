# 01. ERP fundamentals, document lifecycle, glossary

Tags: [STD] standard, [PAT] common pattern, [PROD] product-specific (cited), [POL] policy, [REC] recommendation. Sources Mx in `10-sources-and-validation.md`.

## A. ERP fundamentals

### A.1 What an ERP is

An ERP is one system of record in which operational documents (purchase, stock, production, sales) and financial books share the same master data and post into common ledgers, so that "what happened physically" and "what it is worth" are recorded once and agree. [PAT]

### A.2 Modules and dependencies

```
            Masters (items, UoM, parties, warehouses, accounts, BOMs, work centres, tax, price lists)
                 │
 Procurement ──► Inventory ◄── Manufacturing ──► Inventory ──► Sales
      │             │               │                │           │
      └──► Accounts Payable    Stock ledger + GL     WIP       Accounts Receivable
                         \          │                 │          /
                          └──────► General Ledger ◄──┴─────────┘ ──► Reports (P&L, BS, stock, KPIs)
```

Dependencies: procurement and sales consume inventory availability; manufacturing consumes BOMs, routings and stock; all operational modules post to stock ledger and GL; reports read only posted data. [PAT]

### A.3 Master data vs transactional data

| | Master data | Transactional data |
| --- | --- | --- |
| Examples | Item, UoM conversions, warehouse, party, price list, account, BOM, routing, work centre, tax rule | PO, GRN, stock entry, work order, invoice, payment, journal |
| Changes | Rare; versioned/effective-dated for anything that affects valuation or pricing [REC] | Created daily; immutable once posted |
| Deletion | Deactivate, never delete if referenced [PAT] | Never delete posted; cancel/reverse |

Transactions copy the master values they depend on (rate, UoM factor, account) at posting time, so a later master change does not rewrite history. [REC]

### A.4 Documents, vouchers, transactions and ledgers

- **Document**: a business record with header + lines (purchase order, delivery note).
- **Voucher**: a document that posts value (invoice, payment, journal). Many ERPs use "voucher type + voucher no." as the source key of ledger rows (ERPNext stock ledger and GL entries carry voucher type/no.) [PROD] M8.
- **Ledger**: append-only rows produced by posting: stock ledger (qty, value, balance after), general ledger (account, debit, credit), party/payment ledger.
- **Transaction**: one atomic database unit that writes the document state change and all its ledger rows.
- **Movement type**: SAP classifies every goods movement with a three-digit key that controls quantity/value updates and accounts (e.g. 101 GR for PO, 201 GI to cost centre) [PROD] M17.

## H. Document lifecycle

### H.1 States

| State | Meaning | Stock | Accounts | Reports | Outstanding |
| --- | --- | --- | --- | --- | --- |
| Draft | Editable, not committed | No | No | Excluded (or "pending" lists) | No |
| Submitted / Confirmed | Locked for edit; may await approval; orders create commitments | Orders: reservations/expected qty only [PAT] | No | Open-order reports | Orders: open qty |
| Approved | Passed approval workflow; ready to post | As submitted | No | As submitted | — |
| Posted | Effects written to ledgers | **Yes** | **Yes** | **Yes** | **Yes** (invoices, payments) |
| Cancelled | Posted document neutralised by reversing rows (or never posted) | Reversed | Reversed | Shown as cancelled; net zero | Removed |
| Reversed | A separate reversing document dated in an open period references the original | Reversed by new doc | Reversed by new doc | Both visible | Adjusted |
| Returned | Partly/fully returned via a return document referencing the original | Return doc moves stock back | Credit/debit note | Net of returns | Reduced |
| Closed / Completed | No more lines can be fulfilled; remaining open qty released | Releases reservations | — | Excluded from open lists | Open qty → 0 |

Product evidence: Frappe/ERPNext uses docstatus 0 Draft, 1 Submitted (posted, locked), 2 Cancelled (reversed, read-only); a correction is a new **amended** document linked by `amended_from` [PROD] M12. Linked children (delivery, invoice) must be cancelled before the parent order [PROD] M13. Dynamics 365 production orders move Created → Estimated → Scheduled → Released → Started → Reported as finished → Ended, and status can be reversed one step at a time with defined clean-up [PROD] M18, M19.

### H.2 Rules [REC]

- Only the transition into Posted writes ledgers; only Cancel/Reverse/Return writes reversing ledgers.
- Cancel is allowed only if no posted child depends on the document (or children are cancelled first).
- **Cancel vs reverse**: cancel (same document, reversal rows with the original posting date) is fine while the period is open; after period close, post a **reversing document** in the current open period.
- Approval is a gate, not an effect: approval never posts by itself unless "approve = post" is the configured policy [POL].
- Every transition is audit-logged (who, when, from, to, reason).

## Glossary

| Term | Meaning |
| --- | --- |
| UoM / conversion factor | Unit of measure; factor to the item's stock (base) unit stored on the item |
| Warehouse / location / bin | Physical or logical place holding stock; virtual locations (supplier, customer, production, scrap, inventory loss) make every move "from → to" (Odoo models it this way) [PROD] |
| Lot / batch | Group of units with shared properties; several units share one lot number (Odoo) [PROD] M1 |
| Serial number | Unique identifier per unit [PROD] M1 |
| On hand / actual | Physical posted quantity |
| Reserved | Quantity promised to an order, not yet issued |
| Available | On hand − reserved − blocked |
| Projected | Actual + incoming (ordered, planned, requested) − outgoing commitments (ERPNext) [PROD] M10 |
| GRN / goods receipt | Document receiving goods into stock |
| GRNI / Stock received but not billed | Liability-clearing account between GRN and supplier bill [PROD] M8 |
| Three-way match | PO price/qty vs receipt qty vs invoice [PROD] M20 |
| BOM | Bill of materials: components and quantities per finished unit; may include operations and by-products [PROD] M3 |
| Routing / operation / work centre | Sequence of steps and the resources doing them |
| Work order / production order / MO | Instruction to produce a quantity of an item using a BOM |
| Backflush | Automatic consumption posted from BOM when output is reported |
| WIP | Work in progress: cost of material/labour/overhead in unfinished production |
| Scrap / process loss | Scrap is a by-product with its own value; process loss reduces output without separate stock (ERPNext) [PROD] M9 |
| Backorder | Remaining quantity split into a new document after partial fulfilment (Odoo MO backorders) [PROD] M4 |
| COGS | Cost of goods sold |
| NRV | Net realisable value: estimated selling price less costs to complete and sell [STD] M24 |
| AP / AR | Accounts payable (owed to suppliers) / receivable (owed by customers) |
| Allocation | Linking a payment amount to specific invoices |
| Advance | Payment received/made before an invoice; liability/asset until allocated |
| Cost centre | Analytic dimension for expenses and costs |
| Period close / lock | Date before which postings are blocked |
| Idempotency key | Client-generated unique id making a repeated request have one effect |
| Subcontracting / job work | Processing done by another party on material supplied by the owner |
