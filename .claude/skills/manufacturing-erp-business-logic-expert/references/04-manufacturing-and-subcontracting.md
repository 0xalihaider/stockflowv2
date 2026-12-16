# 04. Manufacturing and subcontracting

Running example: FG-1, BOM per unit: 2 kg RM-A + 1 pc PK-B; one operation on work centre WC-1 (5 min/unit). Rates: RM-A 55/kg, PK-B 10/pc, labour 400/h, overhead 500/machine-hour.

## D.1 Bills of materials

- Header: product, quantity produced by the BOM (e.g. 1 pc or 100 pcs), version/effective dates, type (manufacture / kit / subcontract).
- Lines: component, qty per BOM qty, UoM, scrap/loss %, operation link, issue method (manual / backflush).
- By-products / co-products with quantity (Odoo supports by-products tied to operations) [PROD] M3.
- Consumption control: Odoo "Flexible consumption" = Blocked, Allowed, Allowed with warning [PROD] M3.
- Multi-level: sub-assemblies have their own BOMs; planning explodes levels.
- Rule [REC]: a work order snapshots the BOM version it was released with; later BOM edits do not change open orders unless explicitly re-exploded.

## D.2 Routings, operations, work centres

Routing = ordered operations; each has a work centre, setup and run time per unit, and cost rates. Work centre has capacity (hours/day), efficiency, and cost per hour. Odoo work orders use BOM operation durations and work-centre capacity [PROD] M3; ERPNext uses Job Cards per operation and Workstations, and records machine downtime with Downtime Entry [PROD] M16.

## D.3 Production order lifecycle (generic) [PAT]

`Draft → Released/Confirmed (materials reserved) → In progress (issues, time) → Partially completed → Completed (all output received) → Closed (costs settled, variances posted)`; Cancel only before any posting.

D365 example: Created → Estimated (consumption estimated, receipts created, price calculated) → Scheduled → Released → Prepared/Picked → Started (consumption reported; picking list, route card journals) → Reported as finished (FG to stock; WIP to FG via ledger journal) → Ended (actual cost calculated, further cost postings blocked) [PROD] M18.

## D.4 Material planning

Net requirement = gross requirement (BOM × planned qty) − projected available (EF-03) + safety stock; then lot-size and lead-time offset [PAT]. ERPNext's projected qty adds planned (work orders not yet produced) and subtracts reserved-for-production [PROD] M10.

## D.5 Material issue and consumption

- **Manual issue**: Store → WIP transfer against the order (ERPNext "Material Transfer for Manufacture") [PROD] M9; consumption recorded when output is reported or by separate consumption entries (ERPNext "Material Consumption for Manufacture") [PROD] M9.
- **Backflush**: on output, consume BOM qty × output automatically; correct exceptions by additional issue/return.
- **Return of unused material**: WIP → store, reduces consumption.
- Excess consumption → variance (EF-08) and requires reason/approval [POL]; shortage of issue → order cannot complete unless partial.

## D.6 WIP

WIP account accumulates: materials issued + labour + absorbed overhead − scrap credit − FG received. At closure, any remaining WIP balance is a **variance** (posted to variance accounts) or remains as genuine WIP for unfinished units [PAT]. Example (one order, 100 planned): issue 215 kg, return 5 kg → 210 kg × 55 = 11,550 + PK-B 100 × 10 = 1,000 → materials 12,550; labour 8 h × 400 = 3,200; overhead 8 h × 500 = 4,000; scrap 3 pcs @ 20 = 60 credit; FG 96 pcs received at 19,690 → WIP = 12,550 + 7,200 − 60 − 19,690 = 0.

## D.7 Finished goods receipt, scrap, rejection

- FG receipt: WIP → FG at actual (or standard) cost; lot/serial created.
- **Scrap**: item with its own value into SCRAP warehouse (ERPNext scrap items have their own valuation rate) [PROD] M9.
- **Process loss**: reduces output qty; cost spread over good units (ERPNext) [PROD] M9.
- **Rejected FG**: receive to REJECT/QC-HOLD, not to FG; decide rework (new order consuming the rejected units), sell as seconds (NRV), or scrap. Normal rejection cost stays in good units; abnormal waste is expensed [STD] M24.

## D.8 Partial production and closure

- Partial: post output for the produced qty; the order stays open or the remainder is split into a backorder (Odoo creates MO-001 done and MO-002 open) [PROD] M4.
- Closure checklist [REC]: all output posted, unused material returned, time and overhead posted, WIP for this order cleared to FG/variance, reservations released, status Closed (no further postings; D365 "Ended" blocks further cost postings) [PROD] M18.
- Reversing a completed order: D365 allows status reversal step-by-step, reverting reported-as-finished, picking and time registrations [PROD] M19. Generic rule: reverse FG receipt only if FG qty is still in stock [REC].

## G. Job work and subcontracting

Two directions:

| | You outsource (subcontracting out) | You are the job worker (subcontracting inward / customer-supplied material) |
| --- | --- | --- |
| Material owner | You | Customer |
| Material at third party | Your stock at a subcontractor warehouse | Customer stock in your premises, excluded from your valuation |
| Charge | Supplier bills processing service | You invoice processing charge |
| Product evidence | ERPNext: Subcontracting Order → "Send to Subcontractor" stock entry → Subcontracting Receipt with consumed items and scrap [PROD] M14; Odoo: basic, resupply-on-order, dropship-to-subcontractor [PROD] M5 | ERPNext Subcontracting Inward (streamlined in v16) [PROD] M15; Odoo Consignment owner on stock, not valued [PROD] M6 |

Flow (outsourcing):
1. Send material: MAIN → SUBCON-X (own stock, value unchanged).
2. Receive processed goods: consume supplied material at SUBCON-X (standard or actual), + FG/semi-finished at material cost + processing charge; scrap returned or retained by agreement.
3. Reconcile: sent − consumed (standard) − allowed wastage − returned = balance at subcontractor (shortage → debit note at agreed rate; excess → investigate) [POL].
4. Processing bill: Dr Inventory/WIP / Cr Payable.
5. Partial completion: multiple receipts against one order; open material balance stays at SUBCON-X.
Legal example: under Indian GST, inputs sent to a job worker must return within 1 year and capital goods within 3 years, with a challan; goods remain the principal's [STD-local] M28.

Inward job work: receive customer material to CUSTOMER-OWNED location with owner = customer and no value; produce; deliver; invoice only processing; reconcile material per customer with allowance.
