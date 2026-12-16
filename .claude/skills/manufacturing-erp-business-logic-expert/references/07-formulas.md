# 07. Formula reference (EF-01 to EF-20)

All examples are asserted by `scripts/erp_calc.py` (Decimal arithmetic). Format: Formula · Variables (units) · Example · Assumptions · Limitations.

**EF-01 Stock balance** [PAT]
On hand(item, loc, lot, owner, t) = opening + Σ receipts + Σ returns in − Σ issues − Σ returns out ± adjustments, over posted movements up to t.
Example: 100 + 500 − 350 + 20 − 10 − 5 = **255 kg**. Assumes one UoM (convert first). Limitation: a cached balance must be rebuilt from movements to be trusted.

**EF-02 Available stock** [PAT]
Available = on hand − reserved − blocked (QC hold, damaged, expired). 255 − 80 − 15 = **160**. Definitions of "blocked" are policy.

**EF-03 Projected quantity** [PROD] ERPNext M10
Projected = actual + planned + requested + ordered − reserved − reserved for production − reserved for subcontracting. 255 + 0 + 50 + 200 − 80 − 60 = **365**. Limitation: ignores dates (when supply arrives); MRP needs time-phased netting.

**EF-04 Reorder point** [STD] M22
ROP = average usage per day × lead time days + safety stock. 50 × 7 + 100 = **450 kg**. Assumes stable demand/lead time; safety stock formula with service level is separate.

**EF-05 Moving (weighted) average cost** [STD] M24
New rate = (old qty × old rate + receipt qty × receipt rate) ÷ (old qty + receipt qty). (100 × 50 + 500 × 56) ÷ 600 = **55.00**; issue 350 → 19,250; closing 13,750. Limitation: negative stock breaks the formula (rate undefined).

**EF-06 FIFO cost of issue** [STD] M24
Issue consumes oldest layers first. 350 kg = 100 × 50 + 250 × 56 = **19,000**; closing 250 × 56 = 14,000.

**EF-07 Inventory valuation** [STD] M24
Value = Σ qty × unit cost (per layer or per average), then lower of cost and NRV. 250 × 55 + 40 × 10 + 16 × 205.10 = **17,431.67**.

**EF-08 Material consumption variance** [PAT]
Std qty = BOM qty per unit × output; variance qty = actual − std; variance value = variance qty × std rate; % = variance ÷ std.
Planned basis: 210 − 200 = **10 kg = 550 = 5 %**. Good-output basis: 210 − 192 = 18 kg. State the basis; standard costing uses actual good output.

**EF-09 Production yield** [PAT] = good output ÷ planned (or ÷ started) × 100 = 96 ÷ 100 = **96 %**.

**EF-10 Material yield** [PAT] = standard material in good output ÷ actual material consumed = 192 ÷ 210 = **91.43 %**.

**EF-11 Wastage %** [PAT] = (input − good output equivalent) ÷ input × 100 = (210 − 192) ÷ 210 = **8.57 %**. Split normal vs abnormal [STD] M24.

**EF-12 Manufacturing cost of an order** [STD] M24
Materials + direct labour + absorbed overhead (normal capacity) − scrap/by-product NRV. 12,550 + 3,200 + 4,000 − 60 = **19,690**.

**EF-13 Unit cost** = manufacturing cost ÷ good units = 19,690 ÷ 96 = **205.10**. Limitation: rejected units at NRV are excluded from the divisor; process loss raises unit cost (ERPNext) [PROD] M9.

**EF-14 COGS** = Σ cost of units delivered = 80 × 205.104 = **16,408.33**. Periodic form: opening inventory + production − closing inventory.

**EF-15 Gross profit** = revenue − COGS = 24,000 − 16,408.33 = **7,591.67**; margin 31.63 %.

**EF-16 Net profit** = gross profit − operating expenses − finance cost + other income = 7,591.67 − 3,000 − 500 + 200 = **4,291.67**.

**EF-17 Accounts receivable** = opening + invoices − receipts − credit notes = 50,000 + 120,000 − 90,000 − 5,000 = **75,000**.

**EF-18 Accounts payable** = opening + bills − payments − debit notes = 30,000 + 80,000 − 60,000 − 2,000 = **48,000**.

**EF-19 Outstanding per document** = amount − Σ allocations − credit/debit notes = 50,000 − 30,000 − 5,000 = **15,000**.

**EF-20 Days sales outstanding** [STD] = AR ÷ credit sales × days in period = 75,000 ÷ 120,000 × 30 = **18.75 days**.

Common mistakes: mixing UoM; using current average for returns/cancellations; dividing cost by planned rather than good units; counting drafts; recomputing balances from rounded display values.
