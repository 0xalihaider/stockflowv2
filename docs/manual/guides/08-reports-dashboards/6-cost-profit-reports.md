# Cost and profit reports

These reports need the group *Cost and Profit* and the right *See Costs and Profit*. *Sales Tax* needs only the group.
The formulas are explained step by step in [Cost and profit](../accounting/6-cost-and-profit.md).

| Report | Date | Calculation |
|---|---|---|
| Monthly Cost Sheet | Month | Cost lines of the month, Rs per meter and share. The same figures as the [screen](../../finance/8-11-monthly-cost-sheet.md) |
| Cost per Meter by Quality | Period | One row for each month and quality |
| Printed / Packed Cost | Period, by the date the lot was made | The cost **stored** on each lot |
| Sales by Type, Buyer, Quality | Period | Sales invoices less returns, after discount, without tax and freight |
| Profit by Month | Period | Sales − cost of goods + other income |
| Profit by Sale Type | Period | Sales − cost of goods, with uncosted sales in their own column |
| Sales Tax | Period | Taxable amount and tax by document. Only listed when tax is in use |

## Before you trust a profit figure

!!! danger "Lock the cost month before you sell, or the profit is too high"
    The cost of goods is fixed when the invoice is saved. If no month was locked before, the cost is unknown.
    *Profit by Month* then counts the cost as **zero**. In the demo, sales of 253,860 gave a "profit" of 253,860.
    *Profit by Sale Type* is safer: it showed the 253,860 in **Sales without a cost** and a profit of 0.

Five more facts, all checked by running the reports:

1. **A return does not bring the cost back.** Sales go down by the returned amount, but the cost of goods stays. Ten
   returned pieces that cost 6,086.26 lowered sales by 8,727.27 and did not change the cost of goods. The profit is too
   low by the cost of the returned goods. In *Profit by Sale Type* the return appears as a minus figure under *Sales
   without a cost*.
2. **Monthly expenses do not lower this profit.** They raise the cost per meter instead. A new expense of 9,000 changed
   nothing in *Profit by Month*.
3. **Other income** is conversion bills and Other Sales, such as waste.
4. In one invoice with several types, the cost is **shared by amount**, not by the real cost of each line.
5. *Printed / Packed Cost* can be blank although the final cost is known. It shows only the cost stored when the lot was
   made, and cloth woven in StockFlow has no stored cost at that time.

## Two profit reports that differ

| Reason | Profit by Month | Profit by Sale Type |
|---|---|---|
| Cost not known | Counted as 0 | Sale left out of the profit and shown apart |
| Other income | Added | Not shown |

DEMO DATA: *Profit by Month* 10,377.67. *Profit by Sale Type* 8,629.97 + 10,274.97 = 18,904.94. The difference is
8,527.27: the return of 8,727.27 that the second report sets apart, less other income of 200.

## Source and verification

- `services/reports/cost.py`; `services/ops/finance_queries.py`: `cost_sheet`, `sale_lines`, `sales_of_month`;
  `services/ops/sales.py`: `item_info`; `services/ops/final_cost.py`: `lot_cost`.
- **Verified:** all figures on this page are output of demo runs. *Sales Tax* was not run with tax; its rule was read in
  the source.
