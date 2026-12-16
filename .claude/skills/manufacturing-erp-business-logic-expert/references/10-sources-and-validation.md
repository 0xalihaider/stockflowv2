# 10. Sources, validation and open gaps

Accessed 16–17 Dec 2026. "Read" = fetched and used; "Listed" = found in search, not read.

| ID | Source | Used for | Status |
| --- | --- | --- | --- |
| M1 | Odoo 17, Product tracking (lots/serials) https://www.odoo.com/documentation/17.0/applications/inventory_and_mrp/inventory/product_management/product_tracking.html | Lots vs serials | Read |
| M2 | Odoo 19, Valuation cheat sheet https://www.odoo.com/documentation/19.0/applications/inventory_and_mrp/inventory/inventory_valuation/cheat_sheet.html | Perpetual postings, closing entry | Read |
| M3 | Odoo 17, Bill of materials https://www.odoo.com/documentation/17.0/applications/inventory_and_mrp/manufacturing/basic_setup/bill_configuration.html | BOM, operations, by-products, flexible consumption | Read |
| M4 | Odoo, Manufacturing backorders https://www.odoo.com/documentation/master/applications/inventory_and_mrp/manufacturing/workflows/manufacturing_backorders.html | Partial production | Read |
| M5 | Odoo, Subcontracting https://www.odoo.com/documentation/master/applications/inventory_and_mrp/manufacturing/subcontracting.html | Subcontracting types | Read |
| M6 | Odoo 17, Consignment https://www.odoo.com/documentation/17.0/applications/inventory_and_mrp/inventory/shipping_receiving/daily_operations/owned_stock.html | Owner on stock, not valued | Read |
| M7 | Odoo 17, OEE https://www.odoo.com/documentation/17.0/applications/inventory_and_mrp/manufacturing/reporting/oee.html | OEE in Odoo | Read |
| M8 | ERPNext, How transactions affect the ledger https://docs.frappe.io/erpnext/how-transactions-affect-the-ledger.md | GL/stock postings per document | Read |
| M9 | ERPNext, Stock Entry https://docs.frappe.io/erpnext/stock-entry.md | Entry purposes, scrap, process loss | Read |
| M10 | ERPNext, Projected quantity https://docs.frappe.io/erpnext/projected-quantity.md | Quantity definitions | Read |
| M11 | ERPNext, Stock settings https://docs.frappe.io/erpnext/stock-settings.md | Negative stock, valuation methods, tolerances | Read |
| M12 | Frappe, Docstatus https://docs.frappe.io/framework-git/doctypes/docstatus.md | Draft/Submitted/Cancelled, amend | Read |
| M13 | ERPNext, Edit submitted document https://docs.frappe.io/erpnext/edit-submitted-document.md | Cancel children first | Read |
| M14 | ERPNext, Subcontracting https://docs.frappe.io/erpnext/subcontracting.md | Outsourcing flow | Read |
| M15 | ERPNext, Subcontracting Inward https://docs.frappe.io/erpnext/user/manual/en/subcontracting-inward | Inward job work | Read (partial) |
| M16 | ERPNext, Downtime Entry https://docs.frappe.io/erpnext/downtime-entry.md | Machine downtime | Read |
| M17 | SAP Help, What is a movement type https://help.sap.com/saphelp_erp60_sp/helpdata/en/16/63bd534f22b44ce10000000a174cb4/content.htm | Movement types | Read |
| M18 | Microsoft Learn, D365 production process overview https://learn.microsoft.com/en-us/dynamics365/supply-chain/production-control/production-process-overview | Production order lifecycle, WIP | Read |
| M19 | Microsoft Learn, Reverse production order status https://learn.microsoft.com/en-us/dynamics365/supply-chain/production-control/reverse-production-order-status | Status reversal | Read |
| M20 | Microsoft Learn, Three-way matching https://learn.microsoft.com/en-us/training/modules/accounting-distributions-invoice-validation-dyn365-finance/10-three-way-match | Invoice matching | Read |
| M21 | Microsoft Learn, AX 2012 India gate entry https://learn.microsoft.com/en-us/previous-versions/dynamicsax-2012/appuser-itpro/ind-manage-gate-entry-and-exit-of-goods | Gate documents linked to stock docs | Read |
| M22 | Wikipedia, Reorder point https://en.wikipedia.org/wiki/Reorder_point | ROP formula | Read |
| M23 | Lumen Learning, General rules for debits and credits https://courses.lumenlearning.com/suny-finaccounting/chapter/general-rules-for-debits-and-credits/ | Double entry | Read |
| M24 | AASB 102 / IAS 2 Inventories https://standards.aasb.gov.au/node/619 | Cost, NRV, formulas, abnormal waste, normal capacity | Read |
| M25 | PostgreSQL docs, Transaction isolation https://www.postgresql.org/docs/current/transaction-iso.html and Explicit locking https://www.postgresql.org/docs/current/explicit-locking.html | Isolation, row locks | Listed (standard reference; not re-read) |
| M26 | SQLite, Foreign key support https://www.sqlite.org/foreignkeys.html | FK off by default | Read |
| M27 | Wikipedia, Overall equipment effectiveness https://en.wikipedia.org/wiki/Overall_equipment_effectiveness | OEE | Read |
| M28 | GST Council, Job work flyer https://www.gstcouncil.gov.in/sites/default/files/e-version-gst-flyers/Job_Work.pdf | Job work time limits (India) | Read |

## Validation (16 questions, answered from the skill)

| # | Question | Result | Where |
| --- | --- | --- | --- |
| 1 | What stock and GL rows does a GRN create under perpetual inventory? | Pass | SKILL map; 03 C.1; S1 |
| 2 | Why does a GRN credit GRNI and not AP? | Pass | 01 glossary; 05 F.6 |
| 3 | Bill price differs from PO: where does the difference go? | Pass | 03 C.2 |
| 4 | Can a PO with receipts be cancelled? | Pass (close instead) | S2 |
| 5 | Return to supplier at which rate? | Pass (original receipt cost) | S3 |
| 6 | Production with insufficient material: options? | Pass | S5 |
| 7 | How to account for excess consumption? | Pass | S6; EF-08 |
| 8 | Partial completion and backorders? | Pass (Odoo -001/-002 cited) | S7 |
| 9 | Rejected FG accounting? | Pass (NRV, IAS 2) | S8; 04 D.7 |
| 10 | Invoice and delivery both reducing stock? | Pass (one stock-moving doc) | 03 E.2 |
| 11 | Customer return after full payment? | Pass (credit → advance/refund) | S10 |
| 12 | Allocate one receipt to two invoices? | Pass | S11; 05 F.4 |
| 13 | Prevent duplicate payment on retry? | Pass | S12; 08 I.6 |
| 14 | Cancel posted GRN after period close? | Pass (reversing doc in open period) | 01 H.2; S13 |
| 15 | Physical count posting? | Pass | S14; 02 B.7 |
| 16 | Two users issue last stock concurrently? | Pass | 08 I.5 |
| 17 | Subcontractor material reconciliation? | Pass | 04 G |
| 18 | WIP balance after closure? | Pass (variance or genuine WIP; example clears to 0) | 04 D.6; erp_calc |

Numeric check: `python3 -I scripts/erp_calc.py` → ALL CHECKS PASSED (29 checks + 11 balanced journals).

## Open gaps and limits

- SAP S/4HANA and D365 accounting details (exact account determination) were not researched beyond the cited pages; describe them as patterns, not as exact product behaviour.
- Odoo WIP accounting and manufacturing journal entries were not read (the cheat sheet page did not cover them).
- Tax (GST/VAT/sales tax) logic is out of scope beyond noting tax lines on bills/invoices.
- Multi-currency (exchange gain/loss on payments) not covered in depth.
- Standard costing variance taxonomy (price, usage, efficiency, volume) summarised, not detailed.
- Behavioural evaluation (live prompts) not run.
