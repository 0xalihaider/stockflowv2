# Cost and profit

## Cost per meter of grey cloth

**Formula:** cost per meter = total cost of the month ÷ **own** meters doffed in the month (F-32).

**Plain words:** what it cost to make one meter of our own cloth. Client cloth is not in the meters. If no own cloth was
doffed, there is no cost per meter.

| Cost line | What is taken |
|---|---|
| Tana yarn used | The part of each beam woven in the month × yarn in the beam × cost per Pound of its lots |
| Bana yarn used | Bana used on looms, with the wastage of finished beams, × cost of the lot |
| Sizing | The sizing bill of the beam × the part woven in the month |
| Weaving labour (contract) | Contract earnings and adjustments dated in the month |
| Staff salaries | Gross of the Salary Sheets and Final Settlements of the month |
| Expense heads | Expenses with this **For Month**, if the head is marked "include in cost" |

### Worked example

DEMO DATA, December: 1,400 m doffed. Beam 1 (1,080 m) was fully woven and beam 2 gave 400 m. Yarn cost 300 for a Pound.
Sizing cost 40,000 for two equal beams.

| Line | Steps | Rs |
|---|---|---|
| Tana | Beam 1: 224.40672. Beam 2: 432 ÷ 1,080 × 224.40672 = 89.76269. Together 314.16941 × 300 | 94,250.82 |
| Bana | 14 thans × 19.52096 = 273.29342, + 9.79042 wastage = 283.08384 × 300 | 84,925.15 |
| Sizing | 20,000 × 1 + 20,000 × 0.4 | 28,000.00 |
| Labour | Weavers 1,400 × 20 = 28,000, + packer 1,170 | 29,170.00 |
| **Total** | | **236,345.97** |

236,345.97 ÷ 1,400 = **168.82** per meter.

!!! note "Packers are in this figure"
    The labour line takes all contract earnings of the month, also those of in-house packers. In the example 1,170 of packing
    pay is part of the **grey** cost per meter.

### With an expense

DEMO DATA, November: 500 m; yarn 33,661.01 + 29,281.44; sizing 10,000; labour 60; one expense of 25,000. Total 98,002.44 ÷
500 = **196.00**. The expense adds 25,000 ÷ 500 = 50 to each meter. A month with few meters is expensive for each meter.

### What is not in it

- Printing and packing bills. They are in the cost of the printed or packed lot.
- Expense heads that are not marked "include in cost".
- Advances to workers, and payments of any kind.

## Locking the month

The Owner locks a month on the [Monthly Cost Sheet](../../finance/8-11-monthly-cost-sheet.md). Then:

1. The cost per meter is **stored** as the final grey cost of that month.
2. No entry dated in that month can be added, changed or cancelled. The message is, for example, "2026-11 is locked; the
   Owner must unlock it first".
3. No more Opening Stock can be entered, for any date.

Only a month that has ended can be locked.

| Cost of a than | When |
|---|---|
| Final | Its month is locked, or it is opening stock with a cost |
| Provisional | Its month is open: the cost of the latest locked month before it |
| Unknown | No earlier month is locked |

## Cost of printed and packed goods

**Formula (F-46):** cost per meter = (cost of the cloth used + charge − claim) ÷ meters received. The lost meters give no
goods, so the good meters carry their cost.

DEMO DATA, grey cost locked at 200:

1. Cloth sent: 500 × 200 = 100,000.
2. Printing bill: 14,400.
3. Received: 474 good + 6 rejected = 480 m. Lost 20 m.
4. (100,000 + 14,400) ÷ 480 = **238.33** per meter.

Packing 200 m of it in-house into 78 pieces of 2.5 m, 4 m fents, material 780:

1. Cloth: 200 × 238.3333 = 47,666.67. With material: 48,446.67.
2. Meters out: 78 × 2.5 + 4 = 199.
3. 48,446.67 ÷ 199 = 243.4506 per meter.
4. One piece: 243.4506 × 2.5 = **608.63**.

Rejected cloth and fents have the same cost per meter as good cloth.

## Profit

**Formula:** profit = sales − cost of goods sold + other income (F-33). 500,000 − 380,000 + 20,000 = **140,000**.

| Part | Meaning |
|---|---|
| Sales | Sales invoices less returns, after discount, without tax and freight |
| Cost of goods | The cost saved on the invoices |
| Other income | Conversion bills and Other Sales |

DEMO DATA: 70,272.73 − 60,095.06 + 200 = **10,377.67**.

!!! warning "This is an estimate, not a profit and loss account"
    - A sale without a known cost counts as pure profit.
    - A return lowers sales but not the cost of goods.
    - Expenses of the month are not taken off directly. They are inside the cost per meter, and they reach the profit only
      when that cloth is sold.
    - Other Sales are added with their full invoice total, without a cost.
    - There is no balance sheet, no depreciation and no stock change in the program.

See [Cost and profit reports](../reports-dashboards/6-cost-profit-reports.md) for the checks behind these points.

## How to verify a cost sheet

1. **Meters:** add the own thans of the month in *Doffing*.
2. **Labour:** compare with *Contract Earnings* for the same dates.
3. **Expenses:** compare with the report *Expenses by Head* for the month, for heads that count.
4. **Yarn:** tana Pounds for each meter × meters × yarn cost is close to the tana line.
5. **Total ÷ meters** must be the cost per meter shown.

## Source and verification

- `services/ops/finance_queries.py`: `cost_sheet`; `services/ops/finance.py`: `MonthLock`, `latest_cost`, `locked_cost`;
  `services/ops/final_cost.py`; `services/ops/receipt.py`; `services/ops/packing.py`.
- **Verified:** both cost sheets, the lock and its refusal, both lot costs and the profit were run on demo databases.
