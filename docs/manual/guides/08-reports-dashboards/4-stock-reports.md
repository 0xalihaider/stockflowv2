# Stock and gate reports

These reports read the stock book. The stages are explained in [Inventory](../inventory/index.md).

| Report | Date | One row is | Calculation and limits |
|---|---|---|---|
| Yarn Stock and Ageing | As of | One lot with a balance | Balance in the tana and bana stores only. Age from the lot date. Value = balance × cost per Pound |
| Beam Stock | Now | One beam that is ready or has meters left | Tana meters, not cloth meters |
| Cloth Stock by Stage | As of | One stage, quality, grade and owner | Quantity from the stock book. Value needs *See Costs and Profit* and is for own cloth only |
| Where-Is | As of | One stage and holder | Needs the Processing feature |
| Stock Value (Own) | As of | Yarn, then one row for each cloth stage | See below. Needs *See Costs and Profit* |
| Stock Movements | Period | One stock movement | The lines behind every balance |
| Gate: Daily Dispatch Register | Period | One gatepass | Needs the Dispatch Gatepass feature |
| Gate: Pending Exits | Now | One gatepass not marked as left | As above |
| Gate: Awaiting Dispatch | Now | One invoice item not on a gatepass | As above |

Ageing groups are 0-30, 31-60, 61-90 and 90+ days.

## Stock value: the report and the card

The report *Stock Value (Own)* and the card *Stock Value (Own)* on [Stock Summary](../../inventory/6-1-stock-summary.md)
have the same name but count different stock.

| Stock | Card on Stock Summary | Report |
|---|---|---|
| Yarn in the tana and bana stores | Yes | Yes |
| Yarn at the sizing unit | Yes | No |
| Grey cloth with its own cost (opening stock) | Yes | Yes |
| Woven grey cloth | No | Yes, at the cost per meter of the latest locked month |
| Printed, packed, fents | Only with a stored lot cost | Only with a stored lot cost |
| Sold, awaiting dispatch | No | Yes |
| Beams, yarn on looms, waste | No | No |

Example (DEMO DATA): 435.5 Pounds of yarn at 300, 300 m of grey cloth in stock and 200 m sold but not dispatched, with a
locked cost of 196.00489 per meter.

| Part | Report | Card |
|---|---|---|
| Yarn 435.5 × 300 | 130,650.00 | 130,650.00 |
| Grey cloth 300 × 196.00489 | 58,801.47 | not counted |
| Sold, awaiting dispatch 200 × 196.00489 | 39,200.98 | not counted |
| Total | **228,652.45** | **130,650.00** |

!!! warning "Neither figure is a complete stock value"
    Cloth without a known cost counts as zero. Printed and packed lots made from cloth woven in StockFlow have **no
    stored cost** on the PC, even after the month is locked. The program then works out their final cost for sales and for
    the Cost Sheet, but these two stock values do not use it. Do not use them for a balance sheet without checking the
    cloth lines.

## Why stock can look wrong

- An entry was made on another PC and is not here yet.
- The entry date is after the "as of" date.
- Client stock is included or left out. Use the owner filter.
- The cloth is in another stage. Look in *Where-Is*, then in *Stock Movements*.

## Source and verification

- `services/reports/stock.py`; `services/inventory/stock.py`: `yarn_stock`, `beam_stock`, `summary`, `_cloth_value`,
  `movements`.
- **Verified:** all reports were run; the comparison table is the output of both functions on one demo database.
- **Not verified:** whether a server adds a stored lot cost to a downloaded processed lot.
