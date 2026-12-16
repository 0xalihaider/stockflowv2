# 09. Reports and KPIs

All reports read **posted** data only, with a clear "as of" date and filters. [PAT]

| Report | Purpose | Data | Calculation | Decision |
| --- | --- | --- | --- | --- |
| Stock balance | What we have | stock_ledger | EF-01 by item/location/lot/owner | Purchasing, sales promises |
| Stock ledger (item card) | Audit every movement | stock_ledger + source docs | Running qty and value | Investigations, audits |
| Stock valuation | Inventory value | ledger layers/averages | EF-07; reconcile to GL | Balance sheet, NRV |
| Aging / slow-moving | Dead stock | last movement dates | days since last issue | Clearance, write-down |
| Reorder / shortage | What to buy/make | projected, ROP | EF-03, EF-04 | Requisitions |
| Purchase register / open POs | Spend and commitments | PO, GRN, bills | Σ by supplier/item; open qty | Supplier choice, cash plan |
| GRNI aging | Received not billed | GRN vs bills | unmatched value by age | Chase bills, accruals |
| Supplier performance | Reliability | PO vs GRN dates/qty, returns | on-time %, fill rate, rejection % | Supplier selection |
| Sales register / backlog | Revenue and open orders | SO, DN, invoices | Σ by customer/item; open qty | Production priority |
| Customer balances / aging | Collections | invoices, receipts, allocations | EF-17, EF-19, buckets, DSO EF-20 | Credit holds, follow-up |
| Supplier balances / aging | Payments due | bills, payments | EF-18 | Payment runs |
| Production report | Output | MO, FG receipts | Σ good, reject, yield EF-09 | Planning, capacity |
| WIP report | Value in process | WIP ledger by order | issued + labour + OH − received | Close checks, stuck orders |
| Material consumption variance | Usage control | BOM std vs actual | EF-08 by order/item | BOM correction, discipline |
| Wastage / scrap | Loss control | scrap/reject receipts | EF-11 by work centre | Process improvement |
| Manufacturing efficiency / OEE | Machine and labour use | time, output, downtime | OEE = A × P × Q (M27); Odoo OEE report [PROD] M7 | Maintenance, staffing |
| Cost per unit / order costing | Margin basis | WIP closures | EF-12, EF-13 | Pricing |
| Profitability (item, customer, order) | What earns | invoices, COGS | EF-15 by dimension | Mix, pricing |
| P&L, balance sheet, trial balance | Financial position | GL | Σ by account type | Management, statutory |
| Reconciliation pack | Integrity | stock ledger vs GL, AR/AP vs control, balance cache vs ledger | differences = 0 | Period close |
