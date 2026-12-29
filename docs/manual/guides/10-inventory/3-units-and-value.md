# Units and value

## Units

| Goods | Unit | Decimals shown |
|---|---|---|
| Yarn, waste | Pounds (stored as `lbs`) | 2 |
| Cloth, fents | Meters | 1 on lists |
| Beams on looms | Tana meters | 1 on lists |
| Packed goods | Pieces, packs, cartons, bales | 0 |

The screens say **Pounds**. The database, some exports and some technical pages say `lbs`. It is the same unit.

### Kilograms

!!! warning "Yarn cannot be entered in kg"
    The project rules plan a kg entry beside Pounds, but it is **not built**. All yarn fields are in Pounds. If your supplier
    writes kg, convert before you type.

| To get | Do | Example |
|---|---|---|
| Pounds from kg | kg ÷ 0.45359 | 100 ÷ 0.45359 = 220.46 |
| kg from Pounds | Pounds × 0.45359 | 500 × 0.45359 = 226.80 |

The only kg field is the **weight of a than** in Doffing. It is used for the weight check of the cloth and does not change
yarn stock. "kg" also exists as an item in the list of units; choosing it converts nothing.

### Meters and pieces

Packed goods are counted in pieces or packs. Meters = pieces × piece length. 78 × 2.5 m = 195 m. A packed lot remembers its
piece length, so it can be opened again. Opening packed stock can only be opened if its piece length was typed.

## Weighed and billed Pounds

A Bora Entry has two weights. **Billed** Pounds decide the money. **Weighed** Pounds decide the stock. If 500 are billed
and 480 weighed, stock goes up by 480 and the bill is for 500.

## What one unit costs

| Goods | Cost of one unit | Known when |
|---|---|---|
| Yarn lot | Bill amount ÷ weighed Pounds | At Bora Entry. 150,000 ÷ 480 = 312.50 |
| Reused bana waste | The cost of the lot it joins, by the normal setting | At disposal |
| Beam-end yarn put back | The cost of the beam's yarn | At Beam Finished |
| Grey cloth | Cost per meter of the month | Final when the month is locked |
| Printed, packed, fents | Cloth + charge + material, for each unit received | When the grey cost is known |
| Beams, yarn on looms, waste | None | They have no value on any screen |
| Client goods | None | Never |

StockFlow does not use an average cost for yarn stock, nor first-in-first-out. Each lot keeps its own cost, and you choose
the lot.

## Stock Value (Own)

Example (DEMO DATA): tana 38 and bana 213 Pounds, at 300 = **75,300**.

The tile on Stock Summary and the report have the same name and different contents. The table is in
[Stock and gate reports](../reports-dashboards/4-stock-reports.md).

The tile can say "yarn only" when some cloth has no cost. This text is not exact: cloth **with** a cost is counted. Point at
the tile to read the correct note.

## Source and verification

- `domain/money.py`: `unit_label`; `services/inventory/stock.py`: `lot_cost`, `_stock_value`, `_cloth_value`;
  `services/ops/purchase.py`; `services/ops/weaving.py`; `ui/pages/operations.py`: field `weight_kg`.
- **Verified:** a search of the source finds no kg conversion. Yarn costs, the beam-end cost and the value 75,300 were run.
  The kg examples are plain arithmetic with the program's 453.59 grams in a Pound.
