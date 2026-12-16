# 02. Inventory management

Running example: item RM-A (raw material, base unit kg), FG-1 (finished good, unit pcs), PK-B (packing, pcs). Warehouses: MAIN, WIP, FG, QC-HOLD, REJECT, SCRAP.

## B.1 Items and categories

Item master [PAT]: code, name, category, base UoM, purchase/sales UoM + factors, tracking (none / lot / serial), valuation method, default accounts (via category), reorder level/qty, shelf life, active flag. Category groups items for accounts, reports and defaults. Changing tracking or valuation method after stock exists is blocked in many ERPs (ERPNext: valuation method cannot change once transactions exist) [PROD] M11.

## B.2 Warehouses and locations

Hierarchy: company → site → warehouse → location/bin. Each warehouse maps to an inventory account under perpetual inventory (ERPNext posts per warehouse account) [PROD] M8. Use special warehouses for states, not flags: QC-HOLD, REJECT, SCRAP, WIP, TRANSIT, SUBCONTRACTOR, CUSTOMER-OWNED [REC]. Odoo represents every move as source location → destination location including virtual partner/production/loss locations [PROD].

## B.3 Movements (each one is a posted document)

| Movement | From → To | Qty | Value (perpetual) | Notes |
| --- | --- | --- | --- | --- |
| Opening stock | Opening (virtual) → warehouse | + | Dr Inventory / Cr Opening balance equity (temporary) | One dated document; lot/serial and rate per line [REC] |
| Goods receipt (GRN) | Supplier → warehouse | + | Dr Inventory / Cr GRNI | Lot/serial captured here |
| Material issue | Warehouse → cost centre/production | − | Dr Expense or WIP / Cr Inventory | SAP 201 = GI to cost centre [PROD] M17 |
| Transfer | Warehouse A → B | − A, + B | Value moves at current cost; GL only if accounts differ | Two-step transfer via TRANSIT when goods travel [REC] |
| Adjustment | Warehouse ↔ inventory-loss | ± | Dr/Cr Stock adjustment | Needs reason and approval [REC] |
| Reservation | — | none on hand; reserved + | none | ERPNext reserved qty rises on SO submit [PROD] M10 |
| Return to supplier | Warehouse → supplier | − | reverses at original receipt cost [REC] | References GRN |
| Customer return | Customer → QC-HOLD | + | Dr Inventory / Cr COGS at original cost | References delivery/invoice |
| Damaged / rejected | Warehouse → REJECT/QC-HOLD | ±; available − | value unchanged until write-down | Write-down to NRV [STD] M24 |

## B.4 Lots and serials

- Lot: many units share an id; good for recalls and expiry [PROD] M1. Serial: one id per unit [PROD] M1.
- Rules [REC]: the lot/serial is part of the stock key; issues must name the lot (or FIFO/FEFO auto-pick); a serial can have quantity 1 in at most one location; traceability report = forward (lot → where used/sold) and backward (FG lot → component lots).

## B.5 Valuation [STD] M24

- Cost = purchase cost + conversion cost + other costs to bring to present location and condition; excludes abnormal waste, admin overhead, selling costs.
- Cost formulas: FIFO or weighted average (consistently for similar items); specific identification for non-interchangeable items. Standard cost is allowed when results approximate cost. ERPNext offers FIFO (default), Moving Average, LIFO, Standard Cost [PROD] M11 — note LIFO is not permitted under IAS 2 (it is not listed among permitted formulas) [STD].
- Lower of cost and NRV at reporting date.
- Example (EF-05/06): 100 kg @ 50 + 500 kg @ 56. Moving average = 55.00; issuing 350 kg costs 19,250, leaving 250 kg = 13,750. FIFO issue costs 19,000, leaving 250 kg @ 56 = 14,000.

## B.6 Negative stock policy

Options [POL]: (1) block always [REC default]; (2) allow per item with a warning and later valuation correction; (3) allow globally. ERPNext allows enabling per item; from v15 it does not apply to serial/batch items, and batch-level negative stock can produce wrong valuation rates [PROD] M11. Risks: COGS at wrong rate, back-dated corrections cascade, fraud cover. If allowed, run a daily "negative balances" report and repost valuation after the late receipt.

## B.7 Physical counting and reconciliation

1. Freeze or cut off: record the count timestamp; movements after it are excluded.
2. Count by location/lot (blind count recommended [REC]).
3. Compare counted vs book at the cut-off.
4. Post one adjustment document per count: difference qty × current valuation rate to the stock-adjustment account (ERPNext Stock Reconciliation sets counted qty and rate and posts the difference) [PROD] M8.
5. Investigate above-tolerance differences before posting [POL].
Example: book 255 kg, counted 250 kg → −5 kg × 55 = Dr Inventory adjustment 275 / Cr Inventory 275.
