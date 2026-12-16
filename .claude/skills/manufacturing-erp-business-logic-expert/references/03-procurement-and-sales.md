# 03. Procurement and sales

## C. Procurement

### C.1 Flow and effects

| Step | Document | Stock | Accounts | Open balances |
| --- | --- | --- | --- | --- |
| Need | Purchase requisition / material request | — | — | Requested qty (ERPNext "Requested Qty" in projected) [PROD] M10 |
| Order | Purchase order (approved) | Ordered qty ↑ (projected) | — (commitment only) | PO open qty |
| Receive | GRN / purchase receipt (per line, partial allowed) | + on hand at PO rate | Dr Inventory / Cr GRNI [PROD] M8 | PO open qty ↓; GRNI ↑ |
| Bill | Purchase invoice matched to PO + GRN (three-way) [PROD] M20 | — | Dr GRNI (+ input tax) / Cr Payable [PROD] M8 | AP ↑; GRNI ↓ |
| Pay | Payment allocated to bills | — | Dr Payable / Cr Bank | AP ↓ |
| Return | Debit note + return delivery | − at original receipt cost | Dr Payable (or GRNI if not billed) / Cr Inventory | AP ↓ |

### C.2 Rules

- Receipt qty ≤ PO open qty × (1 + over-receipt tolerance); ERPNext default tolerance 0 %, role can exceed [PROD] M11.
- Invoice qty ≤ received qty (three-way); price within tolerance of PO price [PROD] M20; else hold for approval [POL].
- **Purchase price variance** (bill rate ≠ receipt rate): if goods still in stock, adjust inventory value (moving average) or post to a price-difference account (standard cost) [PAT]. Example: GRN 500 kg @ 56 = 28,000; bill @ 57 = 28,500 → Dr GRNI 28,000, Dr Price difference (or Inventory) 500, Cr AP 28,500.
- Supplier payments: allocate to bills (FIFO by due date default [REC]); unallocated = supplier advance (asset).
- **Cancellation**: a PO with receipts cannot be cancelled outright; close the remaining open qty ("short close") instead [REC]. Cancelling a GRN requires: no bill posted against it (or cancel bill first), and enough stock remaining in that lot/location to reverse (otherwise block). ERPNext requires cancelling linked documents first [PROD] M13.
- **Partial deliveries** stay as one PO with multiple GRNs; each GRN line references the PO line.

## E. Sales and dispatch

### E.1 Flow and effects

| Step | Document | Stock | Accounts | Open balances |
| --- | --- | --- | --- | --- |
| Offer | Quotation | — | — | — |
| Order | Sales order (credit check) | Reserved ↑ [PROD] M10 | — | SO open qty |
| Pick/pack/dispatch | Delivery note / delivery order (+ gate out) | − FG; reserved ↓ | Dr COGS / Cr Inventory [PROD] M8 | SO open qty ↓; "to bill" ↑ |
| Bill | Sales invoice | — (unless invoice updates stock, ERPNext "Update Stock") [PROD] M8 | Dr AR / Cr Revenue, output tax [PROD] M8 | AR ↑ |
| Collect | Receipt allocated to invoices | — | Dr Bank / Cr AR | AR ↓ |
| Return | Credit note + return receipt | + to QC-HOLD at original COGS | Dr Revenue (returns) / Cr AR; Dr Inventory / Cr COGS | AR ↓ |

### E.2 Rules

- **Customer-specific pricing**: price list per customer/group with validity dates and quantity breaks; invoice copies the price at order time unless policy says invoice date [POL].
- **Credit control**: outstanding + open orders + this order ≤ credit limit; overdue beyond N days blocks [POL]; override needs a role and is audited.
- **One stock-moving document per shipment**: either the delivery note or the invoice moves stock, never both (ERPNext makes this explicit with Update Stock) [PROD] M8.
- **Partial dispatch**: SO stays open; each delivery references SO lines; close remaining qty explicitly.
- **Cancellation**: SO with deliveries → close, not cancel. Cancelling an invoice after receipts → unallocate/cancel receipts first [REC]; after period close → credit note.
- **Outstanding** per invoice = amount − allocated receipts − credit notes (EF-19).
